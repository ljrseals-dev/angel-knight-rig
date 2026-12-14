"""
Angel Knight move set for Blender 3.6+ / 4.x
Run AFTER build_angel_knight_rig.py (needs the "AngelKnight_Rig" armature).

Creates 5 actions (fake-user protected, 60 fps):
  AK_idle                   loop, breathing + cape/wing sway
  AK_aegis_reppuken         neutral special, horizontal slash -> ground wave
  AK_seraphim_rising_slash  anti-air / reversal, wing-boosted uppercut
  AK_halo_sanctuary         counter / parry, crossed-arm stance + radial burst
  AK_judgment_storm         exceed super, hover -> slam -> light pillars

Each action carries timeline markers for gameplay and VFX hooks:
  HIT_ON / HIT_OFF  hitbox active window
  VFX_*             trigger frames for particles / trails / shockwaves
Frame data is also stored on the rig as rig["frame_data"] (JSON).

NOTE ON AXES: the rig bones were built with roll 0, so local axes are
approximate. Poses are authored as degrees on local X/Y/Z. If a limb bends
the wrong way, flip that bone's sign in the pose dict and re-run. Left/right
pairs use sym(), which mirrors Y and Z for the right side.
"""
import json
import math
import bpy

RIG_NAME = "AngelKnight_Rig"
FPS = 60


# ---------------------------------------------------------------- helpers
def sym(pose, base, x, y, z):
    """Set a mirrored pair; right side mirrors Y and Z."""
    pose[f"{base}.L"] = (x, y, z)
    pose[f"{base}.R"] = (x, -y, -z)


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)


def key_pose(rig, frame, pose):
    """pose: {bone: (rx, ry, rz) degrees}. 'root' takes (forward, up) in metres."""
    for name, val in pose.items():
        pb = rig.pose.bones.get(name)
        if pb is None:
            continue
        if name == "root":
            fwd, up = val
            # root bone points +Z: local Y = world up, local Z = world forward(-Y)
            pb.location = (0, up, fwd)
            pb.keyframe_insert("location", frame=frame)
        else:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = tuple(math.radians(a) for a in val)
            pb.keyframe_insert("rotation_euler", frame=frame)


def build_action(rig, name, keys, length, markers):
    reset_pose(rig)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = action

    used = set()
    for pose in keys.values():
        used.update(pose.keys())
    rest = {b: ((0, 0) if b == "root" else (0, 0, 0)) for b in used}

    key_pose(rig, 1, rest)  # self-contained: start at rest
    for frame in sorted(keys):
        key_pose(rig, frame, keys[frame])
    key_pose(rig, length, rest)  # and end at rest

    for frame, label in markers:
        m = action.pose_markers.new(label)
        m.frame = frame
    action.frame_range = (1, length)
    return action


# ------------------------------------------------------------------ moves
def idle():
    k = {}
    for f, breath, sway in ((1, 0, 0), (30, 2.0, 3.0), (60, 0, 0)):
        p = {"spine_02": (breath, 0, 0), "spine_03": (breath * 0.5, 0, 0)}
        sym(p, "upper_arm", 0, 0, 0)
        sym(p, "wing_upper", sway, 0, sway * 0.5)
        sym(p, "wing_fore", sway * 0.6, 0, 0)
        for i in range(1, 6):
            p[f"cape{i}_01"] = (sway * 1.5, 0, 0)
            p[f"cape{i}_02"] = (sway * 2.0, 0, 0)
        k[f] = p
    return k, 60, [(1, "LOOP_START"), (60, "LOOP_END")]


