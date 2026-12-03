"""Sposta un oggetto del simulatore: lo prende dall'alto e lo appoggia altrove o sopra un altro.

Funziona solo con il server in simulazione (``armai serve --sim`` o il Docker del laboratorio):
gli oggetti (cubi, barrette) li elenca ``GET /sim/objects``. Il braccio deve essere acceso
(``python 05_power.py on``).

Uso:

    python 17_sim_move_cube.py                          elenca gli oggetti e dove sono
    python 17_sim_move_cube.py cubo_rosso 185 40        sposta il cubo rosso in (185, 40) mm
    python 17_sim_move_cube.py cubo_rosso --sopra cubo_verde    lo impila sul cubo verde

Come funziona la presa nel simulatore: quando la pinza si chiude intorno all'oggetto (punta
dentro l'oggetto e apertura che scende sotto la sua larghezza) l'oggetto resta attaccato alla
pinza; quando la pinza si riapre l'oggetto cade sul supporto più alto sotto di lui (tavolo,
piastra o un altro oggetto).

Prima di muovere qualcosa lo script sceglie, con sole anteprime (``dry_run``), un orientamento
della pinza (pitch e roll) con cui raggiunge sia l'oggetto sia la destinazione, e lo tiene per
tutto il tragitto: così l'oggetto tenuto resta dritto. Se non ce n'è, lo dice e non parte. Poi
le guardie controllano ogni movimento: se un passo farebbe attraversare un oggetto, il tavolo o
una zona vietata, il server lo rifiuta con il motivo e lo script si ferma lì (quel passo non
parte).

Limiti da sapere: la zona raggiungibile è piccola (una pila di tre cubi o un punto sul bordo
del tavolo spesso non si raggiunge); la pinza è modellata grossa (circa 15 mm intorno al suo
asse), quindi un oggetto molto vicino ad altri, o accanto a una pila alta, può non essere
prendibile: spostare prima i vicini. La destinazione (x, y) deve stare allo stesso livello
dell'oggetto (per esempio sul tavolo, non sulla piastra). Ctrl+C durante il movimento manda
STOP.
"""

import argparse
import math
import sys
from typing import Any

from armai_http import ArmError, control, get, run_action, wait_until_idle

GRIPPER_MAX_MM = 54.0  # apertura massima della pinza (config/arm.yaml)
CLEARANCE_MM = 15.0  # margine sotto l'oggetto tenuto, sopra gli altri, nei trasferimenti
GRIP_DEPTH_MM = 10.0  # quanto sotto la faccia di sopra la punta afferra l'oggetto
DROP_MM = 1.0  # l'oggetto si lascia 1 mm sopra il suo appoggio (cade sul supporto)
SPEED_PCT = 60
CORRIDOR_MM = 70.0  # gli oggetti più vicini di così al tragitto decidono la quota di trasporto
ROLL_LIMITS_DEG = (-82.0, 85.0)  # roll ammesso dal polso (limiti di sicurezza G1, -1°)
PITCH_CANDIDATES_DEG = tuple(-90.0 + 2.5 * k for k in range(21))  # da -90° (dall'alto) a -40°


def sim_objects() -> dict[str, Any]:
    """Il mondo simulato: ``enabled``, ``held`` e per ogni oggetto ``position_mm`` (centro),
    ``size_mm``, ``yaw_deg``, ``top_z_mm``, ``on`` (su cosa appoggia)."""
    world = get("/sim/objects")["result"]
    if not world["enabled"]:
        raise SystemExit("il server non è in simulazione: niente oggetti da spostare")
    return world


def find(world: dict[str, Any], name: str) -> dict[str, Any]:
    for obj in world["objects"]:
        if obj["name"] == name:
            return obj
    names = ", ".join(o["name"] for o in world["objects"])
    raise SystemExit(f"nessun oggetto '{name}' (ci sono: {names})")


def show(world: dict[str, Any]) -> None:
    print("Oggetti del simulatore:")
    for obj in world["objects"]:
        x, y, _ = obj["position_mm"]
        size = " x ".join(f"{s:g}" for s in obj["size_mm"])
        where = "nella pinza" if obj["held"] else f"su {obj['on']}"
        print(
            f"  {obj['name']:<16} {obj['label']:<18} centro ({x:.0f}, {y:.0f}) mm, "
            f"lati {size} mm, sopra a z = {obj['top_z_mm']:.1f} mm, {where}"
        )


