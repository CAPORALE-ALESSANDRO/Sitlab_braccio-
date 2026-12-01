"""Gestione dell'accensione e dello spegnimento del braccio.

    python 05_power.py on    # avvio dalla posa di riposo e spostamento in "home" (~8 s)
    python 05_power.py off   # parcheggio: home, posa di riposo e spegnimento servo (~7 s)

Nota operativa: sull'hardware reale l'accensione richiede la conferma visiva di un operatore
che il braccio sia nella posa di riposo (``rest_confirmed``). Lo script richiede tale conferma
anche in ambiente di simulazione.
"""

import sys

from armai_http import get_state, release_control, run_action, take_control, wait_until_idle

command = sys.argv[1] if len(sys.argv) > 1 else "on"
token = take_control("example05")
try:
    state = get_state()["state"]
    if command == "on" and state == "stopped":
        run_action("resume", token=token)  # ripresa dopo uno stato di STOP
    elif command == "on" and state in ("off", "estop"):
        if input("Il braccio è nella posa di riposo? [s/N] ").strip().lower() != "s":
            sys.exit("accensione annullata")
        run_action("power_on", {"rest_confirmed": True}, token)
    elif command == "off" and state in ("ready", "moving", "stopped"):
        run_action("park", token=token)
    print("state:", wait_until_idle())
finally:
    release_control(token)
