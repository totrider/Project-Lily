"""Reference renders of the Kobold Game player head (model B), orthographic close-ups. Never saves the .blend.
Args after "--": <out_dir> <size_px>   Writes head_front/q34/side/back34.png
"""
import math
import sys

import bpy
from mathutils import Vector

out_dir, size = sys.argv[sys.argv.index("--") + 1:][:2]
size = int(size)
scene = bpy.context.scene
rig = bpy.data.objects["Player_Rig"]

for name in ("Player_Kobold_01a", "Player_Shield_Ball"):
    if name in bpy.data.objects:
        bpy.data.objects[name].hide_render = True
        bpy.data.objects[name].hide_viewport = True

act = bpy.data.actions["Idle"]
rig.animation_data_create()
rig.animation_data.action = act
if hasattr(rig.animation_data, "action_slot") and getattr(act, "slots", None):
    rig.animation_data.action_slot = act.slots[0]
scene.frame_set(1)
bpy.context.view_layer.update()

pb = rig.pose.bones["head"]
head_pos = rig.matrix_world @ ((pb.head + pb.tail) / 2)
target = head_pos + Vector((0, 0, 0.06))
print("head target", tuple(round(c, 3) for c in target))

world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.85, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
scene.world = world
sun_d = bpy.data.lights.new("K", "SUN")
sun_d.energy = 2.5
sun = bpy.data.objects.new("K", sun_d)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(55), 0, math.radians(35))

cam_d = bpy.data.cameras.new("C")
cam_d.type = "ORTHO"
cam_d.ortho_scale = 0.62
cam = bpy.data.objects.new("C", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x = r.resolution_y = size
r.film_transparent = True

# the model faces +Y
views = {
    "front": Vector((0, 1, 0)),
    "q34": Vector((0.7, 0.7, 0.1)),
    "side": Vector((1, 0, 0)),
    "back34": Vector((0.7, -0.7, 0.1)),
}
for name, d in views.items():
    cam.location = target + d.normalized() * 5
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    r.filepath = f"{out_dir}/head_{name}.png"
    bpy.ops.render.render(write_still=True)
print("done")
