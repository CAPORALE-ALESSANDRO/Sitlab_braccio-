"""Spostamenti lineari relativi nel piano orizzontale (percorso quadrato di lato 40 mm)."""

from armai_http import control, run_action, wait_until_idle

square = [(40, 0), (0, 40), (-40, 0), (0, -40)]
with control("example08") as token:
    for dx, dy in square:
        run_action("move_relative", {"dx_mm": dx, "dy_mm": dy}, token)
        wait_until_idle()  # necessario: un comando inviato durante il moto sostituisce il precedente
        print(f"lato ({dx:+}, {dy:+}) fatto")