def grip_options(obj: dict[str, Any]) -> list[tuple[float, float]]:
    """Come si può stringere l'oggetto: direzione (gradi sul tavolo) lungo cui chiudere le dita e
    larghezza. Sul lato orizzontale più corto; se i due lati sono uguali (un cubo) vanno bene
    tutte e due le coppie di facce."""
    sx, sy, _ = obj["size_mm"]
    yaw = float(obj["yaw_deg"])
    along_x, along_y = (yaw, float(sx)), (yaw + 90.0, float(sy))
    if abs(sx - sy) < 1.0:
        return [along_x, along_y]
    return [along_x] if sx < sy else [along_y]


def distance_to_segment(
    point: list[float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    """Distanza sul tavolo (mm) tra un punto e il tratto da ``a`` a ``b``."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else ((point[0] - ax) * dx + (point[1] - ay) * dy) / length2
    t = min(max(t, 0.0), 1.0)
    return math.hypot(point[0] - (ax + t * dx), point[1] - (ay + t * dy))


def jaw_roll(x: float, y: float, jaw_yaw_deg: float) -> float:
    """Roll che allinea le dita a ``jaw_yaw_deg`` sopra il punto (x, y) (convenzioni §7:
    roll = base + 90° − yaw, ridotto a [−90°, 90°) perché la pinza è simmetrica). L'angolo della
    base è circa atan2(y, x): lo scostamento laterale del braccio dà qualche grado di errore, che
    la presa tollera. Vicino a ±90° il roll può uscire dai limiti del polso: si accetta una pinza
    un po' storta (l'oggetto risulta appena più largo, la presa riesce lo stesso)."""
    base = math.degrees(math.atan2(y, x))
    roll = ((base + 90.0 - jaw_yaw_deg + 90.0) % 180.0) - 90.0
    return round(min(max(roll, ROLL_LIMITS_DEG[0]), ROLL_LIMITS_DEG[1]), 2)


def unreachable(point: dict[str, float]) -> str | None:
    """Perché il braccio non può stare in quel punto con quel pitch e quel roll (None: può).
    Anteprima (dry_run) di un move_to dalla posa attuale: un rifiuto per il percorso
    (``trajectory_violation``: da qui il braccio passerebbe su un oggetto) non conta, il percorso
    vero sarà un altro."""
    try:
        run_action("move_to", point, dry_run=True)
    except ArmError as exc:
        return None if exc.code == "trajectory_violation" else str(exc)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Sposta un oggetto del simulatore.")
    parser.add_argument("oggetto", nargs="?", help="nome dell'oggetto (vedi l'elenco)")
    parser.add_argument("x", nargs="?", type=float, help="destinazione x (mm)")
    parser.add_argument("y", nargs="?", type=float, help="destinazione y (mm)")
    parser.add_argument("--sopra", help="impila sopra questo oggetto invece di (x, y)")
    args = parser.parse_args()

    world = sim_objects()
    if args.oggetto is None:
        show(world)
        return
    obj = find(world, args.oggetto)
    if world["held"] is not None:
        raise SystemExit(
            f"la pinza tiene già '{world['held']}': appoggiarlo e aprire la pinza prima "
            "(oppure «Rimetti a posto» nella WebApp, a braccio lontano dagli oggetti)"
        )
    if any(o["on"] == obj["name"] for o in world["objects"]):
        raise SystemExit(f"'{obj['name']}' ha altri oggetti sopra: spostare prima quelli")

    # le dita sulla coppia di facce con il roll più vicino a 0 (i limiti del polso sono a ±85°)
    px, py, _ = obj["position_mm"]
    jaw_yaw, width = min(grip_options(obj), key=lambda o: abs(jaw_roll(px, py, o[0])))
    if width >= GRIPPER_MAX_MM:
        raise SystemExit(
            f"'{obj['name']}' è largo {width:g} mm: la pinza si apre al massimo "
            f"a {GRIPPER_MAX_MM:g} mm"
        )
    top = float(obj["top_z_mm"])
    height = 2.0 * (top - float(obj["position_mm"][2]))  # altezza vera, anche se è in piedi
    depth = min(GRIP_DEPTH_MM, height / 2)

    # Destinazione: un punto del tavolo allo stesso livello, oppure sopra un altro oggetto
    if args.sopra is not None:
        under = find(world, args.sopra)
        if under["name"] == obj["name"]:
            raise SystemExit("un oggetto non si impila su sé stesso")
        tx, ty, _ = under["position_mm"]
        floor = float(under["top_z_mm"])
    elif args.x is not None and args.y is not None:
        tx, ty = args.x, args.y
        floor = top - height  # stesso appoggio di adesso
    else:
        raise SystemExit("indicare la destinazione: x y, oppure --sopra NOME")

    grip_z = top - depth  # la punta della pinza dentro l'oggetto
    place_z = floor + height - depth + DROP_MM  # oggetto appena sopra il nuovo appoggio
    # Quota dei trasferimenti: l'oggetto tenuto sporge (height − depth) sotto la punta e deve
    # passare sopra tutti gli altri oggetti (anche una pila che si trova lungo la strada)
    # (e anche l'oggetto appena appoggiato, sopra cui la pinza aperta risale). Contano solo gli
    # oggetti vicini al tragitto: una pila lontana non deve alzare la quota oltre la portata.
    nearby = [
        float(o["top_z_mm"])
        for o in world["objects"]
        if o["name"] != obj["name"]
        and distance_to_segment(o["position_mm"][:2], (px, py), (tx, ty)) < CORRIDOR_MM
    ]
    highest = max([top, floor + height, *nearby])
    safe_z = highest + (height - depth) + CLEARANCE_MM
    if math.hypot(tx - px, ty - py) < 1.0 and args.sopra is None:
        raise SystemExit("l'oggetto è già lì")

    # Un solo orientamento per tutto il tragitto: stesso pitch e stesso roll alla presa e
    # all'appoggio, così l'oggetto tenuto resta dritto (con un altro pitch si inclinerebbe e uno
    # spigolo potrebbe toccare il tavolo). Si sceglie il primo pitch con cui i quattro punti
    # (sopra e dentro l'oggetto, sopra e sulla destinazione) sono raggiungibili: solo anteprime,
    # il braccio non si muove, e non si prende nulla che poi non si saprebbe appoggiare.
    roll = jaw_roll(px, py, jaw_yaw)
    pitch = None
    problems: list[str] = []
    places = {
        "sopra l'oggetto": (px, py, safe_z),
        "sulla presa": (px, py, grip_z),
        "sopra la destinazione": (tx, ty, safe_z),
        "sulla destinazione": (tx, ty, place_z),
    }
    for candidate in PITCH_CANDIDATES_DEG:
        found = []
        for where, (x, y, z) in places.items():
            point = {"x_mm": x, "y_mm": y, "z_mm": z, "pitch_deg": candidate, "roll_deg": roll}
            reason = unreachable(point)
            if reason is not None:
                found.append(f"pitch {candidate}°, {where} (z = {z:.0f} mm): {reason}")
        if not found:
            pitch = candidate
            break
        if not problems or len(found) < len(problems):
            problems = found
    if pitch is None:
        detail = "\n  ".join(problems)
        raise SystemExit(
            "nessun orientamento della pinza raggiunge sia l'oggetto sia la destinazione "
            f"(roll {roll:g}°). Il caso migliore:\n  {detail}\n"
            "Provare una destinazione più vicina all'oggetto o al centro della zona di lavoro."
        )
    opening = min(width + 20.0, GRIPPER_MAX_MM)

    def at(x: float, y: float, z: float) -> dict[str, Any]:
        return {
            "x_mm": x,
            "y_mm": y,
            "z_mm": z,
            "pitch_deg": pitch,
            "roll_deg": roll,
            "speed_pct": SPEED_PCT,
        }

    steps: list[tuple[str, dict[str, Any]]] = [
        ("gripper_set", {"opening_mm": opening}),  # apri
        ("move_to", at(px, py, safe_z)),  # sopra l'oggetto
        ("move_linear", at(px, py, grip_z)),  # scendi in verticale
        ("gripper_close", {"width_mm": width}),  # chiudi: l'oggetto è preso
        ("move_linear", at(px, py, safe_z)),  # risali in verticale
        ("move_to", at(tx, ty, safe_z)),  # sopra la destinazione
        ("move_linear", at(tx, ty, place_z)),  # appoggia
        ("gripper_set", {"opening_mm": opening}),  # apri: l'oggetto resta lì
        ("move_linear", at(tx, ty, safe_z)),  # risali
    ]

    print(f"pitch {pitch:g}°, roll {roll:g}°, trasferimento a z = {safe_z:.0f} mm")
    with control("esempio17") as token:
        for index, (name, step) in enumerate(steps, start=1):
            print(f"{index}/{len(steps)} {name} {step}")
            try:
                run_action(name, step, token)
            except ArmError as exc:
                print(f"rifiutato: {exc}", file=sys.stderr)
                print("il braccio è fermo dove era: il passo non è partito")
                return
            wait_until_idle()
            if name == "gripper_close" and sim_objects()["held"] != obj["name"]:
                print("la pinza si è chiusa ma non ha preso l'oggetto: controllare le misure")
                return

    after = find(sim_objects(), obj["name"])
    x, y, _ = after["position_mm"]
    print(f"Fatto: '{after['label']}' ora è in ({x:.0f}, {y:.0f}) mm su {after['on']}")


if __name__ == "__main__":
    main()
