"""
Angel Knight rig builder for Blender 3.6+ / 4.x

Run: Blender > Scripting tab > Open this file > Run Script.

Creates:
  - Armature "AngelKnight_Rig" (~115 bones, A-pose, ~1.8 m tall, facing -Y)
  - Body: spine, neck, head, arms, 5-finger hands, legs
  - Wings: 4-bone arm per side + 8 primary feather chains per side
  - Cape (5 columns x 3 bones) and tabard (3 columns x 2 bones) cloth chains
  - Sword socket bone on the right hand
  - Halo bone + torus parented to the head bone (separate object)

Chains meant for spring/cloth physics get a custom property "spring" = 1.
Select them in Pose Mode and drive them with a spring-bone addon,
or bake with cloth/rigid body.

If a mesh named "Knight" exists, it is skinned with automatic weights.
Scale the rig to fit your Tripo mesh before skinning.
"""
import math
import bpy
from mathutils import Vector

RIG_NAME = "AngelKnight_Rig"
MESH_NAME = "Knight"  # your decimated Tripo mesh, if present

SPRING_BONES = []


def V(x, y, z):
    return Vector((x, y, z))


class Builder:
    def __init__(self, arm_data):
        self.eb = arm_data.edit_bones

    def bone(self, name, head, tail, parent=None, connect=False, spring=False):
        b = self.eb.new(name)
        b.head = head
        b.tail = tail
        if parent:
            b.parent = self.eb[parent]
            b.use_connect = connect
        if spring:
            SPRING_BONES.append(name)
        return b

    def chain(self, prefix, start, direction, lengths, parent, spring=False):
        """Build a connected chain. Returns list of bone names."""
        names = []
        pos = start.copy()
        d = direction.normalized()
        prev = parent
        for i, ln in enumerate(lengths):
            n = f"{prefix}_{i + 1:02d}"
            tail = pos + d * ln
            self.bone(n, pos, tail, prev, connect=(i > 0), spring=spring)
            names.append(n)
            prev = n
            pos = tail
        return names


def build_body(b):
    b.bone("root", V(0, 0, 0), V(0, 0, 0.1))
    b.bone("pelvis", V(0, 0, 0.95), V(0, 0, 1.05), "root")
    b.chain("spine", V(0, 0, 1.05), V(0, 0, 1), [0.14, 0.14, 0.14], "pelvis")
    b.bone("neck", V(0, 0, 1.47), V(0, 0, 1.58), "spine_03", connect=True)
    b.bone("head", V(0, 0, 1.58), V(0, 0, 1.78), "neck", connect=True)

    for side, s in (("L", 1), ("R", -1)):
        b.bone(f"clavicle.{side}", V(0, 0, 1.44), V(s * 0.18, 0, 1.45), "spine_03")
        d = V(s * 0.82, 0, -0.57).normalized()
        sh = V(s * 0.18, 0, 1.45)
        el = sh + d * 0.30
        wr = el + d * 0.27
        hd = wr + d * 0.10
        b.bone(f"upper_arm.{side}", sh, el, f"clavicle.{side}", connect=True)
        b.bone(f"forearm.{side}", el, wr, f"upper_arm.{side}", connect=True)
        b.bone(f"hand.{side}", wr, hd, f"forearm.{side}", connect=True)

        # Fingers: index..pinky + thumb, 3 segments each
        for fi, name in enumerate(["thumb", "index", "middle", "ring", "pinky"]):
            off = (fi - 2) * 0.018
            start = wr + d * 0.04 + V(0, off, 0)
            if name == "thumb":
                start = wr + V(0, -0.025, 0)
                fd = (d + V(0, -0.8, 0)).normalized()
            else:
                fd = d
            b.chain(f"{name}.{side}", start, fd, [0.035, 0.03, 0.025], f"hand.{side}")

        # Legs
        hip = V(s * 0.09, 0, 0.95)
        kn = V(s * 0.09, 0, 0.52)
        an = V(s * 0.09, 0, 0.09)
        b.bone(f"thigh.{side}", hip, kn, "pelvis")
        b.bone(f"shin.{side}", kn, an, f"thigh.{side}", connect=True)
        b.bone(f"foot.{side}", an, V(s * 0.09, -0.14, 0.04), f"shin.{side}", connect=True)
        b.bone(f"toe.{side}", V(s * 0.09, -0.14, 0.04), V(s * 0.09, -0.22, 0.02), f"foot.{side}", connect=True)


