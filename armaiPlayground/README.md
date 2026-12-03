# ArmAI Playground

Questa directory è il **playground applicativo autonomo** di ArmAI: raccoglie esempi Python
minimali e indipendenti per comandare il braccio (o il suo simulatore remoto) tramite le API
HTTP/JSON, senza bisogno del repository completo della piattaforma.

## Requisiti

- **Python 3.11+** (sola libreria standard per tutti gli script `01`–`15` e per `armai_http.py`).
- Per il solo script WebSocket `16_websocket_state.py` è richiesto `websockets`
  (`pip install -r requirements-optional.txt`).

## Documentazione inclusa

- [REFERENCE.md](REFERENCE.md) — riferimento rapido di endpoint e helper `armai_http.py` con micro-esempi.
- [COORDINATE.md](COORDINATE.md) — sistema di riferimento, assi, giunti, `pitch`/`roll` e quote del tavolo.
- [docs/manuale.md](docs/manuale.md) — manuale utente (sicurezza, accensione in due tempi, WebApp, pose, sequenze, zone vietate).
- [docs/api.md](docs/api.md) — specifica completa delle API REST (`/api/v1`) e WebSocket (`/api/v1/ws`).

Lo schema OpenAPI aggiornato è sempre esposto dal server su `GET /api/v1/openapi.json`.

## Indice degli script

Il modulo condiviso `armai_http.py` incapsula le richieste HTTP di base; `15_raw_http.py` mostra
l'integrazione diretta tramite `urllib` senza helper intermedi.

| File | Caso d'uso | Muove il braccio |
|---|---|---|
| `01_health.py` | Verifica stato del server e titolarità del controllo | no |
| `02_read_state.py` | Lettura di stato operativo, angoli dei giunti e posa TCP | no |
| `03_list_actions.py` | Elenco del catalogo azioni e relativi parametri | no |
| `04_take_control.py` | Acquisizione e rilascio del controllo (token di sessione) | no |
| `05_power.py on/off` | Accensione, parcheggio e spegnimento | sì |
| `06_dry_run.py` | Verifica preventiva di raggiungibilità (`dry_run`) | no |
| `07_move_to.py` | Posizionamento del TCP a coordinate `(x, y, z)` | sì |
| `08_move_relative.py` | Spostamenti lineari relativi (percorso quadrato) | sì |
| `09_move_joints.py` | Movimentazione diretta dei singoli giunti in gradi | sì |
| `10_gripper.py` | Controllo della pinza (apertura, posizionamento, presa) | sì |
| `11_poses.py` | Salvataggio, richiamo ed eliminazione di pose nominate | sì |
| `12_errors.py` | Gestione degli errori e dei codici di stato | no |
| `13_stop.py` | Arresto controllato (`STOP`) e ripresa (`resume`) | sì |
| `14_pick_and_place.py` | Sequenza completa di pick-and-place | sì |
| `15_raw_http.py` | Chiamate dirette alle API con `urllib` (e sintassi `curl`) | sì |
| `16_websocket_state.py` | Monitoraggio dello stato in tempo reale tramite WebSocket | no |
| `17_sim_move_cube.py` | Solo simulatore: sposta o impila un oggetto (cubo, barretta) prendendolo dall'alto | sì |

Gli esempi che prevedono movimentazione richiedono che il braccio sia acceso (`python 05_power.py on`).

## Avvio rapido (simulatore remoto o braccio reale)

Il codice client rimane identico tra simulatore e braccio fisico; è sufficiente configurare la
variabile d'ambiente `ARMAI_URL` (e `ARMAI_PIN` se non si preferisce l'inserimento interattivo a
prompt nascosto):

