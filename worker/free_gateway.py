"""Fail-closed provider registry and persistent local attempt quotas.
Free public compute is not guaranteed availability or commercial permission.
"""
import json, threading
from pathlib import Path
from datetime import datetime, timezone

PROVIDERS = {
 "hf-trellis": {"kind":"public-space","space":"trellis-community/TRELLIS","api":"/generate_and_extract_glb","billing":"anonymous-zero-gpu-quota","license":"review","source":"https://huggingface.co/spaces/trellis-community/TRELLIS","dailyLimit":1},
 "hf-trellis2": {"kind":"public-space","space":"microsoft/TRELLIS.2","billing":"unverified","license":"review","source":"https://huggingface.co/spaces/microsoft/TRELLIS.2","dailyLimit":1},
 "tripo": {"kind":"commercial","billing":"paid","license":"review","source":"https://developers.tripo3d.ai/en/pricing","dailyLimit":0},
 "trellis2": {"kind":"local","billing":"local","license":"review","dailyLimit":0},
 "trellis1": {"kind":"local","billing":"local","license":"review","dailyLimit":0},
 "triposr": {"kind":"local","billing":"local","license":"review","dailyLimit":0},
}
class Gateway:
 def __init__(self, path, config):
    self.path=Path(path);self.config=config;self.lock=threading.RLock()
 def eligible(self, name):
    p=PROVIDERS.get(name,{})
    c=self.config.get(name,{})
    if p.get("kind")=="local":return c.get("enabled") is True
    return (p.get("kind")=="public-space" and name=="hf-trellis" and c.get("enabled") is True
            and c.get("freeVerified") is True and c.get("termsReviewed") is True
            and c.get("anonymousOnly") is True and bool(c.get("reviewEvidence")) and bool(c.get("reviewDate")))
 def _read(self):
    if not self.path.exists():return {}
    data=json.loads(self.path.read_text("utf-8"))
    if not isinstance(data,dict):raise ValueError("Invalid quota ledger")
    return data
 def reserve(self,name):
    if not self.eligible(name):raise PermissionError("Provider not approved for free mode")
    with self.lock:
      p=PROVIDERS[name];cap=p["dailyLimit"]
      if p["kind"]=="local":return
      limit=self.config.get(name,{}).get("dailyLimit",cap)
      if type(limit) is not int or not 1<=limit<=cap:raise ValueError("Invalid daily quota")
      day=datetime.now(timezone.utc).date().isoformat()
      data=self._read();key=day+":"+name;n=data.get(key,0)
      if type(n) is not int or n<0:raise ValueError("Invalid quota count")
      if n>=limit:raise PermissionError("Daily attempt quota exhausted")
      data[key]=n+1
      self.path.parent.mkdir(parents=True,exist_ok=True)
      tmp=self.path.with_suffix(".tmp");tmp.write_text(json.dumps(data),"utf-8");tmp.replace(self.path)
 def status(self):
    with self.lock:
      data=self._read();day=datetime.now(timezone.utc).date().isoformat()
      return {k:{**v,"eligible":self.eligible(k),"attemptsToday":data.get(day+":"+k,0),"commercialApproved":False} for k,v in PROVIDERS.items()}
 def candidates(self):
    return [n for n in ("hf-trellis","hf-trellis2","trellis2","trellis1","triposr") if self.eligible(n)]
