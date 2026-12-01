"""Pick-and-place adapted for a 42 x 42 x 15 mm parallelepiped standing on edge.

Coordinate reference (config/safety.yaml):
- z = 0 mm is the top surface of the plexiglass plate; the table is at z = -35 mm.
- Standing on its 42 x 15 mm edge, the object spans z in [-35, +7] mm (height 42 mm,
  midpoint at z = -14 mm).
- The real gripper tip sits ~6-8 mm below the commanded z (F3c calibration). Commanding
  z = -7 mm places the real tip at ~-13..-15 mm (around the center of mass, avoiding
  tipping on the narrow 15 mm base).
- Max gripper opening is 54 mm (config/arm.yaml), leaving ~19.5 mm clearance per side on
  the 15 mm grip width.
"""

from armai_http import control, run_action, wait_until_idle

# Object geometry (42 x 42 x 15 mm standing on edge: 15 mm grip width, 42 mm height)
OBJECT_WIDTH_MM = 14
OBJECT_HEIGHT_MM = 42
SQUEEZE_MM = 12  # elastic grip margin -> closes to 5 mm
GRIPPER_MAX_MM = 54

# Vertical geometry: grip near the vertical midpoint to prevent tipping, compensating tip offset
TABLE_Z_MM = -35
TIP_OFFSET_MM = 7
GRIP_HEIGHT_FROM_TABLE_MM = OBJECT_HEIGHT_MM // 2  # 21 mm (center of mass)
GRIP_Z_MM = TABLE_Z_MM + GRIP_HEIGHT_FROM_TABLE_MM + TIP_OFFSET_MM  # -7 mm commanded (~-14 mm real tip)

PITCH = -80  # nearly vertical for straight descents; keeps wrist within reach at z_above = +43 mm
LIFT_MM = 50  # z_cmd = +43 mm -> real tip ~+36 mm (~29 mm above the 42 mm tall object's top at +7 mm)
SPEED_PCT = 75  # conservative speed for initial runs

# Pick and place centers on the table (adapt x_mm/y_mm to your layout, then verify with dry_run)
# Jaw closing azimuth on the table (docs/convenzioni.md §7):
#   0 deg -> jaws close along X (long 42 mm edge lies horizontally, parallel to Y)
#  90 deg -> jaws close along Y (long 42 mm edge lies vertically, parallel to X)
PICK_JAW_YAW_DEG = 0.0
PLACE_JAW_YAW_DEG = 90.0

PICK_BASE = {"x_mm": 180, "y_mm": -60, "z_mm": GRIP_Z_MM, "pitch_deg": PITCH}
PLACE_BASE = {"x_mm": 180, "y_mm": 60, "z_mm": GRIP_Z_MM, "pitch_deg": PITCH}

if OBJECT_WIDTH_MM >= GRIPPER_MAX_MM:
    raise ValueError(f"Object width ({OBJECT_WIDTH_MM} mm) exceeds max gripper opening ({GRIPPER_MAX_MM} mm)")
if OBJECT_WIDTH_MM - SQUEEZE_MM < 0:
    raise ValueError(f"Squeeze ({SQUEEZE_MM} mm) exceeds object width ({OBJECT_WIDTH_MM} mm)")
if GRIP_Z_MM - TIP_OFFSET_MM >= TABLE_Z_MM + OBJECT_HEIGHT_MM:
    raise ValueError("Grip height is above the top of the object")
if (GRIP_Z_MM + LIFT_MM - TIP_OFFSET_MM) <= TABLE_Z_MM + OBJECT_HEIGHT_MM:
    raise ValueError("Lift height does not clear the top of the object")


def with_table_yaw(point: dict[str, float], jaw_yaw_deg: float) -> dict[str, float]:
    """Compute wrist_roll so jaws close along jaw_yaw_deg in the table frame (0=X, 90=Y).

    Uses dry_run to read the exact base angle q1 (including lateral offset e), then applies
    roll = q1 + 90 - jaw_yaw wrapped into [-90, 90) (180-deg gripper symmetry).
    """
    base_deg = float(run_action("move_to", point, dry_run=True)["end"]["base"])
    roll_deg = ((base_deg + 90.0 - jaw_yaw_deg + 90.0) % 180.0) - 90.0
    return {**point, "roll_deg": round(roll_deg, 2)}


def above(point: dict[str, float]) -> dict[str, float]:
    return {**point, "z_mm": point["z_mm"] + LIFT_MM}


def with_speed(point: dict[str, float]) -> dict[str, float]:
    return {**point, "speed_pct": SPEED_PCT}


def transfer(
    src: dict[str, float],
    dst: dict[str, float],
    *,
    already_above: bool = False,
) -> list[tuple[str, dict[str, float]]]:
    """Build pick-and-place steps from src to dst; skip positioning if already hovering open above src."""
    approach = [] if already_above else [("gripper_open", {}), ("move_to", with_speed(above(src)))]
    return [
        *approach,
        ("move_linear", with_speed(src)),
        ("gripper_close", {"width_mm": OBJECT_WIDTH_MM, "squeeze_mm": SQUEEZE_MM}),
        ("move_linear", with_speed(above(src))),
        ("move_to", with_speed(above(dst))),
        ("move_linear", with_speed(dst)),
        ("gripper_open", {}),
        ("move_linear", with_speed(above(dst))),
    ]


# 1) Resolve exact wrist_roll for each waypoint and verify reachability (dry_run: no token, no motion)
PICK = with_table_yaw(PICK_BASE, PICK_JAW_YAW_DEG)
PLACE = with_table_yaw(PLACE_BASE, PLACE_JAW_YAW_DEG)

for point in (PICK, above(PICK), PLACE, above(PLACE)):
    run_action("move_to", point, dry_run=True)  # raises ArmError if any guard rejects the point

# Round trip: PICK (horizontal) -> PLACE (vertical) -> PICK (horizontal) -> home
steps = [
    *transfer(PICK, PLACE),
    *transfer(PLACE, PICK, already_above=True),
    ("go_home", {"speed_pct": SPEED_PCT}),
]

# 2) Execute one step at a time; guards re-check every trajectory
with control("example14") as token:
    for name, args in steps:
        print("->", name, args)
        run_action(name, args, token)
        wait_until_idle()
