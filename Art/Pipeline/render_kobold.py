"""Render orthographic frames of the kobold rig for the sprite pipeline (run through Blender, never saves the .blend).

Usage (after the "--" in the Blender command line):
    render_kobold.py <out_dir> <action> <size_px> <view> [frames]
      view: side (faces right), front, back, or an angle in degrees (0 = side facing right)
      frames: "all", or a comma list like 1,5,9
"""
import math
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
out_dir, action_name, size, view = args[0], args[1], int(args[2]), args[3]
frames_arg = args[4] if len(args) > 4 else "all"

scene = bpy.context.scene
rig = bpy.data.objects["Player_Rig"]

# Model variant B only, no shield
for name in ("Player_Kobold_01a", "Player_Shield_Ball"):
    if name in bpy.data.objects:
        bpy.data.objects[name].hide_render = True
        bpy.data.objects[name].hide_viewport = True
bpy.data.objects["Player_Kobold_01b"].hide_render = False

# Pick the animation
act = bpy.data.actions[action_name]
if rig.animation_data is None:
    rig.animation_data_create()
rig.animation_data.action = act
if hasattr(rig.animation_data, "action_slot") and getattr(act, "slots", None):
    rig.animation_data.action_slot = act.slots[0]

# World: flat soft light, plus one key light from front-above for readable forms
world = bpy.data.worlds.new("SpriteWorld")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.75, 0.75, 0.8, 1)
bg.inputs[1].default_value = 0.9
scene.world = world
sun_data = bpy.data.lights.new("SpriteKey", "SUN")
sun_data.energy = 2.5
sun = bpy.data.objects.new("SpriteKey", sun_data)
scene.collection.objects.link(sun)

# Camera: orthographic, fixed framing so frames line up
cam_data = bpy.data.cameras.new("SpriteCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 1.9
cam = bpy.data.objects.new("SpriteCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0.0, 0.0, 0.62))
angles = {"side": 0.0, "front": 90.0, "back": -90.0}
ang = math.radians(angles[view] if view in angles else float(view))
dist = 6.0
cam.location = target + Vector((math.cos(ang) * dist, math.sin(ang) * dist, 0.0))  # camera on +X looks toward -X: the character faces screen right
direction = target - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
sun.rotation_euler = (math.radians(50), 0, math.radians(-30)) if view == "side" else (math.radians(50), 0, math.radians(20))

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x = r.resolution_y = size
r.resolution_percentage = 100
r.film_transparent = True
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"

start, end = int(act.frame_range[0]), int(act.frame_range[1])
frames = list(range(start, end + 1)) if frames_arg == "all" else [int(f) for f in frames_arg.split(",")]
for f in frames:
    scene.frame_set(f)
    r.filepath = f"{out_dir}/{action_name}_{view}_{f:03d}.png"
    bpy.ops.render.render(write_still=True)
print("rendered", len(frames), "frames of", action_name)
