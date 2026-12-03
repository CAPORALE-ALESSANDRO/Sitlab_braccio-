# Riferimento rapido: API di ArmAI

Ogni voce riporta la richiesta HTTP e l'operazione equivalente tramite `armai_http.py`
(`from armai_http import *`).
Tutti gli endpoint hanno prefisso `<ARMAI_URL>/api/v1`, corpo e risposta in JSON
(`Content-Type: application/json`), e header `Authorization: Bearer <token>` per i comandi che
richiedono il controllo; `armai_http.py` gestisce prefisso e header automaticamente.
Unità di misura: mm e gradi. Le posizioni restituite sono quelle **comandate**, non misurate.

**Configurazione (`ARMAI_URL` e `ARMAI_PIN`):** `armai_http.py` legge `ARMAI_URL` al momento
dell'import (default `http://127.0.0.1:8000`, simulatore locale). Per puntare a un server diverso
(es. `http://<host>:8000`), impostare la variabile d'ambiente **nella stessa sessione di terminale**
prima di avviare Python, oppure definirla tramite `os.environ` **prima** di
`from armai_http import *`. Se il server richiede un PIN, impostare `ARMAI_PIN` allo stesso modo
da terminale oppure lasciarlo vuoto per l'inserimento interattivo a prompt nascosto (non inserire
mai il PIN nel codice sorgente):

```powershell
# PowerShell (Windows)
$env:ARMAI_URL = "http://<host>:8000"
python mio_script.py
```

```bash
# Bash / zsh (Linux / macOS)
export ARMAI_URL="http://<host>:8000"
python mio_script.py
```

**Differenza tra PIN e token di controllo (`ARMAI_PIN` vs `token`):**
- **PIN (`ARMAI_PIN`):** credenziale statica di accesso configurata sul server (opzionale, assente
  sul simulatore locale). Viene inviata una sola volta su `POST /control` per autorizzare
  l'acquisizione del controllo del braccio.
- **Token (`token`):** credenziale temporanea di sessione generata dal server su `POST /control`
  (emessa anche quando il PIN non è richiesto). Garantisce il **controllo esclusivo**, assicurando
  che un solo client alla volta possa movimentare il braccio:
  - viene restituito automaticamente da `with control(...) as token:` (o `take_control(...)`) e non
    va memorizzato staticamente nel codice;
  - va passato a ogni azione di comando (`run_action(..., token)` -> header
    `Authorization: Bearer <token>`) per attestare la titolarità corrente del controllo;
  - se un altro client acquisisce il controllo, il token precedente viene immediatamente invalidato
    (`403 control_required`), evitando conflitti tra comandi concorrenti; scade comunque all'uscita
    del blocco `with` (`DELETE /control`);
  - le letture (`GET`), `dry_run=True`, `/stop` ed `/estop` non richiedono token.

> **Esempio minimo completo** (server attivo, braccio già in stato `"ready"`):
>
> Ogni funzione di `armai_http.py` invia una richiesta HTTP sotto `<ARMAI_URL>/api/v1`; ad esempio
> `run_action("move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120}, tokenAzione1)` corrisponde a:
>
> ```http
> POST http://127.0.0.1:8000/api/v1/actions/move_to
> Content-Type: application/json
> Authorization: Bearer <tokenAzione1>
>
> {"x_mm": 180, "y_mm": 0, "z_mm": 120}
> ```
>
> Flusso completo in Python con `armai_http.py`:
>
> ```python
> import os
>
> # Definire ARMAI_URL PRIMA di importare armai_http (opzionale per il default locale)
> os.environ["ARMAI_URL"] = "http://127.0.0.1:8000"      # sostituire con http://<host>:8000 per un server remoto
>
> from armai_http import *
>
> try:
>     with control("azione1") as tokenAzione1:           # POST /control -> ottiene il token; all'uscita DELETE /control (Ctrl+C -> STOP)
>         run_action("move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120}, tokenAzione1)  # POST /actions/move_to
>         wait_until_idle()                              # polling GET /state fino al completamento del moto
>         run_action("gripper_open", token=tokenAzione1) # POST /actions/gripper_open
>         wait_until_idle()
>         run_action("go_home", token=tokenAzione1)      # POST /actions/go_home
>         wait_until_idle()
>     print(get_state()["pose"])                         # GET /state -> posa comandata finale
> except ArmError as e:
>     print(e.status, e.code, e.details)                 # errori HTTP o guardie di sicurezza
> ```

