"""Curved stroke skeletons turned into TrueType outlines.

A letter is drawn as centre lines ("skeletons") made of straight lines and
cubic curves. A pen then gives each skeleton a width. Every weight of a
family uses the same skeleton commands, so every weight gets the same points
in the same order and the weights interpolate into a variable font.

Coordinates: font units, y up. Points that come from inside a curve become
TrueType off-curve points; corners and ends stay on-curve. A closely sampled
curve written this way is a smooth quadratic spline.
"""
import math

K = 0.62  # handle length of a quarter curve; 0.552 is a circle, larger is squarer


def _bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def _dbez(p0, p1, p2, p3, t):
    u = 1 - t
    return (3 * u * u * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]),
            3 * u * u * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]))


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-9 else (0.0, 0.0)


def _tangent(p0, p1, p2, p3, t):
    d = _dbez(p0, p1, p2, p3, t)
    if math.hypot(*d) < 1e-6:  # handle sitting on its end point
        q = _bez(p0, p1, p2, p3, min(1.0, t + 1e-3)) if t < 0.5 else _bez(p0, p1, p2, p3, t)
        r = _bez(p0, p1, p2, p3, t) if t < 0.5 else _bez(p0, p1, p2, p3, max(0.0, t - 1e-3))
        d = (q[0] - r[0], q[1] - r[1])
    return _unit(d)


# A joining stroke runs this far past its letter's edge, under the
# neighbour's own joining stroke. Letters are drawn one by one on screen;
# two strokes that only touch at an edge each half-cover the pixels there
# and leave a faint light seam. The overlap closes it.
OVERLAP = 20


class Path:
    """A centre line. Build it with L / C / and the quarter-curve helpers."""

    def __init__(self, x, y):
        self.start = (float(x), float(y))
        self.segs = []          # ("L", p) or ("C", c1, c2, p, n)
        self.closed = False

    @property
    def cur(self):
        return self.segs[-1][-2] if self.segs and self.segs[-1][0] == "C" else (
            self.segs[-1][1] if self.segs else self.start)

    def L(self, x, y):
        self.segs.append(("L", (float(x), float(y))))
        return self

    def H(self, x):
        return self.L(x, self.cur[1])

    def V(self, y):
        return self.L(self.cur[0], y)

    def C(self, c1, c2, p, n=8):
        self.segs.append(("C", tuple(map(float, c1)), tuple(map(float, c2)),
                          (float(p[0]), float(p[1])), n))
        return self

    def hv(self, x, y, k=K, n=8):
        """Quarter curve: leaves horizontally, arrives vertically."""
        x0, y0 = self.cur
        return self.C((x0 + k * (x - x0), y0), (x, y - k * (y - y0)), (x, y), n)

    def vh(self, x, y, k=K, n=8):
        """Quarter curve: leaves vertically, arrives horizontally."""
        x0, y0 = self.cur
        return self.C((x0, y0 + k * (y - y0)), (x - k * (x - x0), y), (x, y), n)

    def to(self, x, y, d0, d1, k0=0.4, k1=0.4, n=8):
        """Curve to (x, y): leaving in direction d0, arriving in direction d1.
        Handle lengths are fractions of the chord."""
        x0, y0 = self.cur
        ch = math.hypot(x - x0, y - y0)
        a, b = _unit(d0), _unit(d1)
        return self.C((x0 + a[0] * k0 * ch, y0 + a[1] * k0 * ch),
                      (x - b[0] * k1 * ch, y - b[1] * k1 * ch), (x, y), n)

    def close(self):
        self.closed = True
        return self


# ---------------------------------------------------------------------------
# Sampling

