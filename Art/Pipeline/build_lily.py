"""Build the chibi Lily model + rig from primitives and save Art/Source/Lily_Chibi.blend.
Run through Blender in background mode:  blender -b --factory-startup --python build_lily.py -- <out.blend>

Design source: the red kobold (bright red scales, cream belly/palms/soles, swept-back red horns, big emerald eyes,
white cheek freckles, dark claws), chibi proportions, scarf + tunic + belt + satchel. Facing: -Y. Her left is +X.
All parts are rigid pieces skinned 100% to one bone each (no weight painting needed).
"""
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index("--") + 1]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"

# ---------------------------------------------------------------- materials
PALETTE = {
    "Red": "d9432e", "RedDark": "a82a22", "Cream": "f3cfb0", "EyeWhite": "fbfbf8", "EyeGreen": "1fae55",
    "Pupil": "1b1215", "Claw": "2a1f22", "Teal": "2c8a8a", "TealDark": "1f5f66", "Mustard": "e0a93b",
    "Leather": "8a5a36", "LeatherDark": "5e3a22", "Gem": "49d6e8", "Patch": "7b2d20",
}


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_material(name, hexcol):
    m = bpy.data.materials.new(f"Lily_{name}_M")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    r, g, b = (srgb_to_linear(int(hexcol[i:i + 2], 16) / 255) for i in (0, 2, 4))
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    if name in ("EyeGreen", "Gem"):
        bsdf.inputs["Emission Color"].default_value = (r, g, b, 1)
        bsdf.inputs["Emission Strength"].default_value = 0.12
    return m


MATS = {k: make_material(k, v) for k, v in PALETTE.items()}

# ---------------------------------------------------------------- rig
rig_data = bpy.data.armatures.new("Lily_Rig")
rig = bpy.data.objects.new("Lily_Rig", rig_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")

BONES = {}  # name -> (head, tail, parent)


def bone(name, head, tail, parent=None):
    BONES[name] = (Vector(head), Vector(tail), parent)
    b = rig_data.edit_bones.new(name)
    b.head, b.tail = head, tail
    if parent:
        b.parent = rig_data.edit_bones[parent]


bone("root", (0, 0, 0), (0, 0, 0.1))
bone("hips", (0, 0, 0.3), (0, 0, 0.36), "root")
bone("torso", (0, 0, 0.36), (0, 0, 0.6), "hips")
bone("head", (0, 0, 0.6), (0, 0, 0.95), "torso")
bone("eye.L", (0.15, -0.25, 0.84), (0.15, -0.3, 0.84), "head")
bone("eye.R", (-0.15, -0.25, 0.84), (-0.15, -0.3, 0.84), "head")
bone("jaw", (0, -0.1, 0.66), (0, -0.3, 0.64), "head")
bone("arm.L", (0.2, 0, 0.54), (0.26, 0, 0.36), "torso")
bone("arm.R", (-0.2, 0, 0.54), (-0.26, 0, 0.36), "torso")
bone("leg.L", (0.1, 0, 0.27), (0.1, 0, 0.04), "hips")
bone("leg.R", (-0.1, 0, 0.27), (-0.1, 0, 0.04), "hips")
tail_pts = [(0, 0.12, 0.3), (0, 0.24, 0.29), (0, 0.36, 0.28), (0, 0.47, 0.29), (0, 0.57, 0.31), (0, 0.66, 0.34)]
for i in range(5):
    bone(f"tail.{i}", tail_pts[i], tail_pts[i + 1], "hips" if i == 0 else f"tail.{i - 1}")
bone("hand.R", (-0.26, 0, 0.36), (-0.26, -0.08, 0.34), "arm.R")  # carries tools (pickaxe) later
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------------------------------------------------------- mesh helpers
PARTS = []


def rot_to(direction):
    return Vector((0, 0, 1)).rotation_difference(Vector(direction).normalized()).to_matrix().to_4x4()


def S(sx, sy, sz):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = sx, sy, sz
    return m


def T(x, y, z):
    return Matrix.Translation((x, y, z))


class Part:
    def __init__(self, name, bone_name, mat):
        self.name, self.bone, self.mat = name, bone_name, mat
        self.bm = bmesh.new()

    def sphere(self, c, radii, r=1.0, seg=16):
        bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r, matrix=T(*c) @ S(*radii))
        return self

    def cone(self, base, direction, length, r1, r2=0.0, seg=10):
        d = Vector(direction).normalized()
        center = Vector(base) + d * (length / 2)
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                              depth=length, matrix=T(*center) @ rot_to(d))
        return self

    def cylinder(self, c, radii, depth, seg=20, r2=None):
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=1.0,
                              radius2=1.0 if r2 is None else r2, depth=depth, matrix=T(*c) @ S(*radii))
        return self

    def cube(self, c, size, rot_z=0.0):
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=T(*c) @ Matrix.Rotation(rot_z, 4, "Z") @ S(*size))
        return self

    def torus(self, c, major, minor, n=28, m=8, squash=(1, 1, 1)):
        verts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring = []
            for j in range(m):
                b = 2 * math.pi * j / m
                x = (major + minor * math.cos(b)) * math.cos(a) * squash[0]
                y = (major + minor * math.cos(b)) * math.sin(a) * squash[1]
                z = minor * math.sin(b) * squash[2]
                ring.append(self.bm.verts.new((c[0] + x, c[1] + y, c[2] + z)))
            verts.append(ring)
        for i in range(n):
            for j in range(m):
                self.bm.faces.new((verts[i][j], verts[(i + 1) % n][j], verts[(i + 1) % n][(j + 1) % m], verts[i][(j + 1) % m]))
        return self

    def finish(self):
        for f in self.bm.faces:
            f.smooth = True
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        obj.data.materials.append(MATS[self.mat])
        vg = obj.vertex_groups.new(name=self.bone)
        vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        obj.parent = rig
        PARTS.append(obj)
        return obj