## Risposte ed errori

Ogni chiamata HTTP restituisce un JSON con `"ok": True` e `"result"` in caso di successo, oppure
`"ok": False` e un oggetto `"error"` in caso di rifiuto:

```python
# azione riuscita (HTTP 200)
{"ok": True, "action": "move_to", "dry_run": False, "result": {...}, "error": None}
# rifiutata (HTTP 4xx; con dry_run anche HTTP 200 con ok False)
{"ok": False, "error": {"code": "unreachable", "message": "...", "guard": None, "details": {...}}}
```

Con `armai_http.py` non è necessario verificare `"ok"` manualmente: in caso di errore
`run_action(...)` solleva `ArmError`, esponendo nei propri attributi i corrispondenti campi del
JSON (`e.status` = codice HTTP, `e.code`, `e.guard`, `e.details`). Nell'esempio seguente `x_mm: 900`
è fuori portata e genera `422 unreachable`:

```python
try:
    run_action("move_to", {"x_mm": 900, "y_mm": 0, "z_mm": 100}, token)
except ArmError as e:
    print(e.status, e.code, e.guard, e.details)
```

Codici di errore più frequenti (`error.code` nel JSON / `e.code` in `ArmError`) e relativo stato
HTTP (`e.status`):

| `code` | HTTP | Significato |
|---|---|---|
| `control_required` | 403 | token mancante oppure controllo acquisito da un altro client |
| `bad_pin` / `locked_out` | 403 / 429 | PIN errato / troppi tentativi falliti (attesa di 30 s) |
| `wrong_state` | 409 | comando non ammesso nello stato attuale (`details.allowed`) |
| `invalid_input` | 422 | parametri mancanti o tipo non valido |
| `unreachable`, `joint_limit`, `soft_limit`, `collision`, `reach_limit`, `trajectory_violation` | 422 | comando rifiutato dalle guardie di sicurezza |

## Server e stato (accesso libero)

```python
get("/health")                      # GET /health  -> {"status": "ok", "protocol": 1}
get("/actions")                     # GET /actions -> catalogo con input_schema di ogni azione
get_state()                         # GET /state   -> result
get("/config")["result"]            # GET /config  -> geometria, limiti dei giunti, zone vietate
get("/workspace?step_mm=20")        # GET /workspace -> punti raggiungibili
```

`get_state()`:

```python
{"state": "ready",                  # off starting ready moving jogging stopped parking fault estop
 "commanded": {"base": 3.7, "shoulder": 80.8, "elbow": -79.1,
               "wrist_pitch": -35.1, "wrist_roll": 0.0, "gripper_mm": 30.0},
 "pose": {"x_mm": 245.8, "y_mm": 25.9, "z_mm": 103.9, "pitch_deg": -33.4, "roll_deg": 0.0},
 ...}
```

## Oggetti del simulatore (solo con `--sim`)

```python
get("/sim/objects")["result"]       # GET /sim/objects -> enabled, held, objects
```

Ogni oggetto: `name`, `label`, `size_mm` (lati), `position_mm` (centro), `yaw_deg`, `top_z_mm`
(quota della faccia di sopra), `on` (su cosa appoggia), `held` (è nella pinza). La pinza prende
un oggetto quando si chiude con la punta dentro di lui e lo lascia quando si riapre; le guardie
rifiutano i movimenti che lo farebbero attraversare altri oggetti, il tavolo o le zone vietate.
Esempio completo: `17_sim_move_cube.py`.

## Controllo (G10)

```python
get("/control")                     # GET /control -> {"holder", "label", "pin_required", ...}
token = take_control("mio-programma")   # POST /control {"pin": "...", "name": "mio-programma"}
release_control(token)              # DELETE /control  (Authorization: Bearer <token>)

with control("mio-programma") as token:   # acquisisce, verifica "ready", rilascia; Ctrl+C -> STOP
    ...
```

