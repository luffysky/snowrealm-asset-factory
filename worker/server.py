"""Local-only Asset Factory Worker. No public binding, no browser-exposed secrets."""
import base64, hashlib, hmac, json, mimetypes, os, queue, re, secrets, shutil, subprocess, sys, threading, time, uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.parse import urlparse, unquote, quote
from free_gateway import Gateway, PROVIDERS
from online_providers import hf_generate, tripo_generate, glb_check, BeforeSubmit, TerminalFailure, Uncertain
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/".factory-data"; DATA.mkdir(exist_ok=True)
CONFIG=ROOT/"worker"/"config.local.json"
CFG=json.loads(CONFIG.read_text("utf-8")) if CONFIG.exists() else {}
TOKEN=os.environ.get("FACTORY_TOKEN") or secrets.token_urlsafe(32)
PORT=int(os.environ.get("FACTORY_PORT","8765"))
ORIGINS={"http://127.0.0.1:"+str(PORT),"http://localhost:"+str(PORT),"https://snowrealm-asset-factory.vercel.app"}
ORIGINS.update(x.strip() for x in os.environ.get("FACTORY_WEB_ORIGINS","").split(",") if x.strip())
MAX_BODY=115*1024*1024; MAX_FILE=100*1024*1024
IMAGES={".jpg",".jpeg",".png",".webp"}; MODELS={".glb",".fbx",".obj"}
ENGINES={"free-auto","hf-trellis","tripo","trellis2","trellis1","triposr","blender","comfyui","hunyuan","fal","meshy","meshy-rig"}
PAID={"fal","meshy","meshy-rig","tripo"}
GATE=Gateway(DATA/"free-quota.json",CFG.get("freeGateway",{}))
JOBS={}; LOCK=threading.RLock(); Q=queue.Queue()
def save(job):
    p=DATA/job["id"]/"status.json"; tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(job,ensure_ascii=False,indent=2),"utf-8"); tmp.replace(p)
def update(job,**kv):
    with LOCK: job.update(kv);save(job)
for path in DATA.glob("*/status.json"):
    try:
        j=json.loads(path.read_text("utf-8"))
        if j["status"] in ("queued","running"): j["status"]="interrupted";j["message"]="Worker restarted; reconcile provider task ID before manual retry";save(j)
        JOBS[j["id"]]=j
    except Exception: pass
def executable(s): return bool(s and (Path(s).is_file() or shutil.which(s)))
def configured(engine):
    c=CFG.get(engine,{})
    if engine=="free-auto":return any(configured(n) for n in GATE.candidates())
    if engine=="hf-trellis":return GATE.eligible(engine)
    if engine=="tripo":return bool(CFG.get("cloud",{}).get("allowPaid") is True and os.environ.get("TRIPO_API_KEY") and isinstance(c.get("downloadHosts"),list) and c["downloadHosts"])
    if engine in ("trellis2","trellis1","triposr"): return Path(c.get("root","/nonexistent")).is_dir() and executable(c.get("python"))
    if engine=="blender": return executable(c.get("executable","blender"))
    if engine=="comfyui": return bool(c.get("workflow") and Path(c["workflow"]).is_file() and c.get("url"))
    if engine=="hunyuan": return bool(c.get("territoryApproved") and c.get("runner") and executable(c["runner"][0]))
    if engine in PAID: return bool(CFG.get("cloud",{}).get("allowPaid") is True and os.environ.get("FAL_KEY" if engine=="fal" else "MESHY_API_KEY"))
    return False
def run(cmd,cwd,job):
    # No shell. Commands and interpreters come from trusted local config.
    with (DATA/job["id"]/"worker.log").open("ab") as log:
        subprocess.run([str(x) for x in cmd],cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=3600)
def request(url,method="GET",data=None,headers=None,timeout=60):
    body=json.dumps(data).encode() if data is not None else None
    h={"Content-Type":"application/json"};h.update(headers or {})
    with urlopen(Request(url,data=body,headers=h,method=method),timeout=timeout) as r:
        raw=r.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError("Provider JSON too large")
        return json.loads(raw)