def sample(path):
    """Points along the centre line: [x, y, tangent_in, tangent_out, kind].
    kind is "c" (corner or end, on-curve), "s" (inside a curve, off-curve)
    or "j" (a smooth joint: where the line runs on into or out of a curve
    without turning; stored off-curve like "s", see _smooth_joints).
    """
    pts = [[path.start[0], path.start[1], None, None, "c"]]
    ends = []                       # index of the point that ends each segment
    cur = path.start
    for seg in path.segs:
        if seg[0] == "L":
            p = seg[1]
            d = _unit((p[0] - cur[0], p[1] - cur[1]))
            pts[-1][3] = d
            pts.append([p[0], p[1], d, None, "c"])
            ends.append(len(pts) - 1)
            cur = p
        else:
            _, c1, c2, p, n = seg
            pts[-1][3] = _tangent(cur, c1, c2, p, 0.0)
            for i in range(1, n):
                t = i / n
                x, y = _bez(cur, c1, c2, p, t)
                d = _tangent(cur, c1, c2, p, t)
                pts.append([x, y, d, d, "s"])
            pts.append([p[0], p[1], _tangent(cur, c1, c2, p, 1.0), None, "c"])
            ends.append(len(pts) - 1)
            cur = p
    kinds = [seg[0] for seg in path.segs]
    # joints: (point index, kind of the segment before, kind of the one after)
    joints = [(ends[i], kinds[i], kinds[i + 1]) for i in range(len(kinds) - 1)]
    if path.closed:
        if math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]) < 0.01:
            last = pts.pop()
            pts[0][2] = last[2]
            joints = [(i, a, b) for i, a, b in joints if i < len(pts)]
            joints.append((0, kinds[-1], kinds[0]))
        else:
            d = _unit((pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]))
            pts[-1][3] = d
            pts[0][2] = d
            joints += [(len(pts) - 1, kinds[-1], "L"), (0, "L", kinds[0])]
    else:
        pts[0][2] = pts[0][3]
        pts[-1][3] = pts[-1][2]
    _smooth_joints(pts, joints)
    return pts


def _smooth_joints(pts, joints):
    """Where one curve runs smoothly on into the next, the joint is not a
    corner. Stored on-curve, it would make a small kink: TrueType's spline
    leaves an on-curve point toward its off-curve neighbours, which lie on
    either side of the true tangent (a round loop drawn in quarter curves
    would get four small points). Marked "j", it is stored off-curve and the
    spline runs smoothly through it. A joint between a line and a curve
    keeps its on-curve point: its kink is half as large, and the straight
    line must stay exactly straight."""
    for i, before, after in joints:
        din, dout = pts[i][2], pts[i][3]
        if din is None or dout is None or (before, after) != ("C", "C"):
            continue
        if din[0] * dout[0] + din[1] * dout[1] > 0.9995:
            pts[i][4] = "j"


def _offset_point(pt, dist, miter_limit=3.0):
    x, y, din, dout, kind = pt
    nin = (-din[1], din[0])
    nout = (-dout[1], dout[0])
    if kind == "s":
        return x + nin[0] * dist, y + nin[1] * dist
    s = (nin[0] + nout[0], nin[1] + nout[1])
    dot = 1 + nin[0] * nout[0] + nin[1] * nout[1]
    if dot < 1e-6:
        return x + nin[0] * dist, y + nin[1] * dist
    f = min(1.0 / dot, miter_limit / 2.0)
    return x + s[0] * f * dist, y + s[1] * f * dist


def _lengths(pts, closed):
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = acc[-1] or 1.0
    return [a / total for a in acc]


def _width_at(width, u):
    if callable(width):
        return width(u)
    if isinstance(width, tuple):
        return width[0] + (width[1] - width[0]) * u
    return width


