"""Gestione delle pose nominate: salvataggio, richiamo ed eliminazione (home e rest sono predefinite)."""

from armai_http import control, get, run_action, wait_until_idle

with control("example11") as token:
    run_action("move_to", {"x_mm": 180, "y_mm": 60, "z_mm": 100}, token)
    wait_until_idle()
    run_action("save_pose", {"name": "example11", "overwrite": True}, token)  # posa attuale
    run_action("go_home", token=token)
    wait_until_idle()
    run_action("go_to_pose", {"name": "example11"}, token)
    wait_until_idle()
    print("poses:", [p["name"] for p in get("/poses")["result"]["poses"]])
    run_action("delete_pose", {"name": "example11"}, token)
