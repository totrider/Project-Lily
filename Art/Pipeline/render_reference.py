"""Orthographic reference renders of assets/reference/player model reference.blend (static model, no rig). Never saves.
Args after "--": <out_dir> <size_px>   Writes ref_{head,body}_{front,q34,side,back}.png
"""
import math
import sys

import bpy
from mathutils import Vector

out_dir, size = sys.argv[sys.argv.index("--") + 1:][:2]
size = int(size)
scene = bpy.context.scene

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
cam = bpy.data.objects.new("C", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x = r.resolution_y = size
r.film_transparent = True

views = {  # the model faces +Y
    "front": Vector((0, 1, 0)),
    "q34": Vector((0.7, 0.7, 0.1)),
    "side": Vector((1, 0, 0)),
    "back": Vector((0, -1, 0)),
}
shots = {"head": (Vector((0, 0.04, 1.2)), 0.55), "body": (Vector((0, 0, 0.67)), 1.5), "feet": (Vector((0, 0.02, 0.27)), 0.62), "hand": (Vector((0.34, 0.0, 0.52)), 0.36)}
for shot, (target, scale) in shots.items():
    cam_d.ortho_scale = scale
    for name, d in views.items():
        cam.location = target + d.normalized() * 6
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        r.filepath = f"{out_dir}/ref_{shot}_{name}.png"
        bpy.ops.render.render(write_still=True)
print("done")
