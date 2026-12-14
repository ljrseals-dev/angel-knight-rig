"""
Procedural Angel Knight character mesh for Blender 3.6+ / 4.x.

Run before build_angel_knight_rig.py. Creates a stylized, complete armored
angel-knight mesh named "Knight", in the rig's ~1.8 m A-pose coordinate space.
Facing direction is -Y. The rig builder can then auto-skin this mesh.

This is an original procedural base model, not a scan or a substitute for a
hand-authored production sculpt. All geometry is generated locally in Blender.
"""
import math
import bpy
from mathutils import Vector

PREFIX = "AKM_"
MESH_NAME = "Knight"
PARTS = []

def material(name, color, metallic=0.0, roughness=0.42, emission=None):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    p = mat.node_tree.nodes.get("Principled BSDF")
    if p:
        p.inputs["Base Color"].default_value = (*color, 1.0)
        p.inputs["Metallic"].default_value = metallic
        p.inputs["Roughness"].default_value = roughness
        if emission:
            for key in ("Emission Color", "Emission"):
                if key in p.inputs:
                    p.inputs[key].default_value = (*color, 1.0)
                    break
            if "Emission Strength" in p.inputs:
                p.inputs["Emission Strength"].default_value = emission
    return mat

GOLD = material("AKM_Gold", (0.83, 0.48, 0.12), 0.82, 0.24)
GOLD_LIGHT = material("AKM_Polished_Gold", (1.0, 0.72, 0.28), 0.72, 0.2)
SILVER = material("AKM_Celestial_Steel", (0.55, 0.67, 0.78), 0.88, 0.25)
DARK = material("AKM_Blue_Black", (0.025, 0.045, 0.085), 0.55, 0.32)
CLOTH = material("AKM_Midnight_Cape", (0.035, 0.075, 0.16), 0.12, 0.68)
WHITE = material("AKM_Feather_Ivory", (0.91, 0.88, 0.76), 0.08, 0.5)
SKIN = material("AKM_Visor_Shadow", (0.045, 0.06, 0.085), 0.2, 0.4)
GLOW = material("AKM_Seraphic_Blue", (0.12, 0.58, 1.0), 0.35, 0.22, 2.5)

def register(obj, mat):
    obj.name = PREFIX + obj.name
    if mat:
        obj.data.materials.append(mat)
    PARTS.append(obj)
    return obj