def download(url,target):
    if urlparse(url).scheme!="https": raise ValueError("Provider output requires HTTPS")
    with urlopen(url,timeout=120) as r, target.open("wb") as f:
        n=0
        while True:
            b=r.read(65536)
            if not b:break
            n+=len(b)
            if n>MAX_FILE:raise ValueError("Provider output >100 MB")
            f.write(b)
def data_uri(path):
    return "data:"+("model/gltf-binary" if path.suffix==".glb" else mimetypes.guess_type(path.name)[0] or "application/octet-stream")+";base64,"+base64.b64encode(path.read_bytes()).decode()
def cloud(job,paths,out):
    engine=job["engine"]; opts=job["options"]
    if opts["allowPaid"] is not True or CFG.get("cloud",{}).get("allowPaid") is not True:raise PermissionError("Paid tasks disabled")
    if engine=="tripo":
        tripo_generate(paths[0],out/"model.glb",lambda **kw:update(job,**kw),os.environ["TRIPO_API_KEY"],CFG["tripo"]["downloadHosts"]);return
    if engine=="fal":
        import fal_client
        urls=[fal_client.upload_file(str(p)) for p in paths]
        args={"image_urls":urls,"target_polycount":opts["polycount"],"enable_pbr":True,"should_texture":True,"enable_rigging":opts["rig"],"pose_mode":"a-pose" if opts["rig"] else "","rigging_height_meters":opts["height"]}
        handle=fal_client.submit("meshy/v7.1/multi-image-to-3d",arguments=args)
        update(job,providerTaskId=handle.request_id,message="Submitted to fal; do not resubmit on timeout")
        result=handle.get()
        f=result.get("rigged_character_glb") or result.get("model_glb")
        if not f or not f.get("url"):raise ValueError("No GLB from provider")
        download(f["url"],out/"model.glb")
        return
    key=os.environ["MESHY_API_KEY"]; headers={"Authorization":"Bearer "+key}
    endpoint="https://api.meshy.ai/openapi/v1/"+("rigging" if engine=="meshy-rig" else "multi-image-to-3d")
    payload={"model_url":data_uri(paths[0]),"height_meters":opts["height"]} if engine=="meshy-rig" else {"image_urls":[data_uri(p) for p in paths],"ai_model":"meshy-7.1","should_texture":True,"enable_pbr":True,"target_polycount":opts["polycount"],"target_formats":["glb"]}
    task=request(endpoint,"POST",payload,headers)["result"]
    update(job,providerTaskId=task,message="Submitted to Meshy; do not resubmit on timeout")
    for _ in range(360):
        result=request(endpoint+"/"+quote(str(task),safe=""),headers=headers)
        if result["status"]=="SUCCEEDED":
            if engine=="meshy-rig":
                info=result["result"];download(info["rigged_character_glb_url"],out/"rigged.glb")
                for name in ("walking","running"):
                    u=(info.get("basic_animations") or {}).get(name+"_glb_url")
                    if u:download(u,out/(name+".glb"))
            else: download(result["model_urls"]["glb"],out/"model.glb")
            return
        if result["status"] in ("FAILED","CANCELED","EXPIRED"):raise RuntimeError("Provider task "+result["status"])
        time.sleep(5)
    raise TimeoutError("Provider task may still run; reconcile saved task ID")
