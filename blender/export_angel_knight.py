"""
Angel Knight export for Blender 3.6+ / 4.x
Run AFTER build_angel_knight_rig.py and build_angel_knight_moves.py.

Writes to <blend folder>/export/ (or the system temp folder if unsaved):
  angel_knight.glb        mesh + rig + halo + all AK_* animations
  angel_knight_moves.json gameplay data for any engine (Godot, Unity, custom)

JSON contents per move:
  fps, frame range, duration, loop flag
  frame data (startup / active / recovery / total) in frames and seconds
  hit windows  (HIT_ON -> HIT_OFF pairs)
  vfx events   (VFX_* markers with frame + time)
  other markers (GUARD_ON, PARRY_WINDOW_END, COUNTER_TRIGGER, LAND_DUST, ...)
Plus rig-level data: spring chains (cape / tabard / feathers), attach bones.
"""
import json
import os
import re
import tempfile
import bpy

RIG_NAME = "AngelKnight_Rig"
MESH_NAME = "Knight"
HALO_NAME = "Halo"
PREFIX = "AK_"


def out_dir():
    base = bpy.path.abspath("//") if bpy.data.filepath else tempfile.gettempdir()
    d = os.path.join(base, "export")
    os.makedirs(d, exist_ok=True)
    return d


def move_entry(action, fps):
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    marks = sorted(((m.frame, m.name) for m in action.pose_markers))

    def ev(frame, name):
        return {"name": name, "frame": frame, "time": round((frame - start) / fps, 4)}

    ons = [f for f, n in marks if n == "HIT_ON"]
    offs = [f for f, n in marks if n == "HIT_OFF"]
    windows = [
        {"on": ev(a, "HIT_ON"), "off": ev(b, "HIT_OFF"),
         "active_frames": b - a,
         "active_seconds": round((b - a) / fps, 4)}
        for a, b in zip(ons, offs)
    ]
    fd = {"total_frames": end - start}
    if ons and offs:
        fd.update({
            "startup_frames": ons[0] - start,
            "active_frames": offs[-1] - ons[0],
            "recovery_frames": end - offs[-1],
        })
        fd["startup_seconds"] = round(fd["startup_frames"] / fps, 4)
        fd["active_seconds"] = round(fd["active_frames"] / fps, 4)
        fd["recovery_seconds"] = round(fd["recovery_frames"] / fps, 4)

    return {
        "action": action.name,
        "move": action.name[len(PREFIX):] if action.name.startswith(PREFIX) else action.name,
        "fps": fps,
        "frame_start": start,
        "frame_end": end,
        "duration_seconds": round((end - start) / fps, 4),
        "loop": any(n == "LOOP_END" for _, n in marks),
        "frame_data": fd,
        "hit_windows": windows,
        "vfx_events": [ev(f, n) for f, n in marks if n.startswith("VFX_")],
        "other_markers": [ev(f, n) for f, n in marks
                          if not n.startswith("VFX_") and n not in ("HIT_ON", "HIT_OFF")],
    }


def spring_chains(rig):
    """Group spring-tagged bones into chains by prefix, ordered root -> tip."""
    groups = {}
    for pb in rig.pose.bones:
        if pb.get("spring"):
            m = re.match(r"^(.*)_(\d+)$", pb.name)
            if not m:
                continue
            groups.setdefault(m.group(1), []).append((int(m.group(2)), pb.name))
    chains = []
    for key in sorted(groups):
        bones = [n for _, n in sorted(groups[key])]
        kind = ("cape" if key.startswith("cape") else
                "tabard" if key.startswith("tabard") else "feather")
        chains.append({"id": key, "kind": kind, "bones": bones,
                       "parent": rig.data.bones[bones[0]].parent.name
                       if rig.data.bones[bones[0]].parent else None})
    return chains


def stage_nla(rig):
    """Push every AK_ action into its own NLA track so the glTF exporter emits them all."""
    ad = rig.animation_data
    if ad is None:
        ad = rig.animation_data_create()
    for t in list(ad.nla_tracks):
        if t.name.startswith(PREFIX):
            ad.nla_tracks.remove(t)
    actions = sorted((a for a in bpy.data.actions if a.name.startswith(PREFIX)),
                     key=lambda a: a.name)
    for a in actions:
        track = ad.nla_tracks.new()
        track.name = a.name
        strip = track.strips.new(a.name, int(a.frame_range[0]), a)
        strip.name = a.name
    ad.action = None
    return actions


def export_glb(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    base = dict(filepath=path, export_format="GLB", use_selection=True,
                export_apply=False, export_skins=True, export_animations=True)
    try:  # Blender 4.x
        bpy.ops.export_scene.gltf(**base, export_animation_mode="NLA_TRACKS")
    except TypeError:  # Blender 3.6
        bpy.ops.export_scene.gltf(**base, export_nla_strips=True)


def main():
    rig = bpy.data.objects.get(RIG_NAME)
    if rig is None:
        raise RuntimeError(f"'{RIG_NAME}' not found. Run the rig script first.")
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    fps = bpy.context.scene.render.fps
    actions = stage_nla(rig)
    if not actions:
        raise RuntimeError("No AK_* actions found. Run the moves script first.")

    d = out_dir()
    objs = [rig]
    for name in (MESH_NAME, HALO_NAME):
        o = bpy.data.objects.get(name)
        if o:
            objs.append(o)
        else:
            print(f"Note: object '{name}' not found; exporting without it.")

    glb_path = os.path.join(d, "angel_knight.glb")
    export_glb(glb_path, objs)

    data = {
        "character": "angel_knight",
        "model": "angel_knight.glb",
        "fps": fps,
        "attach_bones": {"sword": "sword", "halo": "halo", "right_hand": "hand.R",
                         "chest_cross_fx": "spine_03"},
        "spring_chains": spring_chains(rig),
        "moves": [move_entry(a, fps) for a in actions],
    }
    json_path = os.path.join(d, "angel_knight_moves.json")
    with open(json_path, "w") as f:
        json.dump(data, f, indent=2)

    print(f"Exported:\n  {glb_path}\n  {json_path}")
    print(f"{len(actions)} animations, {len(data['spring_chains'])} spring chains.")


main()
