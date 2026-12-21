"""One-piece, squeeze-to-close holder with a pass-through; millimetres."""

import numpy as np
from fixture import cq, V, cyl, box, rr, shear_poly, fuse

L = 20.4
H = 9.2
Z = H / 2
A = 1.65
F = 0.54


def groove(x0, x1, h):
    return shear_poly(
        [(x0, y, Z + z) for y, z in [(h, 0), (0, h), (-h, 0), (0, -h)]], (x1 - x0, 0, 0)
    )


def tool():
    # A continuous diamond void gives two support-free V faces on each jaw.
    right = rr(0, L, F, 8.6, 0, H, 0.68)

    # front and rear lead-ins (square rotated by 45 degrees)
    def ring(x, r):
        return cq.Wire.makePolygon(
            [V(x, y, Z + z) for y, z in [(r, 0), (0, r), (-r, 0), (0, -r)]], close=True
        )

    relief = cq.Solid.makeLoft(
        [ring(-0.1, 2.22), ring(0.63, A), ring(L - 0.62, A), ring(L + 0.1, 2.22)],
        ruled=True,
    )
    right = right.cut(relief)
    # A slim, tapered nose leaves the fingers behind the sharpener.
    right = right.cut(
        shear_poly(
            [(-1, 4.20, -0.1), (5.25, 8.60, -0.1), (5.25, 11, -0.1), (-1, 11, -0.1)],
            (0, 0, H + 0.2),
        )
    )
    # Short engraved index 4 mm from the front edge.
    right = right.cut(box(3.75, 4.25, 2.55, 5.98, H - 0.48, H + 0.1))
    # Shallow flutes for fingertips, along Z.
    right = right.cut(
        *[cyl(x, 8.93, -0.1, H + 0.1, 1.67) for x in np.arange(6, 18.1, 2.4)]
    )
    beams = [box(L - 0.65, 45.5, y, y + 1.28, 0, H) for y in [2.14, 6.82]]
    heel = rr(44.6, 52.4, -8.6, 8.6, 0, H, 1.2).cut(groove(44, 53, 3.05))
    half = fuse([right, *beams])
    s = fuse([half, half.mirror("XZ"), heel])
    # Radius the vertical roots where each leaf meets the jaws and rear bridge.
    edges = [
        e
        for e in s.Edges()
        if e.BoundingBox().zlen > H - 0.01
        and min(abs(e.Center().x - u) for u in (L, 44.6)) < 0.001
        and any(abs(abs(e.Center().y) - u) < 0.001 for u in (2.14, 3.42, 6.82, 8.10))
    ]
    interior = [e for e in edges if abs(e.Center().y) < 7.7]
    if interior:
        s = s.fillet(0.78, interior)
    return s, right