## Accensione e spegnimento

```python
run_action("power_on", {"rest_confirmed": True}, token)   # da off/estop; ~8 s, poi "ready"
run_action("park", token=token)                           # home -> riposo -> servo spenti
wait_until_idle()                                         # attende il completamento di starting/moving/parking
```

## Movimento

Tutti i comandi di movimento accettano `speed_pct` (1–100, default 50) e restituiscono risposta
prima del completamento fisico: attendere sempre con `wait_until_idle()`.

```python
run_action("move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120}, token)          # percorso libero
run_action("move_to", {"x_mm": 220, "y_mm": 0, "z_mm": 60, "pitch_deg": -60,
                       "roll_deg": 0, "gripper_mm": 20}, token)              # tutti i parametri
run_action("move_linear", {"x_mm": 220, "y_mm": 0, "z_mm": 40}, token)       # in linea retta
run_action("move_relative", {"dx_mm": 0, "dy_mm": 0, "dz_mm": 30}, token)    # relativo, retta
run_action("move_joint", {"joint": "base", "value_deg": 30}, token)          # un giunto
run_action("move_joints", {"base": -30, "wrist_roll": 45}, token)            # più giunti
run_action("go_home", token=token)
```

Assi: x in avanti, y a sinistra, z in alto. Origine sull'asse della base, a livello del piano su
cui poggia il braccio: il tavolo circostante è a z = -35 e la pinza scende fino a circa z = -25.
Giunti: `base`, `shoulder`, `elbow`, `wrist_pitch`, `wrist_roll`, più `gripper_mm` per la pinza.

## Validazione senza movimento (`dry_run`)

```python
post("/actions/move_to?dry_run=true", {"x_mm": 150, "y_mm": 0, "z_mm": 100})
# -> {"ok": True, "result": {"executed": False, "duration_s": 2.6, "end": {...}, ...}}
run_action("move_to", {"x_mm": 150, "y_mm": 0, "z_mm": 100}, dry_run=True)  # solleva ArmError se rifiutato
```

Non richiede token né che il braccio sia acceso.

## Pinza

```python
run_action("gripper_open", token=token)                          # apertura massima
run_action("gripper_set", {"opening_mm": 20}, token)             # apertura esatta
run_action("gripper_close", {"width_mm": 15, "squeeze_mm": 2}, token)  # presa su oggetto
```

## Pose con nome

```python
get("/poses")["result"]["poses"]                                 # GET /poses (home, rest, ...)
run_action("save_pose", {"name": "sopra_scatola", "overwrite": True}, token)  # posa attuale
run_action("go_to_pose", {"name": "sopra_scatola"}, token)       # = POST /poses/<nome>/go
run_action("delete_pose", {"name": "sopra_scatola"}, token)      # = DELETE /poses/<nome>
```

## Arresto ed emergenza

```python
post("/stop")                        # invocabile senza token: decelera e passa a "stopped"
run_action("resume", token=token)    # da "stopped" a "ready"
post("/estop")                       # emergenza: disalimenta i servo; richiede power_on da riposo
```

## Tempo reale: WebSocket `/api/v1/ws`

```python
async with websockets.connect("ws://127.0.0.1:8000/api/v1/ws") as ws:
    hello = json.loads(await ws.recv())        # {"type": "hello", "protocol": 1, ...}
    msg = json.loads(await ws.recv())          # {"type": "state", "status": {...}} a 20 Hz
    await ws.send(json.dumps({"type": "stop"}))  # comando STOP supportato anche su WebSocket
```

## Esempi con `curl`

```
curl http://127.0.0.1:8000/api/v1/state
curl -X POST http://127.0.0.1:8000/api/v1/control -H "Content-Type: application/json" -d "{\"pin\": \"\", \"name\": \"curl\"}"
curl -X POST http://127.0.0.1:8000/api/v1/actions/go_home -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d "{}"
curl -X POST http://127.0.0.1:8000/api/v1/stop
```
