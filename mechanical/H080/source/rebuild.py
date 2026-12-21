"""Build a separate set of models. Assembly coordinates use the PCB drawing datum."""

from pathlib import Path
import sys
import cadquery as cq
import numpy as np
import trimesh
import fixture as f
import grip, sand, solder, cut25


def parts():
    yield "D01_M4", f.base()
    yield "W01_G160", f.tray(f.P["jaw"])
    for side in f.P["rows"]:
        yield "R2_" + side, f.seat(*f.row(side))
    yield "S14", solder.fixture()
    yield "C25_W100", cut25.cutter(1.0)
    yield "C25_W150", cut25.cutter(1.5)
    yield "G25_Grip", grip.tool()[0]
    yield "S20", sand.ramp()


def dry(core):
    items = list(core)
    for side in f.P["rows"]:
        x, ys, ends = f.row(side)
        items.append(f.pcb(x, ys))
        for r in f.rows(x):
            items.extend(f.connector(*r))
        for y in ends:
            items.append(f.screw(x, y))
        for y in ys:
            items.extend(
                [
                    f.socket(x, y),
                    f.plunger(x, y).translate(
                        (0, 0, f.Z_PCB + f.S["free_h"] - f.Z_WORK)
                    ),
                ]
            )
    for x in [f.P["m4_x"], 50 - f.P["m4_x"]]:
        for y in f.P["m4_y"]:
            items.extend([f.bolt(x, y, 0), f.nut(x, y, -7.3)])
    return cq.Compound.makeCompound(items)


def build(out):
    if out.resolve() == f.ROOT:
        raise ValueError("Choose a separate build directory")
    step = out / "STEP_mm"
    stl = out / "STL_mm"
    for d in (step, stl):
        d.mkdir(parents=True, exist_ok=True)
    core = []
    for name, s in parts():
        print(name, flush=True)
        assert s.isValid() and len(s.Solids()) == 1, name
        if name.startswith(("D01", "W01", "R2")):
            core.append(s)
        s.exportStep(str(step / (name + ".step")))
        if name == "S14":
            verts, faces = s.tessellate(0.006, 0.10)
            m = trimesh.Trimesh(vertices=[v.toTuple() for v in verts], faces=faces)
        else:
            m = f.mesh(s)
        if name.startswith("R2_"):
            m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        m.apply_translation(-np.r_[m.bounds[:, :2].mean(axis=0), m.bounds[0, 2]])
        assert m.is_volume, name
        m.export(stl / (name + ".stl"))
    dry(core).exportStep(str(step / "H080_dry.step"))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