def aegis_reppuken():
    k = {}
    # windup: sword hand back, torso twist, lean in
    p = {"root": (0.0, -0.08), "spine_01": (0, 0, 15), "spine_02": (0, 0, 20), "spine_03": (0, 0, 15)}
    p["upper_arm.R"] = (0, 40, 70)
    p["forearm.R"] = (0, 0, 40)
    sym(p, "thigh", 10, 0, 0)
    sym(p, "wing_upper", 10, 0, 10)
    k[14] = p
    # strike: lunge forward, torso unwinds, sword sweeps
    p = {"root": (0.35, -0.05), "spine_01": (0, 0, -20), "spine_02": (0, 0, -30), "spine_03": (0, 0, -25)}
    p["upper_arm.R"] = (0, -60, -70)
    p["forearm.R"] = (0, 0, -10)
    p["thigh.L"] = (-35, 0, 0)
    p["thigh.R"] = (20, 0, 0)
    sym(p, "wing_upper", -15, 0, -15)
    for i in range(1, 6):
        p[f"cape{i}_01"] = (-20, 0, 0)
        p[f"cape{i}_02"] = (-35, 0, 0)
    k[20] = p
    # follow-through
    p = {"root": (0.40, -0.04), "spine_02": (0, 0, -35), "spine_03": (0, 0, -30)}
    p["upper_arm.R"] = (0, -80, -90)
    p["thigh.L"] = (-35, 0, 0)
    p["thigh.R"] = (20, 0, 0)
    for i in range(1, 6):
        p[f"cape{i}_01"] = (10, 0, 0)
        p[f"cape{i}_02"] = (25, 0, 0)
    k[30] = p
    markers = [(14, "VFX_WINDUP_GLOW"), (18, "HIT_ON"), (20, "VFX_WAVE_SPAWN"),
               (20, "VFX_BLADE_TRAIL"), (26, "HIT_OFF")]
    return k, 54, markers


def seraphim_rising_slash():
    k = {}
    # crouch
    p = {"root": (0, -0.22), "spine_01": (20, 0, 0), "spine_02": (15, 0, 0)}
    sym(p, "thigh", 50, 0, 0)
    sym(p, "shin", -70, 0, 0)
    p["upper_arm.R"] = (0, 20, 30)
    sym(p, "wing_upper", 20, 0, 20)
    k[8] = p
    # launch: wing burst, uppercut
    p = {"root": (0.10, 0.85), "spine_01": (-10, 0, 0), "spine_02": (-15, 0, 0)}
    sym(p, "thigh", -10, 0, 0)
    sym(p, "shin", 20, 0, 0)
    p["upper_arm.R"] = (-130, 0, 0)
    p["forearm.R"] = (-20, 0, 0)
    sym(p, "wing_root", 0, 0, 10)
    sym(p, "wing_upper", -45, 0, -35)
    sym(p, "wing_fore", -30, 0, -20)
    for i in range(1, 6):
        p[f"cape{i}_01"] = (30, 0, 0)
        p[f"cape{i}_02"] = (50, 0, 0)
    k[16] = p
    # apex, wings thrown wide
    p = {"root": (0.10, 1.20), "spine_02": (-20, 0, 0)}
    p["upper_arm.R"] = (-150, 0, 0)
    sym(p, "wing_upper", -60, 0, -50)
    sym(p, "wing_fore", -40, 0, -30)
    sym(p, "thigh", 15, 0, 0)
    sym(p, "shin", -35, 0, 0)
    k[26] = p
    # descent
    p = {"root": (0.10, 0.25), "spine_01": (10, 0, 0)}
    p["upper_arm.R"] = (-60, 0, 0)
    sym(p, "wing_upper", 10, 0, 10)
    sym(p, "thigh", 20, 0, 0)
    sym(p, "shin", -30, 0, 0)
    k[40] = p
    markers = [(8, "VFX_FEATHER_BURST"), (12, "HIT_ON"), (16, "VFX_VERTICAL_TRAIL"),
               (24, "HIT_OFF"), (46, "LAND_DUST")]
    return k, 62, markers


