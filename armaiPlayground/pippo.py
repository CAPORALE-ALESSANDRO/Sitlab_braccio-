import os
os.environ["ARMAI_URL"] = "http://192.168.103.62:8003"
from armai_http import *

try:
    with control("test") as token:
        run_action("go_home", token=token)
        #print("go_home")
        wait_until_idle()
        run_action("move_joint", {"joint": "base", "value_deg": -15}, token=token)
        #print("move_base")
        wait_until_idle()
        run_action("move_joint", {"joint": "base", "value_deg": 15}, token=token)
        #print("move_base")
        wait_until_idle()
        run_action("move_joint", {"joint": "", "value_deg": 15}, token=token)
        #print("move_base")
        wait_until_idle()
        run_action("gripper_set", {"opening_mm": 20}, token=token)
        #print("move_base")
        wait_until_idle()
except ArmError as e:
    print(e) 