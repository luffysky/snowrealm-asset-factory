"""Execute in the separately installed official TRELLIS environment."""
import os,sys
from pathlib import Path
mode,src,dst,poly=sys.argv[1:]
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF","expandable_segments:True")
from PIL import Image
image=Image.open(src).convert("RGBA")
if mode=="trellis2":
    from trellis2.pipelines import Trellis2ImageTo3DPipeline
    import o_voxel
    pipeline=Trellis2ImageTo3DPipeline.from_pretrained("microsoft/TRELLIS.2-4B")
    pipeline.cuda()
    mesh=pipeline.run(image)[0]
    mesh.simplify(16777216)
    model=o_voxel.postprocess.to_glb(vertices=mesh.vertices,faces=mesh.faces,
        attr_volume=mesh.attrs,coords=mesh.coords,attr_layout=mesh.layout,
        voxel_size=mesh.voxel_size,aabb=[[-.5,-.5,-.5],[.5,.5,.5]],
        decimation_target=int(poly),texture_size=1024,remesh=True,remesh_band=1,
        remesh_project=0,verbose=True)
    model.export(dst)
else:
    os.environ.setdefault("SPCONV_ALGO","native")
    from trellis.pipelines import TrellisImageTo3DPipeline
    from trellis.utils import postprocessing_utils
    pipeline=TrellisImageTo3DPipeline.from_pretrained("microsoft/TRELLIS-image-large")
    pipeline.cuda()
    outputs=pipeline.run(image,seed=1)
    mesh=outputs["mesh"][0]
    ratio=max(0.0,min(.99,1-int(poly)/max(1,len(mesh.faces))))
    model=postprocessing_utils.to_glb(outputs["gaussian"][0],mesh,simplify=ratio,texture_size=1024)
    model.export(dst)
if not Path(dst).is_file(): raise RuntimeError("No model output")
