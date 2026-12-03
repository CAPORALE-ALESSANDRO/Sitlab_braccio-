# API di ArmAI (v1)

Avvio in simulazione: `uv run armai serve --sim` (ascolta su `http://127.0.0.1:8000`). Schema
OpenAPI: `GET /api/v1/openapi.json` (da cui generare i tipi TypeScript). Scelte: ADR 004.
La posizione è sempre quella **comandata**, mai misurata. Unità: mm e gradi.

## Risposte
- Azione: `{ok, action, dry_run, result, error}`. Errore HTTP: `{ok: false, error}`.
- `error = {code, message (italiano), guard, details}`. Codici: `invalid_input` 422,
  `wrong_state` 409, `rejected` 409, `control_required`/`bad_pin` 403 (guard `G10`), `locked_out`
  429, guardie (`soft_limit`, `collision`, `reach_limit`, `flipped_pose`, `trajectory_violation`
  con la causa in `details.cause`, `planning_failed`, `unreachable`, `joint_limit`) 422,
  `planning_cancelled` 409, `output_fault` 503, `pose_*`, `keepout_invalid` 422,
  `keepout_version_conflict` 409, `keepout_warnings_unconfirmed` 409, `pose_in_use` 409,
  `sequence_not_found` 404, `sequence_exists` 409, `sequence_invalid` 422, `library_invalid` 422,
  `library_conflicts` 409; editor degli oggetti simulati (F13c): `sim_object_invalid` 422 (motivi
  in `details.errors`; con `dry_run` risposta 200 `ok: false`), `sim_scenario_invalid` 422,
  `sim_version_conflict` 409, `sim_scenario_conflict` 409, `sim_warnings_unconfirmed` 409,
  `sim_scenario_exists` 409, `sim_scenario_not_found` 404; posizioni con nome (F14a):
  `position_set_invalid` 422 (con `dry_run` risposta 200 `ok: false`), `position_set_exists` 409,
  `position_set_not_found` 404; sequenze-mosse (F14c): `move_sequence_invalid` 422 (motivi in
  `details.errors`), `move_sequence_exists` 409, `move_sequence_not_found` 404, `move_rejected` 422
  (`details`: `move`, `object_name`, `from_position`, `to_position`, `step`, `step_label`,
  `reason`, `cause` con codice e guardia).
- Con `?dry_run=true` un movimento che le guardie rifiuterebbero risponde **200 con `ok: false`**.