def comfy(job,paths,out):
    # The workflow is operator-supplied ComfyUI API JSON, not arbitrary browser code.
    c=CFG["comfyui"];base=c["url"].rstrip("/")
    if urlparse(base).hostname not in ("localhost","127.0.0.1","::1"):raise ValueError("ComfyUI must be local")
    boundary="----SnowRealm"+secrets.token_hex(12);name=job["id"]+paths[0].suffix
    body=("--"+boundary+"\r\nContent-Disposition: form-data; name=\"image\"; filename=\""+name+"\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()+paths[0].read_bytes()+("\r\n--"+boundary+"--\r\n").encode()
    with urlopen(Request(base+"/upload/image",data=body,headers={"Content-Type":"multipart/form-data; boundary="+boundary}),timeout=60) as r: upload=json.load(r)
    workflow=json.loads(Path(c["workflow"]).read_text("utf-8"))
    def subst(v):
        if isinstance(v,str):return upload["name"] if v=="__INPUT_IMAGE__" else v
        if isinstance(v,list):return [subst(x) for x in v]
        if isinstance(v,dict):return {k:subst(x) for k,x in v.items()}
        return v
    pid=request(base+"/prompt","POST",{"prompt":subst(workflow),"client_id":job["id"]})["prompt_id"];update(job,providerTaskId=pid)
    for _ in range(600):
        history=request(base+"/history/"+quote(pid,safe=""))
        if pid in history:
            item=history[pid];i=0
            for node in item.get("outputs",{}).values():
                for img in node.get("images",[]):
                    if Path(img["filename"]).suffix.lower() not in IMAGES:continue
                    from urllib.parse import urlencode
                    q=urlencode({"filename":img["filename"],"subfolder":img.get("subfolder",""),"type":img.get("type","output")})
                    with urlopen(base+"/view?"+q,timeout=90) as response: raw=response.read(MAX_FILE+1)
                    if len(raw)>MAX_FILE:raise ValueError("Image too large")
                    (out/("image-"+str(i)+Path(img["filename"]).suffix.lower())).write_bytes(raw);i+=1
            if not i:raise RuntimeError("Workflow produced no supported images")
            return
        time.sleep(3)
    raise TimeoutError("ComfyUI timeout")
def execute(job):
    engine=job["engine"];root=DATA/job["id"];paths=[root/"input"/x for x in job["inputs"]];out=root/"output";out.mkdir(exist_ok=True);c=CFG.get(engine,{});poly=job["options"]["polycount"]
    if engine in ("free-auto","hf-trellis"):
        candidates=GATE.candidates() if engine=="free-auto" else ["hf-trellis"]
        attempts=[]
        for name in candidates:
            if not configured(name):continue
            try:GATE.reserve(name)
            except PermissionError:continue
            attempts.append({"provider":name,"status":"running"});update(job,attempts=attempts,activeProvider=name,stage="preflight",progress=None)
            try:
                if name=="hf-trellis":hf_generate(paths[0],out/"model.glb",lambda **kw:update(job,**kw))
                elif name=="triposr":
                    cc=CFG[name];run([cc["python"],"run.py",paths[0],"--output-dir",out,"--model-save-format","glb"],cc["root"],job);shutil.copyfile(out/"0"/"mesh.glb",out/"model.glb")
                elif name in ("trellis2","trellis1"):
                    cc=CFG[name];run([cc["python"],ROOT/"worker"/"trellis_runner.py",name,paths[0],out/"model.glb",poly],cc["root"],job)
                else:raise BeforeSubmit("Unsupported free adapter")
                glb_check(out/"model.glb");attempts[-1]["status"]="succeeded";update(job,attempts=attempts,actualProvider=name);break
            except (BeforeSubmit,TerminalFailure) as e:
                attempts[-1]["status"]="rejected" if isinstance(e,BeforeSubmit) else "failed";update(job,attempts=attempts,providerTaskId=None);(out/"model.glb").unlink(missing_ok=True);continue
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired,ValueError,OSError) as e:
                if name=="hf-trellis":raise Uncertain("HF result uncertain") from e
                attempts[-1]["status"]="failed";update(job,attempts=attempts);(out/"model.glb").unlink(missing_ok=True);continue
        else:raise RuntimeError("No eligible free provider succeeded; no paid fallback")
    elif engine in PAID:cloud(job,paths,out)
    elif engine=="triposr":
        # Upstream direct GLB export uses vertex colors; texture baking is separate.
        run([c["python"],"run.py",paths[0],"--output-dir",out,"--model-save-format","glb"],c["root"],job)
        model=out/"0"/"mesh.glb"
        if not model.is_file():raise RuntimeError("TripoSR output missing")
        shutil.copyfile(model,out/"model.glb")
    elif engine in ("trellis2","trellis1"):run([c["python"],ROOT/"worker"/"trellis_runner.py",engine,paths[0],out/"model.glb",poly],c["root"],job)
    elif engine=="blender":run([c.get("executable","blender"),"--background","--factory-startup","--disable-autoexec","--python",ROOT/"worker"/"blender_runner.py","--",paths[0],out/"model.glb",poly],ROOT,job)
    elif engine=="hunyuan":
        if not c.get("territoryApproved") or not job["options"]["territory"]:raise PermissionError("License review required")
        run([*c["runner"],paths[0],out/"model.glb",poly],ROOT,job)
    elif engine=="comfyui":comfy(job,paths,out)
    outputs=[]
    for p in sorted(out.iterdir()):
        if not p.is_file() or p.suffix.lower() not in IMAGES|{".glb"}:continue
        if p.stat().st_size>MAX_FILE or p.stat().st_size==0:raise ValueError("Output size invalid")
        if p.suffix.lower()==".glb":
            with p.open("rb") as f: h=f.read(12)
            if len(h)!=12 or h[:4]!=b"glTF" or int.from_bytes(h[4:8],"little")!=2 or int.from_bytes(h[8:12],"little")!=p.stat().st_size:raise ValueError("Invalid GLB output")
        outputs.append(p.name)
    if not outputs:raise RuntimeError("No supported output")
    update(job,status="succeeded",stage="ready-for-review",progress=100,message="Output ready for import and QA",outputs=outputs)
