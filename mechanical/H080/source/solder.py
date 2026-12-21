import cadquery as q
from pathlib import Path

V = q.Vector
root = Path(__file__).resolve().parents[1]


def box(a, b, c, d, e, f):
    return q.Solid.makeBox(b - a, d - c, f - e, V(a, c, e))


def rr(a, b, c, d, e, f, r):
    w = q.Workplane("XY", obj=box(a, b, c, d, e, f))
    return w.edges("|Z").fillet(r).val()


def cyl(x, y, z, h, d, e=None):
    return (
        q.Solid.makeCylinder(d / 2, h - z, V(x, y, z))
        if e == None
        else q.Solid.makeCone(d / 2, e / 2, h - z, V(x, y, z))
    )


def comb(s):
    return s[0].fuse(*s[1:]).clean() if len(s) > 1 else s[0]


def profile(x, y, points):
    return (
        q.Workplane("XZ", origin=(x, y, 0))
        .polyline(
            [(0, points[0][0])] + [(r / 2, z) for z, r in points] + [(0, points[-1][0])]
        )
        .close()
        .revolve(360, (0, 0), (0, 1))
        .val()
    )


def prism(ps, y0, y1):
    return (
        q.Workplane("XZ", origin=(0, y1, 0)).polyline(ps).close().extrude(y1 - y0).val()
    )


def hole(x, y, extra=0):
    return profile(
        x,
        y,
        [
            (2.44, 2.16 + extra),
            (4.34, 2.16 + extra),
            (4.92, 3.12 + extra),
            (6.51, 3.12 + extra),
            (7.40, 4.96 + extra),
            (10, 4.96 + extra),
        ],
    )


def peg(x, y):
    p = profile(x, y, [(9.65, 5.42), (12.25, 5.42), (13.61, 4.04)])
    if y > 0:
        p = p.intersect(box(x - 4, x + 4, y - 2.33, y + 2.33, 9, 14))
    return p


def mark(s, x, y, z):
    # Seven-segment numerals.
    ls = [
        (-2, 2, 2.5, 3.5),
        (-2, 2, -0.5, 0.5),
        (-2, 2, -3.5, -2.5),
        (-2, -1, 0, 3),
        (1, 2, -3, 0),
        (1, 2, 0, 3),
    ]
    return comb(
        [
            box(x + a, x + b, y + c, y + d, z - 0.65, z + 0.2)
            for a, b, c, d in ls[: 6 if s == 9 else 5]
        ]
    )


H = 9.80


def rail():
    # A one-piece beam runs in the XY plane, with flexible end sections.
    arm = box(6.17, 7.45, -3.4, 78.4, 0, 7.56)
    mid = rr(5.72, 9.20, 16.45, 58.55, 0, 10.6, 0.95)
    tag = rr(6.3, 10.58, 31.0, 44.0, 0, 10.6, 1.05)
    flag = prism([(6.75, 10.5), (8.16, 12.52), (9.92, 12.52), (9.92, 10.5)], 32.2, 42.8)
    teeth = [
        prism(
            [
                (5.72, 10.44),
                (5.04, 11.40),
                (4.87, 11.40),
                (4.51, 11.72),
                (4.51, 11.88),
                (5.63, 13.16),
                (8.65, 13.16),
                (8.65, 10.40),
            ],
            a - 1.65,
            a + 1.65,
        )
        for a in [18.75, 56.25]
    ]
    # Transition from slim beam to rigid carriage with gentle radius.
    s = comb([arm, mid, tag, flag] + teeth)

    def verts(a):
        return [
            e
            for e in a.Edges()
            if e.BoundingBox().zlen > 7.45
            and e.BoundingBox().zlen < 7.65
            and abs(abs(e.Center().y - 37.5) - 21.05) < 0.04
        ]

    v = verts(s)
    if len(v) == 4:
        s = s.fillet(0.44, v)
    return s


def mainbody():
    b = comb(
        [
            rr(-8.6, 48.6, -6.6, -2.48, 0, 7.56, 1.12),
            rr(-8.6, 48.6, 77.48, 81.60, 0, 7.56, 1.12),
            rr(10, 30, 72.65, 81.6, 0, 7.56, 1.4),
            rr(10, 30, -6.6, 2.35, 0, 7.56, 1.4),
        ]
    )
    for x in [0, 40]:
        railbase = box(x - 4.86, x + 4.86, -5.03, 80.03, 0, H)
        b = b.fuse(railbase)
    b = b.clean()
    cuts = []
    posts = []
    for x in [0, 40]:
        cuts.append(rr(x - 3.55, x + 3.55, 3.3, 71.7, 7.24, 11, 1.1))
        for i in range(9 if x == 0 else 5):
            cuts.append(hole(x, 7.5 + (7.5 if x == 0 else 15) * i))
        for y in [-1.5, 76.5]:
            posts.append(peg(x, y))
        for a, bx in [(x - 5.77, x - 3.03), (x + 3.03, x + 5.77)]:
            for c, d in [(-7.0, 3.8), (71.2, 82.0)]:
                cuts.append(box(a, bx, c, d, 5.32, 10.02))
    cuts.extend([mark(9, 14, 77.1, 7.56), mark(5, 26, 77.1, 7.56)])
    for y in [-2.1, 77.1]:
        cuts.append(
            q.Workplane("XY", origin=(20, y, 6.92))
            .polyline(
                [
                    (-0.68, -3),
                    (0.68, -3),
                    (0.68, 0.4),
                    (2.4, 0.4),
                    (0, 3.4),
                    (-2.4, 0.4),
                    (-0.68, 0.4),
                ]
            )
            .close()
            .extrude(1)
            .val()
        )
    return b.cut(*cuts).fuse(*posts).clean()


def rails(x=0):
    a = rail()
    return [s.translate((x, 0, 0)) for s in [a.mirror("YZ"), a]]


def fixture():
    s = mainbody().fuse(*rails(0), *rails(40)).clean()
    v = [
        e
        for e in s.Edges()
        if abs(e.BoundingBox().zlen - 7.56) < 0.01
        and abs(abs(e.Center().y - 37.5) - 39.98) < 0.01
        and any(
            abs(abs(e.Center().x - a) - b) < 0.01 for a in (0, 40) for b in (6.17, 7.45)
        )
    ]
    if len(v) == 16:
        s = s.fillet(0.52, v)
    assert len(v) == 16
    return s
