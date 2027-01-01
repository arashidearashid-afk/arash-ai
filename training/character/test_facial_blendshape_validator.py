import json,struct,tempfile,unittest
from pathlib import Path
from validate_facial_blendshapes import validate
class Tests(unittest.TestCase):
 def fixture(self,names):
  payload=json.dumps({"meshes":[{"extras":{"targetNames":names},"primitives":[{"targets":[{} for _ in names]}]}]}).encode();payload+=b" " *((4-len(payload)%4)%4)
  chunk=struct.pack("<I4s",len(payload),b"JSON")+payload;raw=struct.pack("<4sII",b"glTF",2,12+len(chunk))+chunk
  f=tempfile.NamedTemporaryFile(suffix=".glb",delete=False);f.write(raw);f.close();self.addCleanup(lambda:Path(f.name).unlink(missing_ok=True));return f.name
 def test_accepts_morph_targets(self):
  names=["jawOpen","blink_L"];self.assertEqual(validate(self.fixture(names),names)["morph_target_count"],2)
 def test_rejects_missing_morph_target(self):
  with self.assertRaisesRegex(ValueError,"missing morph targets"):validate(self.fixture(["jawOpen"]),["jawOpen","blink_L"])
if __name__=="__main__":unittest.main()
