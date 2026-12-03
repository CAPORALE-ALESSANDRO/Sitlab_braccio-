import os

# Definire ARMAI_URL PRIMA di importare armai_http (opzionale per il default locale)
os.environ["ARMAI_URL"] = "http://192.168.103.62:8003"      # sostituire con http://<host>:8000 per un server remoto

# import sys
# sys.path.insert(0, r".\armaiPlayground-0.1.0\armaiPlayground")

from armai_http import *

try:
    with control("azione1") as tokenAzione1:           # POST /control -> ottiene il token; all'uscita DELETE /control (Ctrl+C -> STOP)
        run_action("move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120}, tokenAzione1)  # POST /actions/move_to
        wait_until_idle()                              # polling GET /state fino al completamento del moto
        run_action("gripper_open", token=tokenAzione1) # POST /actions/gripper_open
        wait_until_idle()
        run_action("go_home", token=tokenAzione1)      # POST /actions/go_home
        wait_until_idle()
    print(get_state()["pose"])                         # GET /state -> posa comandata finale
except ArmError as e:
    print(e.status, e.code, e.details)                 # errori HTTP o guardie di sicurezza