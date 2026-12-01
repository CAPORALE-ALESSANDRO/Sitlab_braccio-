"""Posizionamento del TCP a coordinate (x, y, z) in mm nel sistema di riferimento della base.

Assi: x in avanti, y a sinistra, z verso l'alto. ``pitch_deg`` (inclinazione della pinza) è
opzionale: se omesso viene calcolato automaticamente dal server. ``speed_pct`` varia da 1 a 100.
"""

from armai_http import control, get_state, run_action, wait_until_idle

with control("example07") as token:
    run_action("move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120, "speed_pct": 50}, token)
    wait_until_idle()  # azione asincrona: attendere il completamento del moto
    print("tcp:", get_state()["pose"])
