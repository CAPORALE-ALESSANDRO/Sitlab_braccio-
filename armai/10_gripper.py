"""Controllo della pinza: apertura massima, posizionamento in mm e chiusura su oggetto."""

from armai_http import control, get_state, run_action, wait_until_idle

with control("example10") as token:
    run_action("gripper_open", token=token)  # apertura massima
    wait_until_idle()
    run_action("gripper_set", {"opening_mm": 20}, token)  # apertura di 20 mm
    wait_until_idle()
    # chiusura controllata su un oggetto largo 15 mm con margine di serraggio di 2 mm
    run_action("gripper_close", {"width_mm": 15, "squeeze_mm": 2}, token)
    wait_until_idle()
    print("gripper_mm:", get_state()["commanded"]["gripper_mm"])