def build_wings(b):
    for side, s in (("L", 1), ("R", -1)):
        root = V(s * 0.08, 0.12, 1.40)
        b.bone(f"wing_root.{side}", root, root + V(s * 0.05, 0.08, 0.1), "spine_03")
        r0 = root + V(s * 0.05, 0.08, 0.1)
        up = V(s * 0.6, 0.3, 0.7).normalized()
        fo = V(s * 0.7, 0.25, 0.3).normalized()
        ha = V(s * 0.8, 0.2, -0.1).normalized()
        e1 = r0 + up * 0.45
        e2 = e1 + fo * 0.50
        e3 = e2 + ha * 0.40
        b.bone(f"wing_upper.{side}", r0, e1, f"wing_root.{side}", connect=True)
        b.bone(f"wing_fore.{side}", e1, e2, f"wing_upper.{side}", connect=True)
        b.bone(f"wing_hand.{side}", e2, e3, f"wing_fore.{side}", connect=True)

        # 8 primary feather chains fanned along the hand/forearm
        for i in range(8):
            t = i / 7.0
            start = e1.lerp(e3, t)
            ang = -0.2 + t * 1.3  # fan downward toward the tip
            fd = V(s * math.cos(ang), 0.15, -math.sin(ang))
            parent = f"wing_fore.{side}" if t < 0.5 else f"wing_hand.{side}"
            b.chain(f"feather{i + 1}.{side}", start, fd, [0.28, 0.22], parent, spring=True)


def build_cloth(b):
    # Cape: 5 columns x 3 bones, hung from the upper back
    for i, x in enumerate([-0.20, -0.10, 0.0, 0.10, 0.20]):
        b.chain(f"cape{i + 1}", V(x, 0.15, 1.42), V(0, 0.05, -1), [0.35, 0.35, 0.3], "spine_03", spring=True)
    # Tabard: 3 columns x 2 bones, hung from the pelvis
    for i, x in enumerate([-0.10, 0.0, 0.10]):
        b.chain(f"tabard{i + 1}", V(x, -0.14, 1.0), V(0, -0.05, -1), [0.30, 0.28], "pelvis", spring=True)


def build_props(b):
    # Sword socket: sword mesh parents to this bone
    hand = b.eb["hand.R"]
    b.bone("sword", hand.head.copy(), hand.head + V(0, 0, -0.9), "hand.R")
    b.bone("halo", V(0, 0, 1.84), V(0, 0, 1.89), "head")


def make_halo(rig):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.17, minor_radius=0.012,
        major_segments=48, minor_segments=12,
        location=(0, 0, 1.89),
    )
    halo = bpy.context.active_object
    halo.name = "Halo"
    halo.parent = rig
    halo.parent_type = "BONE"
    halo.parent_bone = "halo"
    halo.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones["halo"].matrix).inverted()
    # Emissive gold material
    mat = bpy.data.materials.new("Halo_Gold")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (1.0, 0.75, 0.2, 1)
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (1.0, 0.7, 0.15, 1)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 4.0
    halo.data.materials.append(mat)
    return halo


def main():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    arm_data = bpy.data.armatures.new(RIG_NAME)
    rig = bpy.data.objects.new(RIG_NAME, arm_data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)

    bpy.ops.object.mode_set(mode="EDIT")
    b = Builder(arm_data)
    build_body(b)
    build_wings(b)
    build_cloth(b)
    build_props(b)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Tag physics chains
    for name in SPRING_BONES:
        rig.pose.bones[name]["spring"] = 1

    arm_data.display_type = "OCTAHEDRAL"
    rig.show_in_front = True

    make_halo(rig)

    # Optional auto-skin
    mesh = bpy.data.objects.get(MESH_NAME)
    if mesh and mesh.type == "MESH":
        bpy.ops.object.select_all(action="DESELECT")
        mesh.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        print(f"Skinned '{MESH_NAME}' with automatic weights.")
    else:
        print(f"No mesh named '{MESH_NAME}' found; rig only. Rename your mesh and re-run to skin.")

    print(f"Built {RIG_NAME}: {len(arm_data.bones)} bones, {len(SPRING_BONES)} spring bones.")


main()
