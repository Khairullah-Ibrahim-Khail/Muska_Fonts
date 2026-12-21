"""Turn centre-line skeletons into outlines.

Every glyph is drawn as strokes along a skeleton. A stroke around a polyline
becomes one closed contour with mitred joins, so right-angle turns give clean
square corners.

Points are (x, y, tag) while outlines are being built. The tag is "e" for a
corner on a joining edge (where a letter meets its neighbour; it must stay
square in every style) and "n" for every other corner. Finished contours are
lists of (x, y, on_curve).

Everything here is linear in the stroke width, so each weight of a family
produces the same points in the same order: the masters stay compatible for
variable-font interpolation.
"""
import math


def _unit(dx, dy):
    length = math.hypot(dx, dy)
    if length == 0:
        raise ValueError("zero-length segment in skeleton")
    return dx / length, dy / length


def _intersect(a1, d1, a2, d2):
    """Intersection of lines a1 + t*d1 and a2 + s*d2, or None if parallel."""
    cross = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(cross) < 1e-9:
        return None
    t = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / cross
    return a1[0] + t * d1[0], a1[1] + t * d1[1]


def _corner(p, n1, w1, d1, n2, w2, d2, side, limit):
    """Offset corner at vertex p between two segments (side = +1 left, -1 right)."""
    a1 = (p[0] + side * n1[0] * w1, p[1] + side * n1[1] * w1)
    a2 = (p[0] + side * n2[0] * w2, p[1] + side * n2[1] * w2)
    q = _intersect(a1, d1, a2, d2)
    if q is None:  # collinear: keep the point on the second segment's edge
        return a2
    if math.hypot(q[0] - p[0], q[1] - p[1]) > limit:
        raise ValueError("joint too sharp for a mitre at %r" % (p,))
    return q


def signed_area(contour):
    """Shoelace area; positive means counter-clockwise (y up)."""
    a = 0.0
    n = len(contour)
    for i in range(n):
        x0, y0 = contour[i][0], contour[i][1]
        x1, y1 = contour[(i + 1) % n][0], contour[(i + 1) % n][1]
        a += x0 * y1 - x1 * y0
    return a / 2


def orient(contour, clockwise):
    """TrueType fills clockwise outer contours; holes run counter-clockwise."""
    is_cw = signed_area(contour) < 0
    return contour if is_cw == clockwise else contour[::-1]


def _cap(cap, half):
    """Length a stroke end extends past its last point."""
    if cap == "sq":
        return half
    if cap in ("bt", "edge"):
        return 0.0
    return float(cap)