def _intersect(a, b, c, d):
    """Crossing point of segments ab and cd, or None."""
    r = (b[0] - a[0], b[1] - a[1])
    s = (d[0] - c[0], d[1] - c[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
    u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
    if 1e-9 < t < 1 - 1e-9 and 1e-9 < u < 1 - 1e-9:
        return (a[0] + t * r[0], a[1] + t * r[1])
    return None


def untangle(side, closed=False, window=14):
    """Remove the small loops ("swallowtails") an offset line makes on the
    inside of a tight turn: the points of the loop collapse onto the
    crossing point. The number of points never changes, so every weight
    keeps the same point structure."""
    pts = [list(p) for p in side]
    n = len(pts)
    m = n if closed else n - 1          # number of segments
    for _ in range(4 * n):
        found = False
        for i in range(m):
            for k in range(2, window + 1):
                j = i + k
                if not closed and j >= m:
                    break
                if closed and k >= m - 1:
                    break
                a, b = pts[i % n], pts[(i + 1) % n]
                c, d = pts[j % n], pts[(j + 1) % n]
                x = _intersect(a, b, c, d)
                if x is None:
                    continue
                for q in range(i + 1, j + 1):
                    pts[q % n][0], pts[q % n][1] = x
                found = True
                break
            if found:
                break
        if not found:
            break
    return [tuple(p) for p in pts]


def stroke(path, width):
    """Outline of an open centre line with flat (butt) ends.

    width: a number, a (start, end) pair, or a function of u in [0, 1]
    (position along the line)."""
    pts = sample(path)
    us = _lengths(pts, False)
    left, right = [], []
    for pt, u in zip(pts, us):
        hw = _width_at(width, u) / 2
        on = pt[4] == "c"
        lx, ly = _offset_point(pt, hw)
        rx, ry = _offset_point(pt, -hw)
        left.append((lx, ly, on))
        right.append((rx, ry, on))
    contour = untangle(left) + untangle(right)[::-1]
    return [orient(contour, clockwise=True)]


def ring(path, width):
    """Outline of a closed centre line: an outer and an inner contour."""
    path.closed = True
    pts = sample(path)
    us = _lengths(pts + [pts[0]], True)
    a, b = [], []
    for pt, u in zip(pts, us):
        hw = _width_at(width, u) / 2
        on = pt[4] == "c"
        ax, ay = _offset_point(pt, hw)
        bx, by = _offset_point(pt, -hw)
        a.append((ax, ay, on))
        b.append((bx, by, on))
    a, b = untangle(a, closed=True), untangle(b, closed=True)
    outer, inner = (a, b) if abs(signed_area(a)) > abs(signed_area(b)) else (b, a)
    return [orient(outer, clockwise=True), orient(inner, clockwise=False)]


def band(path, d_left, d_right):
    """Outline of the strip between two offsets of an open centre line
    (d_left > d_right; 0 is the centre line). stroke(path, w) is
    band(path, w / 2, -w / 2)."""
    pts = sample(path)
    left = [(*_offset_point(pt, d_left), pt[4] == "c") for pt in pts]
    right = [(*_offset_point(pt, d_right), pt[4] == "c") for pt in pts]
    return [orient(untangle(left) + untangle(right)[::-1], clockwise=True)]


def ring_band(path, d1, d2):
    """Like ring(), between offsets d1 and d2 of a closed centre line."""
    path.closed = True
    pts = sample(path)
    a = untangle([(*_offset_point(pt, d1), pt[4] == "c") for pt in pts], closed=True)
    b = untangle([(*_offset_point(pt, d2), pt[4] == "c") for pt in pts], closed=True)
    outer, inner = (a, b) if abs(signed_area(a)) > abs(signed_area(b)) else (b, a)
    return [orient(outer, clockwise=True), orient(inner, clockwise=False)]


def rounded(path, r, n=6, sharp=()):
    """A copy of the path with every corner between two straight segments
    replaced by a quarter-round curve of radius r (smaller where a segment
    is too short to take it). Curves already in the path are kept, and so
    are corners at the points in `sharp` (where another stroke joins)."""
    pts = [path.start] + [seg[-2] if seg[0] == "C" else seg[1] for seg in path.segs]
    out = Path(*path.start)
    segs = path.segs
    for i, seg in enumerate(segs):
        if seg[0] == "C":
            out.segs.append(seg)
            continue
        a, b = pts[i], pts[i + 1]
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        if nxt is None or nxt[0] != "L":
            out.L(*b)
            continue
        c = nxt[1]
        u = _unit((b[0] - a[0], b[1] - a[1]))
        v = _unit((c[0] - b[0], c[1] - b[1]))
        if abs(u[0] * v[1] - u[1] * v[0]) < 1e-6:     # straight on: no corner
            out.L(*b)
            continue
        if any(math.hypot(b[0] - q[0], b[1] - q[1]) < 1.0 for q in sharp):
            out.L(*b)
            continue
        la = math.hypot(b[0] - a[0], b[1] - a[1])
        lb = math.hypot(c[0] - b[0], c[1] - b[1])
        # a segment shared by two corners gives each at most half of it
        # (never the whole segment: every weight must keep the same points)
        rr = min(r, (0.48 if i > 0 else 0.95) * la, (0.48 if i + 2 < len(segs) else 0.95) * lb)
        p0 = (b[0] - u[0] * rr, b[1] - u[1] * rr)
        p1 = (b[0] + v[0] * rr, b[1] + v[1] * rr)
        out.L(*p0)
        k = 0.56 * rr
        out.C((p0[0] + u[0] * k, p0[1] + u[1] * k), (p1[0] - v[0] * k, p1[1] - v[1] * k), p1, n)
        # the next segment now starts at p1
        pts[i + 1] = p1
    out.closed = path.closed
    return out


def blob(path):
    """A filled closed shape (no stroke): the path itself is the outline."""
    path.closed = True
    pts = sample(path)
    return [orient([(p[0], p[1], p[4] == "c") for p in pts], clockwise=True)]


# ---------------------------------------------------------------------------
# Contour utilities. Contours are lists of (x, y, on_curve).

def signed_area(c):
    s = 0.0
    for i in range(len(c)):
        x0, y0 = c[i][0], c[i][1]
        x1, y1 = c[(i + 1) % len(c)][0], c[(i + 1) % len(c)][1]
        s += x0 * y1 - x1 * y0
    return s / 2


def orient(c, clockwise=True):
    a = signed_area(c)
    if (a > 0) == clockwise:   # positive area is counter-clockwise (y up)
        return c[::-1]
    return c


def bbox(contours):
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    if not xs:
        return (0, 0, 0, 0)
    return (min(xs), min(ys), max(xs), max(ys))


def translate(contours, dx, dy=0.0):
    return [[(p[0] + dx, p[1] + dy, p[2]) for p in c] for c in contours]


def soft_square(cx, cy, size, roundness=1.0):
    """A dot: a square with fully soft corners (quadratic, control at the
    corner). roundness 0 gives a plain square, 1 the softest square."""
    a = size / 2
    if roundness <= 0:
        pts = [(cx - a, cy - a, True), (cx - a, cy + a, True),
               (cx + a, cy + a, True), (cx + a, cy - a, True)]
        return orient(pts, clockwise=True)
    r = a * roundness
    pts = []
    for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
        # entering this corner along one side, leaving along the next
        if sx == sy:
            p_in = (cx + sx * (a - r), cy + sy * a)
            p_out = (cx + sx * a, cy + sy * (a - r))
        else:
            p_in = (cx + sx * a, cy + sy * (a - r))
            p_out = (cx + sx * (a - r), cy + sy * a)
        pts.append((p_in[0], p_in[1], True))
        pts.append((cx + sx * a, cy + sy * a, False))
        pts.append((p_out[0], p_out[1], True))
    # drop duplicate on-curve points when r == a (mid-side points meet)
    out = []
    for p in pts:
        if out and abs(out[-1][0] - p[0]) < 1e-6 and abs(out[-1][1] - p[1]) < 1e-6:
            continue
        out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return orient(out, clockwise=True)


def ink_top(contours, x):
    """Highest ink on the vertical line through x (the outline polygons,
    off-curve points included), or None where there is no ink."""
    hi = None
    for c in contours:
        n = len(c)
        for i in range(n):
            x0, y0 = c[i][0], c[i][1]
            x1, y1 = c[(i + 1) % n][0], c[(i + 1) % n][1]
            if x0 == x1 or (x0 - x) * (x1 - x) > 0:
                continue
            y = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            hi = y if hi is None else max(hi, y)
    return hi


def seat_above(contours, x, d, gap, round_bottom=True, n=16):
    """Bottom y for a shape d wide, centred on x, that stays `gap` units
    above the ink under it all along its width: a circle (round_bottom) or
    a flat-bottomed shape. Used to set the ring of ګ on its sloping top
    stroke."""
    r = d / 2
    best = None
    for i in range(n + 1):
        dx = -r + d * i / n
        top = ink_top(contours, x + dx)
        if top is None:
            continue
        lift = r - math.sqrt(max(0.0, r * r - dx * dx)) if round_bottom else 0.0
        y = top + gap - lift
        best = y if best is None else max(best, y)
    return best
