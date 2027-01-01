import json, struct, tempfile, unittest
from pathlib import Path
import numpy as np
from validate_character_geometry import validate

def make_fixture(path):
    # Three vertices, one triangle, four joint influences per vertex.
    chunks=[]; views=[]; accessors=[]
    def add(data, component, kind, count, width):
        offset=sum(len(x) for x in chunks)
        chunks.append(data)
        views.append({"buffer":0,"byteOffset":offset,"byteLength":len(data)})
        accessors.append({"bufferView":len(views)-1,"componentType":component,"count":count,"type":kind})
        return len(accessors)-1
    pos=add(np.array([[0,0,0],[1,0,0],[0,1,0]],dtype="<f4").tobytes(),5126,"VEC3",3,3)
    joints=add(np.zeros((3,4),dtype="<u2").tobytes(),5123,"VEC4",3,4)
    weights=add(np.array([[1,0,0,0]]*3,dtype="<f4").tobytes(),5126,"VEC4",3,4)
    indices=add(np.array([0,1,2],dtype="<u2").tobytes(),5123,"SCALAR",3,1)
    binary=b"".join(chunks)
    while len(binary)%4: binary+=b"\0"
    doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":sum(len(x) for x in chunks)}],
      "bufferViews":views,"accessors":accessors,
      "nodes":[{"name":"Root"},{"name":"Head"},{"name":"LeftHand"},{"name":"LeftIndexFinger"}],
      "skins":[{"joints":[0,1,2,3]}],
      "meshes":[{"primitives":[{"attributes":{"POSITION":pos,"JOINTS_0":joints,"WEIGHTS_0":weights},"indices":indices}]}]}
    raw=json.dumps(doc,separators=(",",":")).encode()
    raw+=b" "*((4-len(raw)%4)%4)
    total=12+8+len(raw)+8+len(binary)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(binary),b"BIN\0")+binary)

class GeometryValidatorTests(unittest.TestCase):
    def test_valid_skinned_mesh(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"tiny.glb"; make_fixture(path)
            r=validate(path,min_vertices=3,min_triangles=1)
            self.assertEqual(r["status"],"passed")
            self.assertEqual(r["vertex_count"],3)
            self.assertEqual(r["triangle_count"],1)
            self.assertEqual(r["anatomical_rig_coverage"]["fingers"]["count"],1)
    def test_rejects_corrupt_header(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"bad.glb"; path.write_bytes(b"not-a-glb")
            with self.assertRaises(ValueError): validate(path,min_vertices=1)

if __name__=="__main__": unittest.main()
