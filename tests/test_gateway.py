import tempfile, unittest, sys, json, struct
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"worker"))
from free_gateway import Gateway
from online_providers import glb_check, download_glb, hf_generate, BeforeSubmit, Uncertain, HF
class GatewayTests(unittest.TestCase):
 def setUp(self):
    self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/"quota.json"
    self.config={"hf-trellis":{"enabled":True,"freeVerified":True,"termsReviewed":True,"anonymousOnly":True,"reviewEvidence":"official docs","reviewDate":"2026-12-02","dailyLimit":1},"tripo":{"enabled":True,"freeVerified":True,"termsReviewed":True,"anonymousOnly":True},"triposr":{"enabled":True}}
 def tearDown(self):self.temp.cleanup()
 def test_paid_cannot_enter_free_router(self):
    g=Gateway(self.path,self.config);self.assertEqual(g.candidates(),["hf-trellis","triposr"])
    with self.assertRaises(PermissionError):g.reserve("tripo")
 def test_quota_persists(self):
    Gateway(self.path,self.config).reserve("hf-trellis")
    g=Gateway(self.path,self.config)
    self.assertEqual(g.status()["hf-trellis"]["attemptsToday"],1)
    with self.assertRaises(PermissionError):g.reserve("hf-trellis")
 def test_fail_closed(self):
    self.config["hf-trellis"]["anonymousOnly"]=False
    self.assertFalse(Gateway(self.path,self.config).eligible("hf-trellis"))
 def test_glb_validation(self):
    p=Path(self.temp.name)/"m.glb";raw=json.dumps({"asset":{"version":"2.0"},"meshes":[{}]}).encode();raw+=b" "*((-len(raw))%4)
    p.write_bytes(struct.pack("<4sIIII",b"glTF",2,len(raw)+20,len(raw),0x4e4f534a)+raw)
    glb_check(p);p.write_bytes(b"fake")
    with self.assertRaises(ValueError):glb_check(p)
 def test_download_blocks_unknown_host(self):
    with self.assertRaises(ValueError):download_glb("https://localhost/model.glb",Path(self.temp.name)/"m.glb",{"example.com"})
 def test_schema_drift_no_submit(self):
    with patch("online_providers.read_json",return_value={}) as request, patch("online_providers.upload") as upload:
      with self.assertRaises(BeforeSubmit):hf_generate(Path("test.png"),Path(self.temp.name)/"m.glb",lambda **k:None)
      self.assertEqual(request.call_count,1);upload.assert_not_called()
if __name__=="__main__":unittest.main()
