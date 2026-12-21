import numpy as np, trimesh, zipfile
from pathlib import Path
from xml.etree import ElementTree as Et

base = Path(__file__).resolve().parents[2]


def mat(el):
    t = np.array(
        [float(q) for q in el.get("transform", "1 0 0 0 1 0 0 0 1 0 0 0").split()]
    ).reshape(4, 3)
    return np.vstack([t.T, [0, 0, 0, 1]])


def models(p):
    with zipfile.ZipFile(p) as z:
        files = {
            o.get("id"): o.find("metadata[@key='name']").get("value")
            for o in Et.fromstring(z.read("Metadata/model_settings.config")).findall(
                "object"
            )
        }
        root = Et.fromstring(z.read("3D/3dmodel.model"))
        obs = {
            o.get("id"): o.find(".//{*}component") for o in root.findall(".//{*}object")
        }
        for el in root.findall(".//{*}item"):
            k = el.get("objectid")
            o = obs[k]
            fname = next(
                v for key, v in o.attrib.items() if key.endswith("}path")
            ).lstrip("/")
            payload = Et.fromstring(z.read(fname))
            mesh = payload.find(".//{*}object[@id='" + o.get("objectid") + "']/{*}mesh")
            v = [[float(e.get(d)) for d in "xyz"] for e in mesh.find("{*}vertices")]
            f = [
                [int(e.get("v" + d)) for d in "123"] for e in mesh.find("{*}triangles")
            ]
            m = trimesh.Trimesh(vertices=v, faces=f)
            m.apply_transform(mat(el) @ mat(o))
            yield files[k], m


root = Path(__file__).resolve().parents[1]