def stroke(points, width, caps=("sq", "sq"), widths=None):
    """Open polyline -> one clockwise contour of (x, y, tag).

    caps: "sq" square cap (extends half the nominal width), "bt" butt cap,
    "edge" butt cap on a joining edge, or a number of font units (negative
    pulls the end back; used for stencil gaps).
    widths: optional width per segment (for contrast styles); the nominal
    width still sets square-cap length so heights do not change.
    """
    pts = [(float(p[0]), float(p[1])) for p in points]
    nseg = len(pts) - 1
    ws = [w / 2 for w in widths] if widths else [width / 2] * nseg
    dirs = [_unit(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    norms = [(-d[1], d[0]) for d in dirs]
    limit = 6 * max(ws)
    t0 = "e" if caps[0] == "edge" else "n"
    t1 = "e" if caps[1] == "edge" else "n"

    e0 = _cap(caps[0], width / 2)
    sx, sy = pts[0][0] - dirs[0][0] * e0, pts[0][1] - dirs[0][1] * e0
    left = [(sx + norms[0][0] * ws[0], sy + norms[0][1] * ws[0], t0)]
    right = [(sx - norms[0][0] * ws[0], sy - norms[0][1] * ws[0], t0)]
    for i in range(1, nseg):
        for side, out in ((1, left), (-1, right)):
            q = _corner(pts[i], norms[i - 1], ws[i - 1], dirs[i - 1],
                        norms[i], ws[i], dirs[i], side, limit)
            out.append((q[0], q[1], "n"))
    e1 = _cap(caps[1], width / 2)
    ex, ey = pts[-1][0] + dirs[-1][0] * e1, pts[-1][1] + dirs[-1][1] * e1
    left.append((ex + norms[-1][0] * ws[-1], ey + norms[-1][1] * ws[-1], t1))
    right.append((ex - norms[-1][0] * ws[-1], ey - norms[-1][1] * ws[-1], t1))
    return orient(left + right[::-1], clockwise=True)


def closed_stroke(points, width, widths=None):
    """Closed polyline (a loop) -> [outer contour, inner contour] of (x, y, tag)."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    n = len(pts)
    ws = [w / 2 for w in widths] if widths else [width / 2] * n
    dirs = [_unit(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1])
            for i in range(n)]
    norms = [(-d[1], d[0]) for d in dirs]
    limit = 6 * max(ws)
    a, b = [], []
    for i in range(n):
        for side, out in ((1, a), (-1, b)):
            q = _corner(pts[i], norms[i - 1], ws[i - 1], dirs[i - 1],
                        norms[i], ws[i], dirs[i], side, limit)
            out.append((q[0], q[1], "n"))
    outer, inner = (a, b) if abs(signed_area(a)) > abs(signed_area(b)) else (b, a)
    return [orient(outer, clockwise=True), orient(inner, clockwise=False)]


def rect(x0, y0, x1, y1, tag="n"):
    return orient([(x0, y0, tag), (x0, y1, tag), (x1, y1, tag), (x1, y0, tag)], clockwise=True)


def polygon(points):
    return orient([(float(p[0]), float(p[1]), "n") for p in points], clockwise=True)


def treat_corners(contour, size, kind):
    """Round ("round") or bevel ("chamfer") every "n" corner by `size` units.

    A rounded corner becomes on-curve, off-curve (at the old corner), on-curve:
    a quadratic curve. Corners tagged "e" stay square so letters still join.
    Always emits the same number of points, so weights stay compatible.
    """
    out = []
    n = len(contour)
    for i, (x, y, tag) in enumerate(contour):
        if tag == "e" or kind == "square" or size <= 0:
            out.append((x, y, True))
            continue
        px, py = contour[i - 1][0], contour[i - 1][1]
        nx, ny = contour[(i + 1) % n][0], contour[(i + 1) % n][1]
        l1, l2 = math.hypot(px - x, py - y), math.hypot(nx - x, ny - y)
        r = min(size, 0.49 * l1, 0.49 * l2)
        if l1 < 1e-6 or l2 < 1e-6:
            r = 0.0
        a = (x + (px - x) * r / l1, y + (py - y) * r / l1) if r else (x, y)
        b = (x + (nx - x) * r / l2, y + (ny - y) * r / l2) if r else (x, y)
        out.append((a[0], a[1], True))
        if kind == "round":
            out.append((x, y, False))
        out.append((b[0], b[1], True))
    return out


def plain(contour):
    """Tagged contour -> finished contour with every point on-curve."""
    return [(x, y, True) for x, y, _ in contour]


def bbox(contours):
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def translate(contours, dx, dy=0.0):
    return [[(p[0] + dx, p[1] + dy) + tuple(p[2:]) for p in c] for c in contours]


def winding(contours, x, y):
    """Non-zero winding number of point (x, y) over polygon contours."""
    w = 0
    for c in contours:
        n = len(c)
        for i in range(n):
            x0, y0 = c[i][0], c[i][1]
            x1, y1 = c[(i + 1) % n][0], c[(i + 1) % n][1]
            if y0 <= y < y1 or y1 <= y < y0:
                xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                if xi > x:
                    w += 1 if y1 > y0 else -1
    return w