def part(name, bone_name, mat):
    return Part(name, bone_name, mat)


# ---------------------------------------------------------------- head
HC = Vector((0, 0, 0.8))          # head centre
HR = Vector((0.3, 0.3, 0.27))     # head radii


def on_head(direction, push=1.015):
    d = Vector(direction).normalized()
    return HC + Vector((d.x * HR.x, d.y * HR.y, d.z * HR.z)) * push


part("Lily_Head", "head", "Red").sphere(HC, HR.to_tuple(), 1.0, 24).finish()
part("Lily_Snout", "head", "Red").sphere((0, -0.31, 0.72), (0.15, 0.21, 0.1), 1.0, 16).finish()
part("Lily_Jaw", "jaw", "Cream").sphere((0, -0.29, 0.655), (0.13, 0.2, 0.06), 1.0, 14).finish()
part("Lily_Nostrils", "head", "Claw").sphere((0.045, -0.5, 0.745), (1, 1, 1), 0.018, 8).sphere((-0.045, -0.5, 0.745), (1, 1, 1), 0.018, 8).finish()
part("Lily_Fangs", "jaw", "EyeWhite").cone((0.065, -0.45, 0.69), (0, 0, -1), 0.04, 0.012).cone((-0.065, -0.45, 0.69), (0, 0, -1), 0.04, 0.012).finish()
for side, sx in (("L", 1), ("R", -1)):
    ex = 0.15 * sx
    part(f"Lily_Eye_White.{side}", f"eye.{side}", "EyeWhite").sphere((ex, -0.255, 0.84), (0.8, 0.6, 1.12), 0.098, 18).finish()
    part(f"Lily_Eye_Iris.{side}", f"eye.{side}", "EyeGreen").sphere((ex, -0.295, 0.84), (1, 0.5, 1.12), 0.086, 18).finish()
    part(f"Lily_Eye_Pupil.{side}", f"eye.{side}", "Pupil").sphere((ex, -0.322, 0.84), (1, 0.5, 1.2), 0.042, 12).finish()
    part(f"Lily_Eye_Shine.{side}", f"eye.{side}", "EyeWhite").sphere((ex + 0.03 * sx, -0.335, 0.865), (1, 0.6, 1), 0.016, 8).finish()
    # horn: swept up and back, red, built into the head
    d = (0.34 * sx, 0.95, 0.6)
    part(f"Lily_Horn.{side}", "head", "RedDark").cone((0.12 * sx, 0.06, 0.97), d, 0.38, 0.085, 0.0, 12).finish()
    # ear frill: small red fin pointing out and back
    part(f"Lily_Frill.{side}", "head", "Red").cone((0.26 * sx, 0.02, 0.8), (1.0 * sx, 0.35, 0.15), 0.2, 0.055, 0.0, 8).finish()
    # freckles
    fr = part(f"Lily_Freckles.{side}", "head", "EyeWhite")
    for dvec in ((0.8 * sx, -0.62, -0.1), (0.62 * sx, -0.78, -0.1), (0.95 * sx, -0.38, -0.08)):
        fr.sphere(on_head(dvec), (1, 1, 1), 0.016, 6)
    fr.finish()

