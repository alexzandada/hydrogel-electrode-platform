"""Prepare and slice editable Bambu A1 plates using installed profile data."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
APP = Path(os.environ.get("BAMBU_APP", "/Applications/BambuStudio.app"))
BAMBU = APP / "Contents/MacOS/BambuStudio"
PROFILES = APP / "Contents/Resources/profiles/BBL"


def profile(folder, name):
    file = PROFILES / folder / (name + ".json")
    value = json.loads(file.read_text())
    parent = value.pop("inherits", None)
    return (profile(folder, parent) if parent else {}) | value


def initialize(temp):
    machine = profile("machine", "Bambu Lab A1 0.4 nozzle")
    material = profile("filament", "Bambu PETG Basic @BBL A1")
    basic = profile("process", "0.16mm Optimal @BBL A1")
    for name, value in [("machine", machine), ("material", material)]:
        (temp / f"{name}.json").write_text(json.dumps(value))
    for name, fill, walls in [("solid", "100%", 5), ("base", "30%", 4)]:
        process = basic | {
            "layer_height": "0.16",
            "initial_layer_print_height": "0.2",
            "sparse_infill_density": fill,
            "sparse_infill_pattern": "zig-zag" if name == "solid" else "gyroid",
            "wall_loops": str(walls),
            "top_shell_layers": "6",
            "bottom_shell_layers": "6",
            "enable_support": "0",
            "wall_generator": "arachne",
            "curr_bed_type": "Textured PEI Plate",
            "outer_wall_speed": ["48"],
            "detect_thin_wall": "0",
            "enable_prime_tower": "0",
            "brim_type": "no_brim",
            "reduce_crossing_wall": "1",
            "max_travel_detour_distance": "0",
        }
        (temp / f"{name}.json").write_text(json.dumps(process))


def find(glob):
    return sorted((ROOT / "STL_mm").glob(glob))


def build(temp, name, paths, process, duplicates):
    scratch = temp / name
    scratch.mkdir()
    plate = ROOT / "Bambu_A1_0.4mm" / (name + ".3mf")
    counts = [duplicates.get(p.stem, 1) for p in paths]
    input_files = [
        str(path) for path, quantity in zip(paths, counts) for _ in range(quantity)
    ]
    args = [
        str(BAMBU),
        "--debug",
        "1",
        "--datadir",
        str(temp / "profile-data"),
        "--load-settings",
        str(temp / "machine.json") + ";" + str(temp / f"{process}.json"),
        "--load-filaments",
        str(temp / "material.json"),
        "--arrange",
        "1",
        "--outputdir",
        str(scratch),
        "--export-3mf",
        name + ".3mf",
    ]
    for operation in [["--slice", "1"], []]:
        log = subprocess.run(
            args + operation + input_files, capture_output=True, text=True
        )
        if log.returncode:
            raise RuntimeError(log.stdout + log.stderr)
        if operation:
            data = json.loads((scratch / "result.json").read_text())
            assert data["return_code"] == 0, data
            sliced = data["sliced_plates"]
            assert len(sliced) == 1 and not sliced[0]["warning_message"], sliced
            assert data["wall_loops"] == (5 if process == "solid" else 4), data[
                "wall_loops"
            ]
            assert abs(data["layer_height"] - 0.16) < 1e-4
            assert data["sparse_infill_density"] == (100 if process == "solid" else 30)
            assert sum(c["total_used_g"] for c in sliced[0]["filaments"]) > 0, sliced[
                0
            ]["filaments"]
            assert (scratch / "plate_1.gcode").stat().st_size > 10000
    # The delivered file contains settings and meshes, and omits cached printer commands.
    raw = scratch / (name + ".3mf")
    with ZipFile(raw) as z:
        assert z.testzip() is None and not any(
            n.endswith(".gcode") for n in z.namelist()
        )
        config = json.loads(z.read("Metadata/project_settings.config"))
        assert config["printer_model"] == "Bambu Lab A1" and config[
            "filament_type"
        ] == ["PETG"]
        assert config["printable_area"] == ["0x0", "256x0", "256x256", "0x256"], config[
            "printable_area"
        ]
        build = ET.fromstring(z.read("3D/3dmodel.model")).find("{*}build")
        assert len(build) == sum(counts), (name, len(build), counts)
        assert len(z.read("Metadata/plate_1.png")) > 1000
    plate.write_bytes(raw.read_bytes())
    times = sliced[0]["total_predication"]
    result = {
        "file": plate.name,
        "objects": [{"file": p.name, "qty": n} for p, n in zip(paths, counts)],
        "instance_count": sum(counts),
        "slicer": "Bambu Studio",
        "printer": config["printer_model"],
        "nozzle_mm": config["nozzle_diameter"][0],
        "filament": config["filament_type"][0],
        "layer_mm": config["layer_height"],
        "wall_loops": data["wall_loops"],
        "infill_percent": data["sparse_infill_density"],
        "slicer_warning": sliced[0]["warning_message"],
        "estimate_minutes": round(times / 60, 1),
        "estimate_g": round(sum(c["total_used_g"] for c in sliced[0]["filaments"]), 1),
    }
    print(result, flush=True)
    return result


if __name__ == "__main__":
    out = ROOT / "Bambu_A1_0.4mm"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="t041_") as d:
        t = Path(d)
        initialize(t)
        group = ["D01_M4", "W01_G160", "R2_T09", "R2_B05"]
        result = []
        for name, names in [
            ("01_H080_G160_R2", group),
            ("02_R2_only", group[2:]),
            ("03_S14", ["S14"]),
            ("04_C25_S20", ["C25_W100", "S20"]),
            ("05_C25_W150", ["C25_W150"]),
            ("06_G25", ["G25_Grip"]),
        ]:
            result.append(
                build(
                    t, name, [ROOT / "STL_mm" / (n + ".stl") for n in names], "base", {}
                )
            )
        (ROOT / "checks/slices.json").write_text(json.dumps(result, indent=2) + "\n")
