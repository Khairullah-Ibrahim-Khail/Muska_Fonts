"""Quality checks on drawn glyphs, used by the tests and while designing.

A contour that crosses itself means a stroke folded over (a curve tighter
than half the stroke width): browsers then fill counters or leave seams.
"""


def _segments(contour):
    pts = [(p[0], p[1]) for p in contour]
    return [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]


def _cross(a, b, c, d):
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return (v > 1e-9) - (v < -1e-9)
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def self_crossings(contour):
    """Number of proper crossings between non-adjacent edges of the control
    polygon. A smooth contour drawn from a clean offset has none."""
    segs = _segments(contour)
    n = len(segs)
    hits = 0
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _cross(segs[i][0], segs[i][1], segs[j][0], segs[j][1]):
                hits += 1
    return hits


def folded_glyphs(glyphs):
    """[(glyph name, contour index, crossings)] for every folded contour."""
    out = []
    for g in glyphs:
        for i, c in enumerate(g.contours):
            k = self_crossings(c)
            if k:
                out.append((g.name, i, k))
    return out


# --------------------------------------------------------------------------
# Real outline geometry (TrueType quadratic splines)

def _expand(contour):
    """Insert the implied on-curve points between two off-curve points."""
    out = []
    n = len(contour)
    for i in range(n):
        p, q = contour[i], contour[(i + 1) % n]
        out.append(p)
        if not p[2] and not q[2]:
            out.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, True))
    return out


def outline_points(contour, spacing=8.0):
    """Points along the real outline, about `spacing` units apart."""
    import math
    pts = _expand(contour)
    if not any(p[2] for p in pts):
        return [(p[0], p[1]) for p in pts]
    k = next(i for i, p in enumerate(pts) if p[2])
    pts = pts[k:] + pts[:k]
    out = []
    n = len(pts)
    i = 0
    while i < n:
        a = pts[i]
        b = pts[(i + 1) % n]
        if b[2]:                      # straight line
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            m = max(1, int(L / spacing))
            for s in range(m):
                t = s / m
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            i += 1
        else:                         # quadratic a, b (off), c
            c = pts[(i + 2) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1]) + math.hypot(c[0] - b[0], c[1] - b[1])
            m = max(2, int(L / spacing))
            for s in range(m):
                t = s / m
                u = 1 - t
                out.append((u * u * a[0] + 2 * u * t * b[0] + t * t * c[0],
                            u * u * a[1] + 2 * u * t * b[1] + t * t * c[1]))
            i += 2
    return out


def to_path(contours, dx=0.0, dy=0.0):
    """A skia-pathops Path of TrueType contours, moved by (dx, dy)."""
    import pathops
    path = pathops.Path()
    pen = path.getPen()
    for c in contours:
        pts = [((p[0] + dx), (p[1] + dy), p[2]) for p in c]
        if not any(p[2] for p in pts):
            # a contour of off-curve points only (a smooth loop): start it at
            # the implied on-curve point between its last and first points,
            # so every path library reads it the same way
            a, b = pts[-1], pts[0]
            pts = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, True)] + pts
        k = next(i for i, p in enumerate(pts) if p[2])
        pts = pts[k:] + pts[:k]
        pen.moveTo(pts[0][:2])
        off = []
        for p in pts[1:] + [pts[0]]:
            if p[2]:
                if off:
                    pen.qCurveTo(*[q[:2] for q in off], p[:2])
                    off = []
                else:
                    pen.lineTo(p[:2])
            else:
                off.append(p)
        pen.closePath()
    return path


def overlap_area(contours_a, contours_b, da=(0, 0), db=(0, 0)):
    """Area of ink shared by two sets of contours (each with nonzero fill)."""
    import pathops
    if not contours_a or not contours_b:
        return 0.0
    a = to_path(contours_a, *da)
    b = to_path(contours_b, *db)
    r = pathops.op(a, b, pathops.PathOp.INTERSECTION,
                   fix_winding=True, keep_starting_points=False)
    return abs(r.area)


class Ink:
    """Sampled outline of a set of contours, for fast distance queries."""

    def __init__(self, contours, dx=0.0, dy=0.0):
        import numpy as np
        from scipy.spatial import cKDTree
        pts = [pt for c in contours for pt in outline_points(c)]
        self.contours = contours
        self.offset = (dx, dy)
        self.pts = np.array(pts, dtype=float).reshape(-1, 2) + np.array([dx, dy])
        self.tree = cKDTree(self.pts) if len(self.pts) else None
        if len(self.pts):
            self.box = (self.pts[:, 0].min(), self.pts[:, 1].min(),
                        self.pts[:, 0].max(), self.pts[:, 1].max())
        else:
            self.box = None

    def moved(self, dx, dy):
        """The same ink moved by (dx, dy) (a cheap copy for queries)."""
        import numpy as np
        from scipy.spatial import cKDTree
        out = Ink.__new__(Ink)
        out.contours = self.contours
        out.offset = (self.offset[0] + dx, self.offset[1] + dy)
        out.pts = self.pts + np.array([dx, dy])
        out.tree = cKDTree(out.pts) if len(out.pts) else None
        out.box = None if self.box is None else (self.box[0] + dx, self.box[1] + dy,
                                                 self.box[2] + dx, self.box[3] + dy)
        return out

    def inside(self, x, y):
        """True if (x, y) is within the bounding box of this ink."""
        b = self.box
        return b is not None and b[0] <= x <= b[2] and b[1] <= y <= b[3]

    def distance(self, other, limit=1e9):
        """Smallest distance between the two outlines (0 if they cross)."""
        if self.tree is None or other.tree is None:
            return float("inf")
        a, b = self.box, other.box
        gx = max(a[0] - b[2], b[0] - a[2], 0)
        gy = max(a[1] - b[3], b[1] - a[3], 0)
        if (gx * gx + gy * gy) ** 0.5 > limit:
            return float("inf")
        d, _ = other.tree.query(self.pts, k=1, distance_upper_bound=limit)
        return float(d.min())
