"""Provider calls. Never use ambient credentials for public HF, no automatic POST retries."""
import json, re, secrets, time, shutil, struct
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlparse, quote
from urllib.error import HTTPError

MAX=100*1024*1024
HF="https://trellis-community-trellis.hf.space"
TRIPO="https://openapi.tripo3d.ai/v3"
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): return None
OPENER=build_opener(NoRedirect())
class BeforeSubmit(Exception): pass
class Uncertain(Exception): pass
class TerminalFailure(Exception): pass

def read_json(url, method="GET", payload=None, headers=None, timeout=60):
    h={"Accept":"application/json",**(headers or {})}
    body=None
    if payload is not None:
        h["Content-Type"]="application/json";body=json.dumps(payload).encode()
    with OPENER.open(Request(url,data=body,headers=h,method=method),timeout=timeout) as r:
        raw=r.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError("JSON too large")
    return json.loads(raw)

def upload(url,path,headers=None):
    boundary="SnowRealm"+secrets.token_hex(16)
    field="files" if url.startswith(HF+"/") else "file"
    mime={".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp"}[path.suffix]
    data=("--"+boundary+"\r\nContent-Disposition: form-data; name=\""+field+"\"; filename=\"input"+path.suffix+"\"\r\nContent-Type: "+mime+"\r\n\r\n").encode()+path.read_bytes()+("\r\n--"+boundary+"--\r\n").encode()
    with OPENER.open(Request(url,data=data,headers={"Content-Type":"multipart/form-data; boundary="+boundary,**(headers or {})},method="POST"),timeout=90) as r:
        raw=r.read(1024*1024+1)
    if len(raw)>1024*1024:raise ValueError("Upload response too large")
    return json.loads(raw)

def glb_check(path):
    n=path.stat().st_size
    if n<20 or n>MAX:raise ValueError("GLB size invalid")
    with path.open("rb") as f:
        magic,version,total=struct.unpack("<4sII",f.read(12))
        if magic!=b"glTF" or version!=2 or total!=n:raise ValueError("Invalid GLB")
        size,kind=struct.unpack("<II",f.read(8))
        if kind!=0x4e4f534a or size%4 or size>min(n-20,16*1024*1024):raise ValueError("Invalid GLB JSON")
        g=json.loads(f.read(size))
    if g.get("asset",{}).get("version")!="2.0" or not g.get("meshes"):raise ValueError("No GLB mesh")
    for item in g.get("buffers",[])+g.get("images",[]):
        if item.get("uri") and not item["uri"].startswith("data:"):raise ValueError("External GLB resource")

def download_glb(url,target,allowed_hosts):
    u=urlparse(url)
    if u.scheme!="https" or u.hostname not in allowed_hosts or u.username or u.password or u.port not in (None,443):raise ValueError("Untrusted download host")
    tmp=target.with_suffix(".part")
    try:
        with OPENER.open(Request(url),timeout=120) as r,tmp.open("wb") as f:
            n=0
            while True:
                chunk=r.read(65536)
                if not chunk:break
                n+=len(chunk)
                if n>MAX:raise ValueError("Output too large")
                f.write(chunk)
        glb_check(tmp);tmp.replace(target)
    finally:tmp.unlink(missing_ok=True)

def hf_glb(value):
    if isinstance(value,dict):
        url=value.get("url")
        if isinstance(url,str) and urlparse(url).path.lower().endswith(".glb"):return url
        for v in value.values():
            result=hf_glb(v)
            if result:return result
    if isinstance(value,list):
        for v in value:
            result=hf_glb(v)
            if result:return result
    if isinstance(value,str) and value.startswith(HF+"/") and urlparse(value).path.lower().endswith(".glb"):return value
    return None