# ---------------------------------------------------------------- torso, clothes
part("Lily_Torso", "torso", "Red").sphere((0, 0, 0.45), (0.19, 0.16, 0.17), 1.0, 16).finish()
part("Lily_Tunic", "torso", "Teal").sphere((0, 0, 0.455), (0.215, 0.18, 0.19), 1.0, 20).finish()
hem = part("Lily_Tunic_Hem", "hips", "Teal")
bmesh.ops.create_cone(hem.bm, cap_ends=True, cap_tris=False, segments=24, radius1=1.0, radius2=0.8, depth=0.11,
                      matrix=T(0, 0, 0.345) @ S(0.255, 0.215, 1))  # radius1 = bottom: flares outward downward
hem.finish()
part("Lily_Tunic_Trim", "hips", "TealDark").torus((0, 0, 0.292), 0.248, 0.012, 28, 6, squash=(1, 0.84, 1)).finish()
part("Lily_Belt", "hips", "LeatherDark").torus((0, 0, 0.385), 0.205, 0.02, 28, 6, squash=(1, 0.85, 1)).finish()
part("Lily_Belt_Buckle", "hips", "Mustard").cube((0, -0.178, 0.385), (0.05, 0.015, 0.045)).finish()
part("Lily_Scarf", "torso", "Mustard").torus((0, 0, 0.6), 0.17, 0.05, 26, 8, squash=(1, 0.95, 1)).finish()
part("Lily_Scarf_Tail", "torso", "Mustard").cube((0.1, 0.17, 0.52), (0.08, 0.025, 0.2), 0.0).finish()
part("Lily_Scarf_Charm", "torso", "Gem").cone((0, -0.19, 0.57), (0, -0.4, -0.9), 0.07, 0.03, 0.0, 6).finish()

# satchel on her right hip (-X), strap across the chest
sat = part("Lily_Satchel", "hips", "Leather")
sat.cube((-0.255, 0.02, 0.27), (0.07, 0.16, 0.15))
sat.finish()
part("Lily_Satchel_Flap", "hips", "LeatherDark").cube((-0.262, 0.02, 0.325), (0.075, 0.17, 0.05)).finish()
part("Lily_Satchel_Gem", "hips", "Gem").sphere((-0.26, 0.02, 0.36), (1, 1, 1), 0.035, 6).finish()
strap = part("Lily_Satchel_Strap", "torso", "LeatherDark")
for ys in (-0.19, 0.19):  # front and back panels of the diagonal strap, right hip up to left shoulder
    bmesh.ops.create_cube(strap.bm, size=1.0, matrix=T(0.0, ys, 0.45) @ Matrix.Rotation(math.radians(-32), 4, "Y") @ S(0.045, 0.03, 0.5))
strap.finish()

