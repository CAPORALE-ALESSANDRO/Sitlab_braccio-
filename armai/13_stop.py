"""Arresto controllato (STOP) e ripresa (resume).

``POST /stop`` è invocabile senza token: decelera e porta il braccio nello stato ``stopped``, da
cui il titolare del controllo può riprendere con ``resume``. ``POST /estop`` è riservato alle
emergenze: disalimenta i servomotori e richiede una nuova accensione dalla posa di riposo.
Negli script ordinari utilizzare sempre ``STOP``.
"""

import time

from armai_http import control, get_state, post, run_action, wait_until_idle

with control("example13") as token:
    run_action("move_joint", {"joint": "base", "value_deg": 60, "speed_pct": 20}, token)
    time.sleep(1.0)
    print(post("/stop")["result"]["message"])  # nessun token
    time.sleep(0.5)
    print("state:", get_state()["state"])  # stopped
    run_action("resume", token=token)
    run_action("go_home", token=token)
    wait_until_idle()
