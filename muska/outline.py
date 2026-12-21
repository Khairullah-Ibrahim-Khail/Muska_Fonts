"""Boolean operations on outlines (skia-pathops), for families that merge
their strokes into one shape before drawing it (Muska Inline).

Contours here are lists of (x, y, on_curve) TrueType points, like the rest
of the code. Results come back with TrueType direction: outer contours
clockwise, holes counter-clockwise.
"""
import pathops
from fontTools.cu2qu import curve_to_quadratic

from .checks import to_path

_OP = dict(fix_winding=True, keep_starting_points=False)


def skia(contours):
    return to_path(contours)


def union(paths):
    out = pathops.Path()
    for p in paths:
        out = pathops.op(out, p, pathops.PathOp.UNION, **_OP)
    return out


def intersect(a, b):
    return pathops.op(a, b, pathops.PathOp.INTERSECTION, **_OP)


def subtract(a, b):
    return pathops.op(a, b, pathops.PathOp.DIFFERENCE, **_OP)


def edge_band(path, width):
    """The ink within `width` of the outline of `path`, inside it."""
    s = pathops.Path()
    s.addPath(path)
    s.stroke(2 * width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 4)
    s.convertConicsToQuads()
    return intersect(path, s)


def erode(path, d):
    """`path` shrunk by d on every side."""
    s = pathops.Path()
    s.addPath(path)
    s.stroke(2 * d, pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    s.convertConicsToQuads()
    return subtract(path, s)


def contours(path):
    """A skia path as TrueType contours, with TrueType direction."""
    path = pathops.simplify(path, fix_winding=True, keep_starting_points=False)
    path.convertConicsToQuads()
    out, cur, start = [], [], None
    for verb, pts in path.segments:
        if verb == "moveTo":
            cur, start = [(pts[0][0], pts[0][1], True)], pts[0]
        elif verb == "lineTo":
            cur.append((pts[0][0], pts[0][1], True))
        elif verb == "qCurveTo":
            cur += [(x, y, False) for x, y in pts[:-1]]
            if pts[-1] is not None:
                cur.append((pts[-1][0], pts[-1][1], True))
        elif verb == "curveTo":
            p0 = cur[-1][:2]
            q = curve_to_quadratic([p0] + list(pts), 0.5)
            cur += [(x, y, False) for x, y in q[1:-1]] + [(q[-1][0], q[-1][1], True)]
        elif verb in ("closePath", "endPath"):
            if len(cur) > 1 and cur[-1][2] and abs(cur[-1][0] - start[0]) < 1e-6 \
                    and abs(cur[-1][1] - start[1]) < 1e-6:
                cur.pop()
            if len(cur) >= 3:
                out.append(cur)
            cur = []
    # skia gives outer contours counter-clockwise; TrueType wants clockwise
    return [c[::-1] for c in out] if not path.clockwise else out
