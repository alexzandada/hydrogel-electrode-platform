"""Editable CadQuery model. All work coordinates follow the V3.5 PCB axes in mm."""

import json
from pathlib import Path

import cadquery as cq
import trimesh

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / "design.json").read_text())
V = cq.Vector
Z_FLOOR = -35
Z_PCB = -22.4
Z_PCB_BOTTOM = -24
Z_WORK = -16
Z_CAP = -8.2
OFFSETS = (-1.5, 76.5)
S = P["socket"]
G = P["side_clearance"]


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(x, y, a, b, d, d_top=None):
    if d_top is None or abs(d - d_top) < 1e-8:
        return cq.Solid.makeCylinder(d / 2, b - a, V(x, y, a))
    return cq.Solid.makeCone(d / 2, d_top / 2, b - a, V(x, y, a))


def fuse(shapes):
    a, *b = list(shapes)
    return a.fuse(*b).clean() if b else a


def cut(a, tools):
    tools = list(tools)
    return a.cut(*tools).clean() if tools else a


def row(r):
    k = P["rows"][r]
    dy = k["pitch"]
    return (
        k["x"],
        [round(37.5 + (i - (k["count"] - 1) / 2) * dy, 4) for i in range(k["count"])],
        k["bolt_y"],
    )


def rows(x):
    return P["xh_rows"]["T" if x < 25 else "B"]


def pins(u, n):
    return [u + (i - (n - 1) / 2) * P["connector_pitch"] for i in range(n)]


def outline(x):
    a, b = (-9.5, 19.5) if x < 25 else (35.5, 54.5)
    return [
        (x - 5, -5.6),
        (x + 5, -5.6),
        (x + 5, 88),
        (b, 88),
        (b, 94.2),
        (a, 94.2),
        (a, 88),
        (x - 5, 88),
    ]


def pcb(x, ys):
    a = shear_poly(
        [(u, v, Z_PCB_BOTTOM) for u, v in outline(x)], (0, 0, P["pcb_thickness"])
    )
    holes = [cyl(x, y, Z_PCB_BOTTOM - 0.1, Z_PCB + 0.1, 5.65) for y in OFFSETS]
    holes += [cyl(x, y, Z_PCB_BOTTOM - 0.1, Z_PCB + 0.1, S["pcb_hole"]) for y in ys]
    holes += [
        cyl(t, P["xh_y"], Z_PCB_BOTTOM - 0.1, Z_PCB + 0.1, P["pin_hole"])
        for u, n in rows(x)
        for t in pins(u, n)
    ]
    return cut(a, holes)


def connector(u, n):
    dy = P["xh_y"] - 94.25
    h = Z_PCB_BOTTOM
    w = (n - 1) * P["connector_pitch"] / 2 + 2.5
    shell = box(u - w, u + w, 90.8, 100, h - 7, h)
    cavity = box(u - w + 0.85, u + w - 0.85, 95.3, 100.2, h - 6.15, h - 0.85)
    key = box(u - 2, u + 2, 96, 100.2, h - 7.2, h - 5.9)
    shell = cut(shell, [fuse([cavity, key])])
    plug = fuse(
        [
            box(u - w + 1.1, u + w - 1.1, 95.65, 100.55, h - 5.95, h - 1.05),
            box(u - w + 0.35, u + w - 0.35, 100.4, 108, h - 6.65, h - 0.35),
            box(u - 1.7, u + 1.7, 96.5, 105, h - 7.45, h - 5.6),
        ]
    )
    leads = []
    holes = []
    bores = []
    for t in pins(u, n):
        leads.append(
            fuse(
                [
                    box(
                        t - 0.32,
                        t + 0.32,
                        94.25 - 0.32,
                        94.25 + 0.32,
                        h - 3.82,
                        Z_PCB + 1.2,
                    ),
                    box(t - 0.32, t + 0.32, 94.25 - 0.32, 99.55, h - 3.82, h - 3.18),
                ]
            )
        )
        holes.append(
            fuse(
                [
                    box(
                        t - 0.36,
                        t + 0.36,
                        94.25 - 0.36,
                        94.25 + 0.36,
                        h - 3.86,
                        h + 0.1,
                    ),
                    box(t - 0.36, t + 0.36, 94.25 - 0.36, 95.5, h - 3.86, h - 3.14),
                ]
            )
        )
        bores.append(box(t - 0.5, t + 0.5, 95.5, 108.15, h - 4, h - 3))
    return tuple(
        q.translate(V(0, dy, 0))
        for q in (cut(shell, holes), cut(plug, bores), cq.Compound.makeCompound(leads))
    )


