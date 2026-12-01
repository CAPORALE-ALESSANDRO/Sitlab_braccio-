"""Movimentazione diretta dei giunti in gradi (i limiti sono esposti da GET /config)."""

from armai_http import control, get, run_action, wait_until_idle

for joint in get("/config")["result"]["joints"]:
    print(f"{joint['name']:<12} limits {joint['limits_deg']}")

with control("example09") as token:
    run_action("move_joint", {"joint": "base", "value_deg": 30}, token)  # singolo giunto
    wait_until_idle()
    run_action("move_joints", {"base": -30, "wrist_roll": 45}, token)  # più giunti simultaneamente
    wait_until_idle()
    run_action("go_home", token=token)
    wait_until_idle()
