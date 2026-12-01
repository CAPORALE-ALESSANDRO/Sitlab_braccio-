"""Lettura dello stato del braccio: stato operativo, angoli dei giunti e posa del TCP.

I valori riportati corrispondono alla posizione comandata (i servomotori non forniscono
feedback di posizione).
"""

from armai_http import get_state

state = get_state()
print("state:", state["state"])  # off, starting, ready, moving, stopped, parking, fault, estop
if state["commanded"] is None:
    print("braccio spento: nessuna posizione comandata")
else:
    print("joints (deg):", state["commanded"])  # base, shoulder, elbow, wrist_pitch, ...
    pose = state["pose"]
    print(f"tcp: x={pose['x_mm']:.1f} y={pose['y_mm']:.1f} z={pose['z_mm']:.1f} mm")