def shear_poly(points, vector):
    w = cq.Wire.makePolygon([V(*p) for p in points], close=True)
    return cq.Solid.extrudeLinear(w, [], V(*vector))


def mesh(shape):
    verts, faces = shape.tessellate(0.035, 0.11)
    m = trimesh.Trimesh(
        vertices=[v.toTuple() for v in verts], faces=faces, process=True
    )
    m.update_faces(m.nondegenerate_faces(height=1e-9))
    m.remove_unreferenced_vertices()
    return m


# All coordinates in mm. Left is 9P. Operator faces the short end at Y < 0.
def rr(a, b, c, d, z, t, r=1):
    return (
        cq.Workplane("XY", origin=((a + b) / 2, (c + d) / 2, z))
        .rect(b - a, d - c)
        .extrude(t - z)
        .edges("|Z")
        .fillet(r)
        .val()
    )


def flip(s):
    return s.mirror("YZ", (25, 0, 0))


def guide(y):
    foot = rr(-13, -5, y - 3.5, y + 3.5, -35, 6.5, 1.3)
    # Four planar ramps meet the open slot before any graphite touches the funnel.
    cuts = []
    for sign in (1, -1):
        cuts.append(
            shear_poly(
                [
                    (-9 + sign * u, y - 5, z)
                    for u, z in [(4, 4.4), (6, 4.4), (6, 7), (1.4, 7)]
                ],
                (0, 10, 0),
            )
        )
        cuts.append(
            shear_poly(
                [
                    (-15, y + sign * u, z)
                    for u, z in [(3.5, 4.4), (6, 4.4), (6, 7), (0.9, 7)]
                ],
                (12, 0, 0),
            )
        )
    return cut(foot, cuts)


def base():
    ring = cut(
        rr(-13, 63, -7, 82, -35, -30.6, 5), [rr(-5.5, 55.5, 2.5, 72.5, -35.1, -30, 4)]
    )
    pieces = [ring, guide(12), flip(guide(55))] + [
        mount(x, y) for x in (5, 45) for y in OFFSETS
    ]
    return fuse(pieces + [q for y in P["m4_y"] for q in (pillar(y), flip(pillar(y)))])


def mount(x, y):
    return cut(
        fuse(
            [
                cyl(x, y, -35, -24, 8.6),
                cyl(x, y, -24.3, -13.55, 5.1),
                cyl(x, y, -13.55, -13.2, 5.1, 4.4),
            ]
        ),
        [cyl(x, y, -21.5, -13, 2.55), cyl(x, y, -13.8, -13.1, 2.55, 3.25)],
    )


def screw(x, y):
    return cut(
        fuse(
            [
                cyl(x, y, -10, -8.5, 3, 6),
                cyl(x, y, -13.16, -9.94, 3),
                cyl(x, y, -18.5, -13.1, 2.46),
            ]
        ),
        [
            box(x - 2, x + 2, y - 0.35, y + 0.35, -9.3, -8.4),
            box(x - 0.35, x + 0.35, y - 2, y + 2, -9.3, -8.4),
        ],
    )


def seat(x, ys, mounts=OFFSETS):
    slab = rr(x - 4.1, x + 4.1, mounts[0] - 3.85, mounts[-1] + 3.85, Z_PCB, Z_CAP, 2.8)
    holes = []
    z = Z_PCB
    for y in ys:
        # R2 section in PCB coordinates. The funnel faces the print bed.
        profile = P["guide_profile"]
        pts = [(0, -0.2)] + [(d / 2, h) for h, d in profile] + [(0, 14.4)]
        holes.append(
            cq.Workplane("XZ", origin=(x, y, z))
            .polyline(pts)
            .close()
            .revolve(360, (0, 0), (0, 1))
            .val()
        )
    for y in mounts:
        holes.append(
            fuse(
                [
                    cyl(x, y, -22.6, -8, 3.55),
                    cyl(x, y, -22.6, -12.85, 5.75),
                    cyl(x, y, -10.1, -8, 3.2, 7.4),
                ]
            )
        )
    return cut(slab, holes)


def socket(x, y):
    z = Z_PCB
    return cut(
        fuse(
            [
                cyl(x, y, z - S["tail_length"], z, S["tail_d"]),
                cyl(x, y, z, z + 1, 4),
                cyl(x, y, z + 1, z + 4.3, 2.8),
                cyl(x, y, z + 4.3, z + 4.7, 2.8, 2.18),
            ]
        ),
        [cyl(x, y, z + 1.11, z + 4.8, 1.90)],
    )