## REST (`/api/v1`)
| Metodo e percorso | Cosa |
|---|---|
| `GET /health`, `GET /actions` | stato del server; catalogo con schema JSON degli input |
| `POST /actions/<nome>?dry_run=` | qualunque azione del registro (corpo = input) |
| `GET /state`, `/config`, `/workspace?step_mm=` | letture (alias di `get_state`, `get_config`, `get_workspace_info`); `/config` include anche `keepout` in mm |
| `GET /poses`, `PUT /poses/<nome>`, `DELETE /poses/<nome>`, `POST /poses/<nome>/go?speed_pct=&dry_run=` | pose |
| `GET /keepout`, `POST /keepout/verify`, `PUT /keepout` | zone vietate a celle (F12a/F12b): lettura con versione e limiti (`GET`), verifica bozza (`POST`: serve G10, max 50 000 box; restituisce `valid`, `errors`, `warnings`, conteggi), salvataggio atomico (`PUT`: serve G10 + stato `OFF` + `base_version` + eventuale `confirm_warnings`) |
| `GET /poses`, … `DELETE /poses/<nome>?force=` | `force=true` se la posa è usata da una sequenza (altrimenti 409 `pose_in_use`) |
| `POST /actions/list_sequences`, `save_sequence`, `delete_sequence`, `run_sequence` | sequenze (F8, ADR 021): `run_sequence {name, repeat}` esegue solo sequenze salvate; con `steps` solo in `dry_run` |
| `POST /actions/export_library`, `import_library {text, overwrite}` | pose dell'utente + sequenze in YAML; l'import valida tutto e senza `overwrite` rifiuta i nomi esistenti (409 `library_conflicts`) |
| `POST /actions/get_audit {limit, who, what}` | ultime righe dell'audit (sola lettura, anche senza controllo) |
| `POST /actions/keep_ready` | rinvia l'auto-parcheggio G11 (`status.auto_park_in_s` dice quanto manca) |
| `GET /sim/objects?position_set=`, `POST /sim/objects/reset` | mondo simulato (F13a, ADR 023, solo con `--sim`): oggetti con centro, quaternione, yaw, `on`, `held`, `grip` e, se `position_set` è indicato (F14a), il campo dedotto `position` (alias di `list_sim_objects`, lettura libera; `enabled: false` senza mondo); «rimetti a posto» (`reset_sim_objects`: serve G10, braccio fermo: stati off/ready/stopped/fault/estop) |
| `POST /sim/objects?dry_run=`, `PUT /sim/objects?dry_run=`, `DELETE /sim/objects/<nome>?base_version=` | editor degli oggetti simulati (F13c, ADR 025; alias di `create_sim_object`, `update_sim_object`, `delete_sim_object`): corpo `{base_version, object: {name, label, color, size_mm, x_mm, y_mm, yaw_deg}}`, la quota e il supporto li calcola il server; servono G10, braccio fermo e pinza vuota (`dry_run` = anteprima, anche senza controllo); risultato `{applied, object, warnings, world}` |
| `POST /sim/scenario/save?dry_run=`, `POST /sim/scenario/load` | «Salva come scenario» (`{base_version, scenario_version, confirm_warnings, name?, overwrite?}`: verifica, backup, audit; `dry_run` = solo verifica; con `name` anche nella libreria `sim_scenarios/<name>.yaml`, `sim_scenario_exists` 409 senza `overwrite`) e «Carica scenario» (`{base_version, name?}`: rilegge il file di partenza, o carica lo scenario con nome e lo rende di partenza; `sim_scenario_not_found` 404). `list_sim_objects` dà anche `scenario_version` e `matches_scenario` |
| `GET /sim/scenarios`, `DELETE /sim/scenarios/<nome>` | scenari con nome (alias di `list_sim_scenarios`, lettura: nome, oggetti, versione, `is_start`, `error`; e di `delete_sim_scenario`, G10: il file va nei backup) |
| `GET /sim/positions`, `GET /sim/positions/<nome>` | insiemi di posizioni con nome sul piano (F14a, ADR 028; alias di `list_position_sets` e `get_position_set`, lettura libera, anche MCP `llm=True`): elenco e dettaglio (`name`, `piano`, `label`, `min_distance_mm`, `match_tolerance_mm`, `version`, `positions`) |
| `POST /sim/positions?dry_run=`, `DELETE /sim/positions/<nome>` | salvataggio atomico con backup (`save_position_set`: `{position_set, overwrite?}`, `position_set_exists` 409 senza `overwrite`, `dry_run` = solo verifica; il risultato dice `exists` se il nome c'è già, F14d) ed eliminazione nei backup (`delete_position_set`); servono G10 e `--sim`, mai esposti all'AI |
| `GET /sim/moves`, `GET /sim/moves/<nome>` | sequenze-mosse (F14c, ADR 030, solo con `--sim`; alias di `list_move_sequences` e `get_move_sequence`, lettura libera, anche MCP): elenco (`enabled`, `move_sequences` con `move_count`, `version`, `error`) e dettaglio (`version`, `sequence` con le chiavi del file: `position_set`, `grasp` (con `pitch_deg` numero o `"auto"` e `max_tilt_deg`, ADR 031), `scenario` o `layout`, `moves[{from,object,to}]`) |
| `POST /sim/moves?dry_run=`, `DELETE /sim/moves/<nome>` | salvataggio atomico con backup (`save_move_sequence`: `{sequence, overwrite?}`) ed eliminazione nei backup (`delete_move_sequence`); G10, mai esposti all'AI |
| `POST /sim/moves/<nome>/verify` | verifica dell'intera sequenza sul mondo previsto (`verify_move_sequence`, lettura, non esposta all'AI; STOP la annulla): `ok`, `total_moves`, `verified_moves[]` (con `pick_pitch_deg`, `place_pitch_deg` e `tilt_deg`, inclinazione del pezzo al rilascio: F14e, ADR 031), `failure` (`move` da 1, 0 = disposizione iniziale; `object_name`, `from_position`, `to_position`, `step`, `step_label`, `reason`, `message`, `error`), `motion_duration_s`, `elapsed_s` |
| `POST /sim/moves/<nome>/layout?dry_run=` | «Metti la disposizione iniziale» (`set_move_sequence_layout`: G10, braccio fermo, pinza vuota); risultato come `GET /sim/objects` |
| `POST /sim/moves/<nome>/run?move=&dry_run=`, `GET /sim/move-run` | esecuzione di tutta la sequenza o della sola mossa `move` (`run_move_sequence`: G10, `READY`; risultato `{run, first_move}`; `dry_run` pianifica la prima mossa) e avanzamento (`get_move_run`: `run` = `{sequence, state: in_corso\|completata\|fermata\|interrotta, total_moves, selected, done, current, message}` o null). Nessuna ripresa dopo STOP |
| `POST /sim/move-object?dry_run=` | «porta oggetto in posizione» (`move_object`: `{position_set, to, object?, from_position?, grasp?}`; G10, `READY`, solo `--sim`; anche tool MCP): una mossa sola dal mondo e dalla posa attuali, presa predefinita con `pitch_deg: auto`; risultato come `run_move_sequence`, avanzamento in `GET /sim/move-run` (`sequence` = `(porta oggetto)`); `dry_run` dice solo se si può fare (ADR 030) |
| `POST /stop`, `POST /estop` | **chiunque**, senza token |
| `GET /control`, `POST /control {pin, name}`, `DELETE /control` | lock G10: stato, prendi (→ `client_id`, `token`), rilascia |

