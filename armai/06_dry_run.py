"""Validazione preventiva di un movimento tramite ``?dry_run=true``.

Non richiede token di controllo né braccio acceso. Le guardie di sicurezza eseguono gli stessi
controlli del movimento reale, consentendo di verificare in anticipo la raggiungibilità dei target.
"""

from armai_http import post

targets = [(150, 0, 100), (150, 0, -20), (900, 0, 100)]
for x, y, z in targets:
    reply = post("/actions/move_to?dry_run=true", {"x_mm": x, "y_mm": y, "z_mm": z})
    if reply["ok"]:
        print(f"({x}, {y}, {z}) ok, durata {reply['result']['duration_s']:.1f} s")
    else:  # HTTP 200 con ok=false: rifiutato dalle guardie
        print(f"({x}, {y}, {z}) NO {reply['error']['code']}: {reply['error']['message']}")