def plunger(x, y):
    # Round nose, compressed at home. Internal spring omitted.
    return fuse(
        [
            cyl(x, y, Z_WORK - 3.85, Z_WORK - 0.90, 1.8),
            cq.Solid.makeSphere(0.9, V(x, y, Z_WORK - 0.9)),
        ]
    )


def relief(y, gap):
    y += 1 - gap / 2
    # One in-plane PETG cantilever per rod, clear of the tray edge.
    # Fixed half-round, tangent flat tongue. The two long slots join at their free end.
    tip = y + gap - 1
    a = rr(-2.1, 7.45, tip - 0.92, tip, -5.2, 0.2, 0.43)
    b = rr(-2.1, 7.45, tip + 1.25, tip + 2.3, -5.2, 0.2, 0.49)
    c = box(6.45, 7.45, tip - 0.49, tip + 1.79, -5.2, 0.2)
    bore = cyl(5, y + 0.12, -5.2, 0.2, 2.24).intersect(
        box(3, 7, y - 2, y + 0.40, -6, 1)
    )
    mid = y - 1 + gap / 2
    flare = [cyl(5, mid, -5.1, -4.32, 3.05, 1.54), cyl(5, mid, -0.68, 0.1, 1.54, 3.05)]
    return fuse([a, b, c, bore, *flare])


def notch(y):
    return rr(-16, -5 + G, y - 3.5 - G, y + 3.5 + G, -5.2, 0.5, 0.95)


def grip():
    tab = rr(-23, -6, 25.5, 49.5, -5, 0, 4)
    ridges = [rr(u - 0.66, u + 0.66, 30, 45, -0.1, 0.55, 0.62) for u in [-19, -16, -13]]
    return fuse([tab, *ridges])


def tray(gap):
    frame = rr(-9, 59, -6, 81, -5, 0, 3.8)
    # 4 by 5 open cells, same grid centres as V3.5
    holes = []
    for x0, x1 in [(9, 14.25), (15.75, 24.25), (25.75, 34.25), (35.75, 41)]:
        for y0, y1 in [
            (-0.7, 14.25),
            (15.75, 29.25),
            (30.75, 44.25),
            (45.75, 59.25),
            (60.75, 75.7),
        ]:
            holes.append(rr(x0, x1, y0, y1, -5.2, 0.2, 1.15))
    holes.extend([notch(12), flip(notch(55))])
    holes.extend(relief(y, gap) for y in row("T09")[1])
    holes.extend(flip(relief(y, gap)) for y in row("B05")[1])
    # End fences plus short side stops. No lid, top pins or wedges.
    stops = [rr(2, 48, lo, lo + 2.3, -0.3, 1.25, 1) for lo in (-3.8, 76.5)]
    for y in P["m4_y"]:
        x = P["m4_x"]
        lug = rr(-12.15, -4, y - 5.25, y + 5.25, -5, 0, 2.15)
        stops.extend([lug, flip(lug)])
        for xx in [x, 50 - x]:
            cuts = fuse([cyl(xx, y, -5.2, 0.2, 5.1), cyl(xx, y, -5.1, -4.5, 6.20, 5.1)])
            holes.append(cuts)
    for y in [3.1, 71.9]:
        pad = rr(-2.9, -0.9, y - 0.8, y + 0.8, -0.2, 1.25, 0.55)
        stops.extend([pad, flip(pad)])
    return cut(fuse([frame, grip(), flip(grip()), *stops]), holes)


def pillar(y):
    x = P["m4_x"]
    half = P["slot_width"] / 2
    solid = rr(-12.8, -1.0, y - 5.82, y + 5.82, -35, -5, 1.6)
    a, b = (y - 6.2, y + 4.32) if y < 20 else (y - 4.32, y + 6.2)
    return cut(
        solid,
        [
            box(x - half, x + half, a, b, -11.3, -7.30),
            cyl(x, y, -15.6, -4.9, 4.76),
            cyl(x, y, -5.55, -4.9, 4.76, 5.86),
        ],
    )


def hexagon(x, y, z, flats, h):
    return (
        cq.Workplane("XY", origin=(x, y, z))
        .polygon(6, flats * 2 / 3**0.5)
        .extrude(h)
        .val()
        .rotate((x, y, 0), (x, y, 1), 30)
    )


def nut(x, y, t):
    return cut(
        hexagon(x, y, t - P["nut_thick"], P["nut_flats"], P["nut_thick"]),
        [cyl(x, y, t - 4, t + 0.1, 4.02)],
    )


def bolt(x, y, z):
    return fuse([cyl(x, y, z - 12, z, 4), hexagon(x, y, z, 7, 3)])
