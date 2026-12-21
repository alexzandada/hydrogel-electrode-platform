"""Run with the rebuild directory argument to compare the published geometry."""

import csv, math, re, json, sys, zipfile
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from reader import models
import fixture as f

root = f.ROOT
elec = root.parents[1] / "electronics/V35"
rebuilt = Path(sys.argv[1])


def step(p):
    s = cq.importers.importStep(str(p)).val()
    assert s.isValid(), p
    return s


def size(s):
    b = s.BoundingBox()
    return [b.xlen, b.ylen, b.zlen]


def drills(side):
    result = []
    with zipfile.ZipFile(next(elec.glob("V35_" + side + "*_Gerber.zip"))) as z:
        assert z.testzip() is None
        for kind in ["PTH", "NPTH"]:
            s = z.read(f"Drill_{kind}_Through.DRL").decode()
            sizes = dict(re.findall(r"T(\d+)C([\d.]+)", s))
            for line in s.splitlines():
                if re.fullmatch("T[0-9]+", line):
                    d = float(sizes[line[1:]])
                if line.startswith("X"):
                    u, v = map(float, line[1:].split("Y"))
                    result.append((u, v, d, kind))
    return result


checked = {}
meshes = {}
for path in sorted((root / "STL_mm").glob("*.stl")):
    n = path.stem
    m = trimesh.load(path)
    new = trimesh.load(rebuilt / "STL_mm" / path.name)
    assert m.is_volume and new.is_volume and m.body_count == 1, n
    assert (
        np.allclose(m.extents, new.extents, atol=0.001)
        and abs(m.volume - new.volume) < 0.02
    ), n
    p = Path("STEP_mm") / (n + ".step")
    a, b = step(root / p), step(rebuilt / p)
    assert (
        np.allclose(size(a), size(b), atol=0.001)
        and abs(a.Volume() - b.Volume()) < 0.01
    ), n
    assert abs(a.Volume() / m.volume - 1) < 0.003, n
    checked[n] = dict(
        extents_mm=m.extents.round(3).tolist(),
        step_mm3=round(a.Volume(), 3),
        rebuilt_stl_delta_mm3=round(abs(m.volume - new.volume), 5),
    )
    meshes[path.name] = m
    print(n, flush=True)
assert len(checked) == 9
plates = {}
for record in json.loads((root / "checks/slices.json").read_text()):
    name = record["file"]
    plate = root / "Bambu_A1_0.4mm" / name
    assert not record["slicer_warning"]
    objects = []
    for k, m in models(plate):
        assert m.is_volume and abs(m.volume / meshes[k].volume - 1) < 0.0001, k
        assert (
            abs(m.bounds[0, 2]) < 0.001
            and m.bounds.min() > -0.001
            and m.bounds.max() <= 256
        ), k
        objects.append(k)
    assert sorted(objects) == sorted(
        q["file"] for q in record["objects"] for _ in range(q["qty"])
    )
    plates[name] = objects
assert len(plates) == 6 and set(sum(plates.values(), [])) == set(meshes)
assembly = step(root / "STEP_mm/H080_dry.step")
wiring = list(
    csv.reader((elec / "wiring.csv").read_text(encoding="utf-8-sig").splitlines())
)[1:]
assert len(wiring) == 14
boards = {}
for side, x, count in [("T09", 5, 9), ("B05", 45, 5)]:
    (pcb,) = [
        a
        for a in assembly.Solids()
        if abs(a.BoundingBox().ylen - 99.8) < 0.001 and abs(a.Center().x - x) < 0.01
    ]
    holes = [
        (e.arcCenter().x, e.arcCenter().y, e.radius() * 2)
        for e in pcb.Edges()
        if e.geomType() == "CIRCLE" and abs(e.arcCenter().z + 22.4) < 1e-4
    ]
    job = drills(side)
    assert len(holes) == len(job) == count * 2 + 2
    err = max(
        math.dist(pt[:3], h)
        for pt, h in zip(
            sorted(job), sorted(tuple(round(v, 6) for v in h) for h in holes)
        )
    )
    assert err < 0.001, (side, err)
    assert sorted((u, v, d) for u, v, d, k in job if k == "NPTH") == [
        (x, -1.5, 5.65),
        (x, 76.5, 5.65),
    ]
    guide = step(root / "STEP_mm" / ("R2_" + side + ".step"))
    pins = []
    rows = [r for r in wiring if r[0] == side]
    assert len(rows) == count
    for i, r in enumerate(rows, 1):
        y = 7.5 + (i - 1) * (7.5 if count == 9 else 15)
        assert (x, y, 2.8, "PTH") in job
        assert (float(r[3]), float(r[4]), int(r[5])) == (x, y, i)
        target = ("U28", 6 - i) if i <= 5 else ("U29", 15 - i)
        if count == 5:
            target = ("U30", i)
        assert (r[6], int(r[7])) == target and r[8] == "T%02d" % (
            i if count == 9 else i + 14
        )
        pins.extend([f.socket(x, y), f.plunger(x, y).translate((0, 0, 1.3))])
    overlap = guide.intersect(cq.Compound.makeCompound(pins)).Volume()
    assert overlap < 0.0001
    boards[side] = dict(
        contacts=count,
        drills=len(job),
        max_xy_diameter_error_mm=err,
        guide_free_pin_overlap_mm3=overlap,
    )
print(boards)
(root / "checks/verification.json").write_text(
    json.dumps(dict(models=checked, plates=plates, boards=boards), indent=2) + "\n"
)