def hf_generate(path,out,update):
    # Public API only. No Authorization, no HF_TOKEN, no paid account quota.
    if path.suffix not in (".png",".jpg",".jpeg",".webp"):raise BeforeSubmit("Unsupported image")
    api=HF+"/gradio_api"
    try:
        info=read_json(api+"/info")
        endpoints=info.get("named_endpoints",{})
        params=endpoints.get("/generate_and_extract_glb",{}).get("parameters",[])
        names=[p.get("parameter_name") for p in params]
        expected=["image","multiimages","seed","ss_guidance_strength","ss_sampling_steps","slat_guidance_strength","slat_sampling_steps","multiimage_algo","mesh_simplify","texture_size"]
        if names!=expected:raise BeforeSubmit("Space API schema differs; no generation submitted")
        uploaded=upload(api+"/upload",path)
        if not isinstance(uploaded,list) or len(uploaded)!=1 or not isinstance(uploaded[0],str):raise BeforeSubmit("Upload schema changed")
    except Exception as e:raise BeforeSubmit("HF preflight unavailable") from e
    file={"path":uploaded[0],"meta":{"_type":"gradio.FileData"}}
    data=[file,[],0,7.5,12,3.0,12,"stochastic",.95,1024]
    update(stage="submitting",progress=None)
    try:
        task=read_json(api+"/call/generate_and_extract_glb","POST",{"data":data})
        event=task["event_id"]
        if not isinstance(event,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",event):raise ValueError("Bad event ID")
    except Exception as e:raise Uncertain("Submission state unknown; no retry") from e
    update(providerTaskId=event,stage="remote-queue",progress=None)
    try:
        deadline=time.monotonic()+900
        with OPENER.open(Request(api+"/call/generate_and_extract_glb/"+quote(event,safe="")),timeout=120) as response:
            event_type=""
            while time.monotonic()<deadline:
                line=response.readline(2*1024*1024+1)
                if not line:break
                if len(line)>2*1024*1024:raise ValueError("SSE too large")
                line=line.decode("utf-8").strip()
                if line.startswith("event:"):event_type=line[6:].strip()
                if not line.startswith("data:"):continue
                if event_type=="error":raise TerminalFailure("Provider reported terminal error")
                if event_type=="complete":
                    url=hf_glb(json.loads(line[5:].strip()))
                    if not url:raise Uncertain("Completed but GLB reference missing")
                    update(stage="downloading",progress=95)
                    download_glb(url,out,{"trellis-community-trellis.hf.space"})
                    return
                update(stage="remote-running",progress=None)
    except TerminalFailure:raise
    except Exception as e:raise Uncertain("Remote result unknown; reconcile before retry") from e
    raise Uncertain("Remote event ended without completion")

def tripo_generate(path,out,update,key,allowed_hosts):
    # Called only after the existing two-level paid consent gate.
    if path.suffix not in (".png",".jpg",".jpeg"):raise BeforeSubmit("Tripo accepts PNG/JPEG")
    h={"Authorization":"Bearer "+key}
    def unwrap(x):
        if x.get("code")!=0:raise ValueError("Tripo API rejected request")
        return x["data"]
    try:
        balance=unwrap(read_json(TRIPO+"/account/balance",headers=h))
        if float(balance.get("balance",0))<=0:raise BeforeSubmit("No balance")
        token=unwrap(upload(TRIPO+"/files",path,h))["file_token"]
    except Exception as e:raise BeforeSubmit("Tripo preflight failed") from e
    update(stage="submitting",progress=None)
    try:
        task=unwrap(read_json(TRIPO+"/generation/image-to-model","POST",{"input":token,"model":"v3.1-20260211"},h))["task_id"]
    except Exception as e:raise Uncertain("Tripo submission unknown") from e
    update(providerTaskId=task,stage="remote-queue",progress=None)
    for _ in range(180):
        try:
            r=unwrap(read_json(TRIPO+"/tasks/"+quote(str(task),safe=""),headers=h))
            status=r.get("status")
            if status=="success":
                update(stage="downloading",progress=95)
                download_glb(r["output"]["model_url"],out,set(allowed_hosts))
                return
            if status in ("failed","canceled","cancelled","expired"):raise TerminalFailure("Tripo terminal status")
            progress=r.get("progress")
            update(stage="remote-running",progress=max(0,min(94,progress)) if type(progress) in (int,float) else None)
        except TerminalFailure:raise
        except Exception as e:raise Uncertain("Tripo result unknown") from e
        time.sleep(5)
    raise Uncertain("Tripo timeout; reconcile task ID")
