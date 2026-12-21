"""25 mm version of the V36 diamond wire cutting guide."""

import math
from fixture import cyl, box, rr, shear_poly, cut, fuse

C = {"length": 25.0, "short_side_allowance": 0.10}
apex = 4
rod_z = apex + math.sqrt(2)
top = 5.6


def vee(a, b, y):
    return shear_poly(
        [(a, y, apex), (a, y - 4, apex + 4), (a, y + 4, apex + 4)], (b - a, 0, 0)
    )


def slot_centre(w=1.0):
    return C["length"] + C["short_side_allowance"] + w / 2


def number25(x, y):
    # Digital 25 read along X.
    bits = []
    for n, dx in [(2, 0), (5, 4.5)]:
        k = x + dx
        bars = [
            (-1.6, 1.6, 1.55, 2.45),
            (-1.6, 1.6, -2.45, -1.55),
            (0.7, 1.6, -0.2, 2.45),
            (-1.6, -0.7, -2.45, 0.2),
        ]
        bars += [(-1.6, 1.6, -0.45, 0.45)]
        if n == 5:
            bars = [(-b, -a, c, d) for a, b, c, d in bars]
        bits.append(
            fuse([box(k + a, k + b, y + c, y + d, 5.1, 5.7) for a, b, c, d in bars])
        )
    return bits


def cutter(w):
    center = slot_centre(w)
    # Place the near slot wall beyond nominal finished length for both wire widths.
    block = rr(-4, 65, -13, 13, 0, top, 2.3)
    fences = [
        rr(center - 4.1, center + 4.1, y - 1.6, y + 1.6, 5.3, 10.6, 1)
        for y in [-9.5, 9.5]
    ]
    stops = [rr(-3.8, 0, -3.2, 3.2, 5.2, 7.8, 0.7), rr(37, 40, -10, -5, 5.2, 7.6, 0.7)]
    body = fuse([block, *fences, *stops])
    window = fuse(
        [
            box(center - w / 2, center + w / 2, -14, 14, 1.6, 11),
            box(center - 1.65, center + 1.65, -7.65, 7.65, 1.6, 11),
            shear_poly(
                [(center - 2, -14, 11.4), (center + 2, -14, 11.4), (center, -14, 9.4)],
                (0, 28, 0),
            ),
        ]
    )
    holes = [vee(0, 66, 0), vee(40, 66, -7.5), window]
    # Finger access to remove the finished test piece from the check groove.
    holes.append(rr(49, 56, -14, -4.3, 2.5, 6, 1.35))
    # Recessed elastic passes below, no rocking on a flat bench.
    for x in [8.5, 37]:
        holes.append(
            fuse(
                [
                    shear_poly(
                        [(x - 3.4, -14, -0.2), (x, -14, 3.2), (x + 3.4, -14, -0.2)],
                        (0, 28, 0),
                    ),
                    *[
                        box(x - 2.35, x + 2.35, y - 1.6, y + 1.6, -0.2, 6)
                        for y in [-12.5, 12.5]
                    ],
                ]
            )
        )
    holes.extend(number25(46, 7))
    for i in range(1 if w == 1 else 2):
        holes.append(cyl(58 + 3 * i, 7, 4.6, 6, 1.95))
    # Direction of the pointed end of the stock
    holes.append(
        shear_poly(
            [
                (x, y, 5.05)
                for x, y in [
                    (12, 7),
                    (15.5, 9.4),
                    (15.5, 7.65),
                    (17.5, 7.65),
                    (17.5, 6.35),
                    (15.5, 6.35),
                    (15.5, 4.6),
                ]
            ],
            (0, 0, 0.8),
        )
    )
    return cut(body, holes)