# ---------------------------------------------------------------- limbs
for side, sx in (("L", 1), ("R", -1)):
    a = part(f"Lily_Arm.{side}", f"arm.{side}", "Red")
    a.sphere((0.23 * sx, 0, 0.45), (0.065, 0.065, 0.12), 1.0, 12)
    a.finish()
    part(f"Lily_Sleeve.{side}", f"arm.{side}", "Teal").sphere((0.215 * sx, 0, 0.52), (0.08, 0.08, 0.075), 1.0, 12).finish()
    h = part(f"Lily_Hand.{side}", f"arm.{side}", "Red")
    h.sphere((0.26 * sx, 0, 0.36), (1, 1, 1), 0.065, 12)
    h.finish()
    cl = part(f"Lily_Hand_Claws.{side}", f"arm.{side}", "Claw")
    for dy in (-0.035, 0.0, 0.035):
        cl.cone((0.265 * sx, -0.04 + dy * 0.2, 0.33), (0.1 * sx, -0.25, -1), 0.04, 0.014, 0.0, 6)
    cl.finish()
    part(f"Lily_Palm.{side}", f"arm.{side}", "Cream").sphere((0.26 * sx, -0.045, 0.36), (1, 0.4, 1), 0.04, 8).finish()
    # leg + foot
    part(f"Lily_Leg.{side}", f"leg.{side}", "Red").sphere((0.1 * sx, 0, 0.17), (0.085, 0.085, 0.135), 1.0, 12).finish()
    part(f"Lily_Foot.{side}", f"leg.{side}", "Red").sphere((0.1 * sx, -0.045, 0.045), (0.095, 0.15, 0.055), 1.0, 12).finish()
    part(f"Lily_Foot_Sole.{side}", f"leg.{side}", "Cream").sphere((0.1 * sx, -0.045, 0.012), (0.085, 0.13, 0.02), 1.0, 10).finish()
    tc = part(f"Lily_Foot_Claws.{side}", f"leg.{side}", "Claw")
    for dx in (-0.04, 0.0, 0.04):
        tc.cone((0.1 * sx + dx, -0.17, 0.04), (0, -1, -0.3), 0.04, 0.014, 0.0, 6)
    tc.finish()

# ---------------------------------------------------------------- tail
radii = [0.105, 0.088, 0.072, 0.056, 0.04]
for i in range(5):
    p = (Vector(tail_pts[i]) + Vector(tail_pts[i + 1])) / 2
    part(f"Lily_Tail.{i}", f"tail.{i}", "Red").sphere(p, (0.9, 1.25, 0.9), radii[i], 14).finish()
part("Lily_Tail_Tip", "tail.4", "Cream").sphere(Vector(tail_pts[5]), (0.8, 1.2, 0.8), 0.028, 8).finish()
# underside stripe along the tail
ul = part("Lily_Tail_Underside", "tail.0", "Cream")
ul.sphere((0, 0.17, 0.262), (0.5, 1.6, 0.35), 0.06, 10)
ul.finish()

# dark scale patches (shoulder and thigh), like the reference
for side, sx in (("L", 1), ("R", -1)):
    pt = part(f"Lily_Patch_Thigh.{side}", f"leg.{side}", "Patch")
    pt.sphere((0.17 * sx, -0.01, 0.2), (0.3, 1, 1.3), 0.03, 6)
    pt.finish()

# ---------------------------------------------------------------- animations (procedural keyframes)
for pb in rig.pose.bones:
    pb.rotation_mode = "XYZ"
rig.animation_data_create()


def new_action(name, frames):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    for pb in rig.pose.bones:  # start every action from the rest pose
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    return act


def key(frame, name, rot=None, loc=None, scale=None):
    pb = rig.pose.bones[name]
    if rot is not None:
        pb.rotation_euler = rot
        pb.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=frame)
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert("scale", frame=frame)


def tail_wave(frame, p, amp, curl=0.12):
    for i in range(5):
        key(frame, f"tail.{i}", rot=(curl + 0.04 * i, 0, amp * math.sin(p - 0.55 * i)))


