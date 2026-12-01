"""Gestione degli errori API: ogni rifiuto espone un codice stabile ``code`` e un messaggio.

Codici principali: control_required (403, token mancante o revocato), wrong_state (409),
invalid_input (422), unreachable / joint_limit / collision / soft_limit (422, guardie di sicurezza).
"""

from armai_http import ArmError, control, run_action

try:
    run_action("move_to", {"x_mm": 180, "y_mm": 0, "z_mm": 120})  # senza token
except ArmError as exc:
    print("1)", exc.code, "-", exc)

with control("example12") as token:
    for args in ({"x_mm": 900, "y_mm": 0, "z_mm": 100}, {"x_mm": "abc", "y_mm": 0, "z_mm": 0}):
        try:
            run_action("move_to", args, token)
        except ArmError as exc:
            print("2)", exc.code, "-", exc)