def loop():
    while True:
        job=Q.get()
        try:
            update(job,status="running",stage="running",progress=None,message="Running configured adapter")
            execute(job)
        except Exception as e:
            # Never echo provider response bodies, credentials, signed URLs or shell arguments.
            msg=type(e).__name__
            if job.get("providerTaskId"):msg+="; check saved provider task before retry"
            update(job,status="interrupted" if isinstance(e,Uncertain) else "failed",stage="reconcile" if isinstance(e,Uncertain) else "failed",message=msg)
        finally:Q.task_done()
def submit(body):
    if not isinstance(body,dict):raise ValueError("Invalid JSON")
    eng=body.get("engine")
    if eng not in ENGINES or not configured(eng):raise ValueError("Adapter not configured")
    if eng in ("free-auto","hf-trellis") and body.get("publicConsent") is not True:raise PermissionError("Explicit public image upload consent required")
    if eng in PAID and body.get("allowPaid") is not True:raise PermissionError("Explicit paid consent required")
    if eng=="hunyuan" and body.get("territory") is not True:raise PermissionError("License review required")
    items=body.get("inputs",[]);image=eng not in ("blender","meshy-rig");allowed=IMAGES if image else MODELS
    if not isinstance(items,list) or not 1<=len(items)<= (4 if eng in ("fal","meshy") else 1):raise ValueError("Invalid input count")
    poly=body.get("polycount",12000);height=body.get("height",1.0)
    if type(poly) is not int or not 1000<=poly<=100000 or type(height) not in (int,float) or not .1<=height<=10:raise ValueError("Invalid model parameters")
    with LOCK:
        if sum(j["status"] in ("queued","running") for j in JOBS.values())>=8:raise ValueError("Queue full")
        uid=str(uuid.uuid4());directory=DATA/uid
        (directory/"input").mkdir(parents=True)
        try:
            names=[]
            for i,item in enumerate(items):
                suffix=Path(item.get("name","")).suffix.lower()
                if suffix not in allowed or (eng=="meshy-rig" and suffix!=".glb"):raise ValueError("Unsupported input type")
                value=item.get("data","")
                if not isinstance(value,str) or not value.startswith("data:") or ";base64," not in value:raise ValueError("Invalid data URI")
                raw=base64.b64decode(value.split(",",1)[1],validate=True)
                if not raw or len(raw)>20*1024*1024:raise ValueError("Input exceeds 20 MB")
                if suffix==".glb" and raw[:4]!=b"glTF":raise ValueError("Invalid GLB magic")
                if suffix==".png" and not raw.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("Invalid PNG")
                if suffix in (".jpg",".jpeg") and not raw.startswith(b"\xff\xd8"):raise ValueError("Invalid JPEG")
                if suffix==".webp" and not (raw[:4]==b"RIFF" and raw[8:12]==b"WEBP"):raise ValueError("Invalid WEBP")
                name="input-"+str(i)+suffix;(directory/"input"/name).write_bytes(raw);names.append(name)
            job={"id":uid,"engine":eng,"status":"queued","stage":"queued","progress":0,"message":"Waiting in local queue","created":time.time(),"inputs":names,"outputs":[],"options":{"polycount":poly,"height":height,"rig":body.get("rig") is True,"allowPaid":body.get("allowPaid") is True,"territory":body.get("territory") is True}}
            save(job);JOBS[uid]=job;Q.put(job);return job
        except Exception:shutil.rmtree(directory,ignore_errors=True);raise
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def cors(self):
        origin=self.headers.get("Origin")
        if origin in ORIGINS:
            self.send_header("Access-Control-Allow-Origin",origin);self.send_header("Vary","Origin")
            self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers","Authorization, Content-Type")
            self.send_header("Access-Control-Allow-Private-Network","true")
    def json(self,status,value):
        b=json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.cors();self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def authorized(self):
        origin=self.headers.get("Origin")
        return (not origin or origin in ORIGINS) and hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+TOKEN)
    def do_OPTIONS(self):
        if self.headers.get("Origin") not in ORIGINS:self.json(403,{"error":"Origin denied"});return
        self.send_response(204);self.cors();self.end_headers()
    def do_POST(self):
        if not self.authorized():self.json(401,{"error":"Unauthorized"});return
        if self.path!="/api/jobs":self.json(404,{"error":"Not found"});return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n<=0 or n>MAX_BODY:raise ValueError("Payload size invalid")
            self.json(202,submit(json.loads(self.rfile.read(n))))
        except (ValueError,PermissionError,TypeError,KeyError) as e:self.json(400,{"error":str(e)[:160]})
        except Exception:self.json(500,{"error":"Task validation failed"})
    def do_GET(self):
        p=urlparse(self.path).path
        if p.startswith("/api/"):
            if not self.authorized():self.json(401,{"error":"Unauthorized"});return
            if p=="/api/health":self.json(200,{"version":"0.2.0","engines":{x:{"ready":configured(x)} for x in ENGINES}});return
            if p=="/api/providers":
                try:self.json(200,{"policy":"free-first","paidEnabled":CFG.get("cloud",{}).get("allowPaid") is True,"providers":GATE.status()})
                except Exception:self.json(503,{"error":"Quota ledger unavailable; free calls blocked"})
                return
            m=re.fullmatch(r"/api/jobs/([a-f0-9-]{36})(?:/files/([A-Za-z0-9._-]+))?",p)
            if not m or m[1] not in JOBS:self.json(404,{"error":"Not found"});return
            j=JOBS[m[1]]
            if not m[2]:self.json(200,j);return
            if j["status"]!="succeeded" or m[2] not in j["outputs"]:self.json(404,{"error":"Not found"});return
            self.send_file(DATA/m[1]/"output"/m[2]);return
        base=(ROOT/"dist").resolve();file=(base/unquote(p).lstrip("/")).resolve()
        if file==base:file=base/"index.html"
        if base not in file.parents or not file.is_file():self.json(404,{"error":"Build frontend first"});return
        self.send_file(file)
    def send_file(self,file):
        self.send_response(200);self.cors();self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Type",("model/gltf-binary" if file.suffix==".glb" else mimetypes.guess_type(file.name)[0] or "application/octet-stream"));self.send_header("Content-Length",str(file.stat().st_size));self.end_headers()
        with file.open("rb") as f:shutil.copyfileobj(f,self.wfile)
if __name__=="__main__":
    threading.Thread(target=loop,daemon=True).start()
    print("Asset Factory: http://127.0.0.1:"+str(PORT),flush=True)
    print("Worker token (keep private): "+TOKEN,flush=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),Handler).serve_forever()
