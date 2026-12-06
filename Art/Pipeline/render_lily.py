"""Render Lily (Art/Source/Lily_Chibi.blend) through an orthographic camera. Never saves the .blend.
Args after "--": <out_dir> <action|rest> <size_px> <view> [frames]
  view: side (she faces screen right), front, back, left, or an angle in degrees
  frames: "all" or a comma list
"""
import math
import sys

import bpy
from mathutils import Vector

out_dir, action_name, size, view = sys.argv[sys.argv.index("--") + 1:][:4]
size = int(size)
frames_arg = (sys.argv[sys.argv.index("--") + 1:] + ["all"])[4]

scene = bpy.context.scene
rig = bpy.data.objects["Lily_Rig"]
if rig.animation_data is None:
    rig.animation_data_create()
if action_name != "rest":
    act = bpy.data.actions[action_name]
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and getattr(act, "slots", None):
        rig.animation_data.action_slot = act.slots[0]
    start, end = int(act.frame_range[0]), int(act.frame_range[1])
else:
    start = end = 1

world = bpy.data.worlds.new("SpriteWorld")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.85, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.85
scene.world = world

sun_data = bpy.data.lights.new("SpriteKey", "SUN")
sun_data.energy = 2.6
sun = bpy.data.objects.new("SpriteKey", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(55), 0, math.radians(35))

cam_data = bpy.data.cameras.new("SpriteCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 1.7
cam = bpy.data.objects.new("SpriteCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0.0, 0.1, 0.6))
# she faces -Y: a camera on -X sees her facing screen right. 0 = side, 90 = front (camera on -Y), -90 = back
named = {"side": 0.0, "front": 90.0, "back": -90.0, "left": 180.0}
a = math.radians(named[view] if view in named else float(view))
dist = 6.0
cam.location = target + Vector((-math.cos(a) * dist, -math.sin(a) * dist, 0.0))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x = r.resolution_y = size
r.film_transparent = True
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"

frames = list(range(start, end + 1)) if frames_arg == "all" else [int(f) for f in frames_arg.split(",")]
for f in frames:
    scene.frame_set(f)
    r.filepath = f"{out_dir}/{action_name}_{view}_{f:03d}.png"
    bpy.ops.render.render(write_still=True)
print("rendered", len(frames), "frame(s)")