def sphere(name, loc, scale, mat, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons:
        p.use_smooth = True
    return register(o, mat)

def cylinder_between(name, a, b, radius, mat, vertices=16, radius2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius,
        radius2=radius if radius2 is None else radius2, depth=d.length,
        location=(a+b)*0.5)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return register(o, mat)

def cube(name, loc, scale, mat, bevel=0.035):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("Soft armor edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return register(o, mat)

def feather(name, start, end, width, mat):
    a, b = Vector(start), Vector(end)
    d = b-a
    o = sphere(name, (a+b)*0.5, (width, width*0.28, d.length*0.58), mat, 20, 12)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o

def cape_mesh(name, x0, x1, top_z, bottom_z, y, mat, width_cols=7, rows=5):
    verts, faces = [], []
    for j in range(rows):
        t = j/(rows-1)
        for i in range(width_cols):
            u = i/(width_cols-1)
            x = x0 + (x1-x0)*u
            z = top_z + (bottom_z-top_z)*t
            yy = y + 0.08*math.sin(u*math.pi) + 0.045*math.sin(t*math.pi)
            verts.append((x, yy, z))
    for j in range(rows-1):
        for i in range(width_cols-1):
            k = j*width_cols+i
            faces.append((k, k+1, k+1+width_cols, k+width_cols))
    mesh = bpy.data.meshes.new(PREFIX+name+"_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    o = bpy.data.objects.new(PREFIX+name, mesh)
    bpy.context.collection.objects.link(o)
    solid = o.modifiers.new("Cloth thickness", "SOLIDIFY")
    solid.thickness = 0.012
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=solid.name)
    smooth = o.modifiers.new("Cloth smoothing", "SUBSURF")
    smooth.levels = 1
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    PARTS.append(o)
    return o

def build():
    # Remove only objects created by an earlier run of this generator.
    for obj in list(bpy.data.objects):
        if obj.name.startswith(PREFIX) or obj.name == MESH_NAME:
            bpy.data.objects.remove(obj, do_unlink=True)
    PARTS.clear()

    # Core body, pelvis, cuirass and layered abdominal plates.
    sphere("Torso_Core", (0, 0.0, 1.29), (0.205, 0.115, 0.30), DARK)
    sphere("Breastplate", (0, -0.035, 1.34), (0.245, 0.105, 0.205), SILVER)
    sphere("Chest_Crest", (0, -0.132, 1.40), (0.075, 0.018, 0.105), GOLD_LIGHT)
    sphere("Pelvis_Armor", (0, 0.0, 0.98), (0.19, 0.12, 0.13), GOLD)
    for z in (1.18, 1.12, 1.06):
        sphere("Abdominal_Lame", (0, -0.105, z), (0.145, 0.026, 0.035), GOLD)

    # Neck and enclosed celestial helmet.
    cylinder_between("Neck", (0,0,1.48), (0,0,1.60), 0.065, DARK)
    sphere("Helmet", (0, -0.005, 1.67), (0.125, 0.115, 0.16), SILVER)
    sphere("Face_Visor", (0, -0.105, 1.65), (0.083, 0.025, 0.075), SKIN)
    cube("Visor_Slit", (0, -0.13, 1.68), (0.12, 0.012, 0.012), GLOW, 0.004)
    # Crown ridge and swept side fins.
    cylinder_between("Crown_Ridge", (0, -0.01, 1.77), (0, -0.01, 1.88), 0.018, GOLD_LIGHT, 10, 0.002)
    for s in (-1, 1):
        feather("Helmet_Wing", (s*0.09, 0, 1.70), (s*0.20, 0.015, 1.79), 0.035, GOLD)

    # Shoulder pauldrons, articulated upper arms, forearms and gauntlets.
    for s in (-1, 1):
        sphere("Pauldron", (s*0.235, 0, 1.445), (0.145, 0.14, 0.12), GOLD)
        sphere("Pauldron_Inset", (s*0.245, -0.115, 1.45), (0.085, 0.025, 0.07), SILVER)
        cylinder_between("Upper_Arm", (s*0.25,0,1.42), (s*0.43,0,1.25), 0.072, DARK)
        sphere("Elbow", (s*0.43,0,1.25), (0.075,0.075,0.075), GOLD)
        cylinder_between("Forearm", (s*0.43,0,1.25), (s*0.56,-0.015,1.08), 0.062, SILVER, 16, 0.045)
        sphere("Gauntlet", (s*0.57,-0.02,1.045), (0.07,0.065,0.075), GOLD)
        cylinder_between("Wrist_Cuff", (s*0.52,-0.01,1.12), (s*0.57,-0.01,1.07), 0.07, GOLD_LIGHT)
        sphere("Hand", (s*0.59,-0.02,1.00), (0.055,0.045,0.065), DARK)
        for f in range(4):
            x = s*(0.555 + f*0.022)
            cylinder_between("Finger", (x,-0.045,0.99), (x+s*0.004,-0.05,0.945), 0.009, GOLD, 8, 0.007)

    # Legs: armored thighs, knees, greaves, sabatons.
    for s in (-1, 1):
        x = s*0.095
        cylinder_between("Thigh", (x,0,0.96), (x,0,0.55), 0.085, DARK, 20, 0.062)
        sphere("Cuisses", (x,-0.055,0.77), (0.09,0.085,0.19), SILVER)
        sphere("Knee", (x,-0.09,0.53), (0.075,0.07,0.075), GOLD_LIGHT)
        cylinder_between("Greave", (x,0,0.51), (x,0,0.12), 0.07, SILVER, 20, 0.048)
        sphere("Shin_Plate", (x,-0.062,0.33), (0.065,0.025,0.15), GOLD)
        sphere("Boot", (x,-0.055,0.095), (0.075,0.15,0.07), DARK)
        cube("Sabatons", (x,-0.12,0.065), (0.13,0.22,0.055), SILVER, 0.025)

    # Large feathered wings, rooted behind the shoulders and fanned outward.
    for s in (-1, 1):
        root = Vector((s*0.12, 0.105, 1.43))
        elbow = Vector((s*0.52, 0.16, 1.72))
        tip = Vector((s*0.91, 0.19, 1.57))
        cylinder_between("Wing_Bone", root, elbow, 0.055, GOLD)
        cylinder_between("Wing_Bone", elbow, tip, 0.04, GOLD)
        for i in range(9):
            t = i/8
            start = root.lerp(tip, 0.18 + 0.68*t)
            end = Vector((s*(0.48 + 0.62*t), 0.19, 1.22 + 0.55*math.sin(t*math.pi*0.85)))
            feather("Primary_Feather", start, end, 0.045*(1-0.25*t), WHITE)
        for i in range(7):
            t = i/6
            start = root.lerp(elbow, 0.25 + 0.7*t)
            end = start + Vector((s*0.20, 0.025, -0.22))
            feather("Cover_Feather", start, end, 0.055, GOLD if i in (0,6) else WHITE)
        sphere("Wing_Joint", root, (0.10,0.08,0.10), GOLD)

    # Flowing dark cape and split front tabard.
    cape_mesh("Cape", -0.43, 0.43, 1.43, 0.28, 0.13, CLOTH, 9, 7)
    cape_mesh("Tabard_Left", -0.16, -0.015, 1.02, 0.38, -0.13, CLOTH, 4, 6)
    cape_mesh("Tabard_Right", 0.015, 0.16, 1.02, 0.38, -0.13, CLOTH, 4, 6)
    for s in (-1, 1):
        cylinder_between("Tabard_Trim", (s*0.16,-0.15,1.0), (s*0.16,-0.15,0.4), 0.009, GOLD_LIGHT, 8)

    # Sword silhouette: blade, central fuller, crossguard, grip and pommel.
    cylinder_between("Sword_Grip", (-0.59,-0.02,1.01), (-0.59,-0.02,0.80), 0.022, DARK, 12)
    cylinder_between("Sword_Guard", (-0.71,-0.02,0.82), (-0.47,-0.02,0.82), 0.018, GOLD_LIGHT, 12)
    cylinder_between("Sword_Blade", (-0.59,-0.02,0.82), (-0.59,-0.02,0.27), 0.035, SILVER, 8, 0.002)
    cylinder_between("Sword_Fuller", (-0.59,-0.059,0.76), (-0.59,-0.059,0.36), 0.006, GLOW, 8, 0.001)
    sphere("Sword_Pommel", (-0.59,-0.02,1.025), (0.035,0.03,0.035), GOLD_LIGHT)

    # Join all generated mesh islands into one skin target named exactly Knight.
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in PARTS if o and o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    knight = bpy.context.object
    knight.name = MESH_NAME
    knight.data.name = MESH_NAME + "_Mesh"
    # Keep smooth surfaces while retaining crisp armor boundaries.
    for poly in knight.data.polygons:
        poly.use_smooth = True
    knight["generated_by"] = "blender/build_angel_knight_mesh.py"
    knight["character_height_m"] = 1.88
    knight["facing"] = "-Y"
    print("Built procedural Angel Knight mesh:", len(knight.data.vertices), "vertices",
          len(knight.data.polygons), "polygons")
    return knight

build()