# Idle: 12 frames, breathing, tail sway, one blink
new_action("Lily_Idle", 12)
for f in range(1, 13):
    p = 2 * math.pi * (f - 1) / 12
    key(f, "hips", loc=(0, 0, 0.006 * math.sin(p)))
    key(f, "torso", scale=(1, 1, 1 + 0.025 * math.sin(p)))
    key(f, "head", rot=(0.03 * math.sin(p + 1.0), 0, 0.04 * math.sin(p)))
    key(f, "arm.L", rot=(0, 0.05 * math.sin(p), 0))
    key(f, "arm.R", rot=(0, -0.05 * math.sin(p), 0))
    tail_wave(f, p, 0.28)
    blink = 0.1 if f == 8 else 1.0
    key(f, "eye.L", scale=(1, 1, blink))
    key(f, "eye.R", scale=(1, 1, blink))

# Walk: 8 frames looping, forward = -Y
new_action("Lily_Walk", 8)
for f in range(1, 9):
    p = 2 * math.pi * (f - 1) / 8
    s = math.sin(p)
    key(f, "root", loc=(0, 0, 0))
    key(f, "hips", loc=(0, 0, 0.03 * abs(math.cos(p))), rot=(0, 0, 0.06 * s))
    key(f, "torso", rot=(-0.06, 0, -0.1 * s))
    key(f, "head", rot=(0.05, 0, 0.06 * s))
    key(f, "leg.L", rot=(-0.75 * s, 0, 0))
    key(f, "leg.R", rot=(0.75 * s, 0, 0))
    key(f, "arm.L", rot=(0.7 * s, 0, 0.1))
    key(f, "arm.R", rot=(-0.7 * s, 0, -0.1))
    tail_wave(f, p, 0.3, curl=0.18)

# Fall: 4 frames, arms flung up, legs kicking, tail fluttering up, eyes wide
new_action("Lily_Fall", 4)
for f in range(1, 5):
    p = 2 * math.pi * (f - 1) / 4
    s = math.sin(p)
    key(f, "hips", loc=(0, 0, 0.0))
    key(f, "torso", rot=(0.05 * s, 0, 0))
    key(f, "head", rot=(-0.1, 0, 0.05 * s))
    key(f, "arm.L", rot=(0.2 * s, -2.3 + 0.2 * s, 0))
    key(f, "arm.R", rot=(-0.2 * s, 2.3 - 0.2 * s, 0))
    key(f, "leg.L", rot=(-0.35 + 0.3 * s, 0, 0))
    key(f, "leg.R", rot=(0.35 - 0.3 * s, 0, 0))
    for i in range(5):
        key(f, f"tail.{i}", rot=(0.5 + 0.05 * i, 0, 0.2 * math.sin(p - 0.6 * i)))
    key(f, "eye.L", scale=(1.15, 1, 1.15))
    key(f, "eye.R", scale=(1.15, 1, 1.15))

# Carried: 6 frames, picked up by the scruff: legs and tail dangle and swing, arms out
new_action("Lily_Carried", 6)
for f in range(1, 7):
    p = 2 * math.pi * (f - 1) / 6
    s = math.sin(p)
    key(f, "hips", rot=(0.12 * s, 0, 0))
    key(f, "torso", rot=(-0.05, 0, 0))
    key(f, "head", rot=(0.1, 0, 0.05 * s))
    key(f, "arm.L", rot=(0, -0.9 + 0.1 * s, 0))
    key(f, "arm.R", rot=(0, 0.9 - 0.1 * s, 0))
    key(f, "leg.L", rot=(0.2 * s, 0, 0))
    key(f, "leg.R", rot=(-0.2 * s, 0, 0))
    for i in range(5):
        key(f, f"tail.{i}", rot=(-0.35, 0, 0.25 * math.sin(p - 0.7 * i)))
    key(f, "eye.L", scale=(1, 1, 0.55))
    key(f, "eye.R", scale=(1, 1, 0.55))

rig.animation_data.action = bpy.data.actions["Lily_Idle"]
rig.show_in_front = False
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("saved", OUT, "parts:", len(PARTS))