| | Simulatore remoto (`armai-sim`) | Braccio reale (`armai`) | Simulatore locale *(solo con repo completo)* |
|---|---|---|---|
| `ARMAI_URL` | `http://<HOST-PI>:8001` | `http://<HOST-PI>:8000` | non richiesta (default `http://127.0.0.1:8000`) |
| `ARMAI_PIN` | PIN del simulatore (richiesto a terminale se omesso) | PIN del braccio reale (fornito dall'amministratore) | non richiesta |

PowerShell (Windows):

```powershell
cd armaiPlayground
$env:ARMAI_URL = "http://<HOST-PI>:8001"   # oppure :8000 per il braccio reale
python 01_health.py
python 05_power.py on
python 07_move_to.py
```

Bash / zsh (Linux / macOS):

```bash
cd armaiPlayground
export ARMAI_URL="http://<HOST-PI>:8001"   # oppure :8000 per il braccio reale
python 01_health.py
python 05_power.py on
python 07_move_to.py
```

Aprendo lo stesso indirizzo `ARMAI_URL` nel browser è possibile osservare il braccio (simulato o
reale) nella vista 3D della WebApp mentre gli script vengono eseguiti.

> **Nota sul simulatore remoto (`:8001`):** è completamente isolato dal braccio reale (pose,
> sequenze e zone vietate separate, nessun accesso hardware), ma è condiviso tra gli utenti
> connessi allo stesso server: acquisire il controllo invalida il token dell'eventuale utente
> precedente.

## Concetti fondamentali

1. **Gestione del controllo.** Le operazioni di lettura non richiedono autenticazione. Le
   operazioni di comando richiedono l'acquisizione del controllo tramite `POST /control`, che
   restituisce un token di sessione da inviare nell'header `Authorization: Bearer <token>`. Il
   controllo è esclusivo: un solo client alla volta può inviare comandi e una nuova acquisizione
   invalida il token del titolare precedente.
2. **Esecuzione asincrona delle azioni.** I comandi di movimento restituiscono risposta
   immediatamente dopo l'accettazione della traiettoria, mentre l'esecuzione avviene in modo
   asincrono. Prima di inviare il comando successivo occorre attendere il ritorno allo stato
   `ready` (`wait_until_idle()`): un comando inviato durante il moto sostituisce quello in corso.
3. **Validazione tramite guardie di sicurezza.** Ogni traiettoria viene verificata rispetto a
   limiti dei giunti, zone vietate, collisioni e portata. In caso di rifiuto, la risposta riporta
   un codice `code` e un messaggio diagnostico. L'opzione `?dry_run=true` esegue le medesime
   verifiche senza attivare il movimento.

## Procedure operative di sicurezza sull'hardware reale

- **Accesso coordinato.** L'hardware è unico e il controllo viene riassegnato a chi presenta un
  PIN valido, revocando il token di eventuali altri utenti attivi durante il movimento. Il PIN è
  gestito dall'amministratore e non deve mai essere inserito nel codice sorgente, in file tracciati
  o in comunicazioni testuali.
- **Validazione preliminare in simulazione.** Eseguire e verificare integralmente ogni programma
  sul simulatore prima di passare all'hardware reale; validare i target con `dry_run`.
- **Velocità ridotta nei test iniziali.** Impostare `speed_pct` tra 20 e 30 durante le prime
  esecuzioni sul braccio fisico.
- **Supervisione fisica.** Durante il funzionamento deve essere presente un operatore accanto al
  braccio, con accesso immediato all'interruttore di alimentazione e contatto visivo diretto.
  L'accensione (`05_power.py on`) richiede la conferma visiva che il braccio sia appoggiato nella
  posa di riposo (vedi [docs/manuale.md](docs/manuale.md)).
- **Arresto rapido (`STOP`).** `POST /stop` è invocabile da qualsiasi client senza token; è buona
  prassi mantenere pronto un terminale con `python -c "import armai_http as a; a.post('/stop')"`.
  L'interruzione con `Ctrl+C` all'interno di un blocco `with control(...)` invia automaticamente il
  comando `STOP`.
- **Spegnimento a fine sessione.** Eseguire `python 05_power.py off` per riportare il braccio in
  posa di riposo e disalimentare i servomotori (o completare lo spegnimento fisico seguendo il
  manuale).

## Uso con simulatore locale *(sviluppatori con repository completo)*

Se disponi dell'intero repository `armai`, puoi avviare un simulatore locale isolato dalla radice
del progetto:

```powershell
uv run armai serve --sim --poses tmp/poses-sim.yaml
```

Il server ascolta su `http://127.0.0.1:8000` (valore predefinito di `ARMAI_URL`) e in locale non
richiede PIN. Per più istanze sulla stessa macchina, separa porta, pose e audit:

```powershell
uv run armai serve --sim --port 8001 --poses tmp/poses-8001.yaml --audit-file tmp/audit-8001.log
```