def halo_sanctuary():
    k = {}
    # guard: arms crossed over the chest cross
    p = {"spine_02": (-5, 0, 0), "head": (5, 0, 0)}
    p["upper_arm.L"] = (0, -40, 60)
    p["upper_arm.R"] = (0, 40, -60)
    p["forearm.L"] = (0, 0, 100)
    p["forearm.R"] = (0, 0, -100)
    sym(p, "wing_upper", 5, 0, 10)
    sym(p, "thigh", 5, 0, 0)
    k[8] = p
    # hold (absorb)
    k[20] = dict(p, spine_02=(-8, 0, 0))
    # burst: arms snap open, wings flare, chest pushes out
    p = {"spine_02": (-15, 0, 0), "spine_03": (-10, 0, 0), "head": (-8, 0, 0)}
    p["upper_arm.L"] = (0, 30, 20)
    p["upper_arm.R"] = (0, -30, -20)
    sym(p, "wing_upper", -30, 0, -30)
    sym(p, "wing_fore", -20, 0, -20)
    for i in range(1, 6):
        p[f"cape{i}_01"] = (25, 0, 0)
        p[f"cape{i}_02"] = (40, 0, 0)
    k[26] = p
    markers = [(8, "GUARD_ON"), (8, "VFX_CROSS_GLOW"), (20, "PARRY_WINDOW_END"),
               (22, "COUNTER_TRIGGER"), (26, "VFX_RADIAL_SHOCKWAVE"),
               (26, "HIT_ON"), (32, "HIT_OFF")]
    return k, 50, markers


def judgment_storm():
    k = {}
    # rise
    p = {"root": (0, 0.9), "spine_02": (-10, 0, 0)}
    p["upper_arm.R"] = (-170, 0, 0)
    p["upper_arm.L"] = (-60, 0, 20)
    sym(p, "wing_upper", -55, 0, -45)
    sym(p, "wing_fore", -40, 0, -30)
    sym(p, "thigh", 10, 0, 0)
    for i in range(1, 6):
        p[f"cape{i}_01"] = (20, 0, 0)
        p[f"cape{i}_02"] = (35, 0, 0)
    k[30] = p
    # hold at apex, wings fully spread
    k[50] = dict(p, root=(0, 1.05))
    # slam
    p = {"root": (0.15, -0.05), "spine_01": (30, 0, 0), "spine_02": (25, 0, 0), "head": (15, 0, 0)}
    p["upper_arm.R"] = (-20, 0, 0)
    p["upper_arm.L"] = (-20, 0, 0)
    sym(p, "thigh", 40, 0, 0)
    sym(p, "shin", -60, 0, 0)
    sym(p, "wing_upper", 20, 0, 20)
    for i in range(1, 6):
        p[f"cape{i}_01"] = (-25, 0, 0)
        p[f"cape{i}_02"] = (-40, 0, 0)
    k[58] = p
    # recover from slam
    p = {"root": (0.15, -0.12), "spine_01": (20, 0, 0)}
    p["upper_arm.R"] = (-20, 0, 0)
    sym(p, "thigh", 40, 0, 0)
    sym(p, "shin", -60, 0, 0)
    k[78] = p
    markers = [(1, "SUPER_FLASH"), (30, "VFX_WING_SPREAD"), (50, "VFX_CHARGE_PEAK"),
               (56, "HIT_ON"), (58, "VFX_FLOOR_IMPACT"), (58, "VFX_LIGHT_PILLARS"),
               (70, "HIT_OFF")]
    return k, 100, markers


MOVES = {
    "AK_idle": idle,
    "AK_aegis_reppuken": aegis_reppuken,
    "AK_seraphim_rising_slash": seraphim_rising_slash,
    "AK_halo_sanctuary": halo_sanctuary,
    "AK_judgment_storm": judgment_storm,
}


def frame_data(markers, length):
    on = [f for f, n in markers if n == "HIT_ON"]
    off = [f for f, n in markers if n == "HIT_OFF"]
    if not on or not off:
        return {"total": length}
    return {"startup": on[0] - 1, "active": off[-1] - on[0], "recovery": length - off[-1], "total": length}


def main():
    rig = bpy.data.objects.get(RIG_NAME)
    if rig is None:
        raise RuntimeError(f"'{RIG_NAME}' not found. Run build_angel_knight_rig.py first.")
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.context.scene.render.fps = FPS

    table = {}
    first = None
    for name, fn in MOVES.items():
        keys, length, markers = fn()
        action = build_action(rig, name, keys, length, markers)
        table[name] = frame_data(markers, length)
        first = first or action

    reset_pose(rig)
    rig.animation_data.action = first
    bpy.context.scene.frame_end = first.frame_range[1]
    rig["frame_data"] = json.dumps(table)
    bpy.ops.object.mode_set(mode="OBJECT")

    print("Move set built (60 fps):")
    for n, d in table.items():
        print(f"  {n}: {d}")


main()