Per comandare: `Authorization: Bearer <token>`. Letture e anteprime non lo richiedono.

## WebSocket `/api/v1/ws`
Descritto in testa a `src/armai/api/ws.py`. Riassunto: all'apertura `hello`; poi `state` a 20 Hz
(`status` come `get_state`, più `control: {holder, label, you}`). Messaggi del client:
`take_control {pin,name}`, `auth {token}`, `release_control`, `jog_start {mode, velocities}`,
`jog {velocities}` (velocità correnti, vale come heartbeat: ogni ~100 ms finché il pulsante è
premuto), `heartbeat` (solo deadman), `jog_stop`, `stop`, `estop` (da chiunque, mai in coda),
`action {name,args,dry_run,id}`, `position_set {name}` (F14a: imposta l'insieme di posizioni
per questa connessione così i messaggi `objects` includono `position_set` e `position` dedotta per
ogni oggetto libero; F14d: `position_set_version`, e il messaggio riparte anche quando il file
dell'insieme cambia o sparisce), `ping`. Risposte: `ack`, `result`, `error {id?, error}`,
`control`, `pong`. **In simulazione con oggetti (F13a):** `objects` (come `list_sim_objects` più
`type`) alla connessione e solo quando `version` cambia (presa, rilascio, «rimetti a posto»):
l'oggetto tenuto ha `grip`, la posa relativa al frame `wrist_roll`, e segue la catena senza altri
messaggi; anche dopo ogni modifica dell'editor e «Salva/Carica scenario» (F13c), con
`scenario_version`, `matches_scenario` e per ogni oggetto libero `shape` (la forma da modificare). Lo `status` di `state` ha due campi in più: `gripper_shown_mm` (apertura da disegnare,
mai sotto la larghezza dell'oggetto tenuto; `commanded.gripper_mm` resta quella comandata) e
`objects_version` (`null` senza mondo simulato). Il jog si ferma da solo dopo 300 ms senza messaggi (G9), dopo 30 s senza
nuove velocità e alla disconnessione del titolare.

## Client web
La WebApp di `web/` (F6a) usa questo protocollo: i tipi dei risultati sono **generati** da
`/api/v1/openapi.json` in `web/src/api/schema.d.ts` (`npm run gen:api`); i messaggi del WebSocket,
non presenti nello schema, sono descritti a mano in `web/src/api/types.ts`. Chi cambia un modello
Python rigenera i tipi (`tests/test_webapp_types.py` lo controlla). La UI non manda mai `heartbeat`:
il jog (giunti o cartesiano) si tiene vivo con `jog`. Le anteprime della vista 3D sono azioni con
`dry_run: true` sul WebSocket (al più ~15 al secondo, una in volo); `GET /workspace?step_mm=10`
alimenta il volume raggiungibile. Vedi `docs/webapp.md`.

## Playground per utenti (`armaiPlayground/`)
`armaiPlayground/`: casi d'uso elementari in Python (solo libreria standard), una reference a micro
esempi (`armaiPlayground/REFERENCE.md`), le convenzioni sulle coordinate
(`armaiPlayground/COORDINATE.md`) e il passaggio dal simulatore al braccio vero
(`armaiPlayground/README.md`). Pacchetto distribuibile generabile con `tools/build_playground.py`.

## Client MCP
`armai mcp` (F9) è un altro client di questa API: legge `GET /actions`, espone come tool solo le
azioni `llm=True`, prende il controllo con `POST /control` solo se `GET /control` dice che è libero e
lancia le azioni con `POST /actions/<nome>`. Vedi `docs/mcp.md` e ADR 010.

## Dopo un E-STOP hardware (per la UI)
`status.state == "estop"` o la procedura in `estop_procedure` (anche in `hello`): prima E-STOP
software (spegne le uscite), `status.outputs_off == true` → si può riarmare l'interruttore, poi
nuova accensione dal riposo. Se `outputs_unknown == true` lo spegnimento è fallito: usare
l'interruttore di alimentazione.
