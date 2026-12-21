import math
from fixture import cq, V, box, rr, shear_poly, fuse


A = math.radians(20)
c = math.cos(A)
s = math.sin(A)
# x across paper, y feed direction, z height
Z = 2.6
R = 0.90
n0 = 0.30 * c + 0.20 - math.sqrt(2) * R
x1, x2 = 4.9, 25.4


def z(x, n):
    return Z + (n + x * s) / c


def point(u, y, n):
    return (u * c - n * s, y, Z + u * s + n * c)


def ramp():
    rest = rr(-14.8, 25.4, -12, 12, 0, Z, 1.65)
    body = rr(x1, x2, -12, 12, 0, 16, 1.65)
    # flat slopes, groove depth of 1.39 in section
    above = shear_poly(
        [
            (x, -14, h)
            for x, h in [
                (3.5, z(3.5, n0 + 1.39)),
                (27, z(27, n0 + 1.39)),
                (27, 19),
                (3.5, 19),
            ]
        ],
        (0, 28, 0),
    )
    v = shear_poly([point(-5, y, n0 + abs(y)) for y in (0, -5, 5)], (40 * c, 0, 40 * s))
    a = fuse([rest, body.cut(above).cut(v)]).clean()
    return a


def stone(x=-11):
    return box(x, x + 15, -34, 34, Z, Z + 0.3)


def rod(d=1.8, L=25, flat=0.4, t=0.3):
    r = d / 2.0
    n = n0 + math.sqrt(2) * r
    u = (t - n * c + flat / 2 * c) / s
    pos = V(*point(u, 0, n))
    ax = V(c, 0, s)
    cone = (r - flat / 2) / math.tan(A)
    if cone < 1e-6:
        return cq.Solid.makeCylinder(r, L, pos, ax)
    return fuse(
        [
            cq.Solid.makeCone(flat / 2, r, cone, pos, ax),
            cq.Solid.makeCylinder(r, L - cone, pos + ax.multiply(cone), ax),
        ]
    )
