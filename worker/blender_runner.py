"""Run with Blender >= 4, background mode. Do not execute untrusted .blend scripts."""
import bpy,sys
from pathlib import Path
src,dst,poly=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
suffix=Path(src).suffix.lower()
if suffix==".glb": bpy.ops.import_scene.gltf(filepath=src)
elif suffix==".fbx": bpy.ops.import_scene.fbx(filepath=src)
elif suffix==".obj": bpy.ops.wm.obj_import(filepath=src)
else: raise ValueError("Only GLB/FBX/OBJ; open .blend manually after review")
meshes=[x for x in bpy.context.scene.objects if x.type=="MESH"]
if not meshes: raise ValueError("No mesh")
for o in meshes: o.data.calc_loop_triangles()
count=sum(len(o.data.loop_triangles) for o in meshes)
rigged=any(x.type=="ARMATURE" for x in bpy.context.scene.objects) or any(o.data.shape_keys for o in meshes)
if count>int(poly):
    if rigged: print("Preserving rig and shapes; no automatic decimation")
    else:
        for o in meshes:
            bpy.context.view_layer.objects.active=o
            mod=o.modifiers.new("SnowRealm static LOD","DECIMATE")
            mod.ratio=max(.01,min(1,int(poly)/count))
            bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.export_scene.gltf(filepath=dst,export_format="GLB",export_animations=True)
