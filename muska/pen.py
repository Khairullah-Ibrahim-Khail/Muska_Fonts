"""A contrast pen: strokes whose width follows their direction.

The pen is held so that a horizontal stroke is at its widest (`thick`) and
a vertical stroke at its thinnest (`thin`); every other direction lies in
between. Curves therefore swell and thin as they turn, the way a broad pen
draws them. An open end can also taper: over its last stretch the stroke
narrows to a fine tip.

The outlines keep a fixed point structure (the same points, in the same
order, for every width), so the weights of a family interpolate.
"""
import math

from . import curves as cv


SOFT = 0.12


def soft_abs(x):
    """|x| for x in [-1, 1], with its sharp bottom at 0 rounded off. With
    plain |x| the width would turn sharply where a curve runs exactly
    vertical, and every round counter would get a small point there."""
    e = SOFT
    return (math.sqrt(x * x + e * e) - e) / (math.sqrt(1 + e * e) - e)


def width(thick, thin, d):
    """Width of the pen moving in unit direction d."""
    return thin + (thick - thin) * soft_abs(d[0])


def _ease(u):
    """Taper profile from the tip (u = 0) to full width (u = 1)."""
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 2


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _corner(x, y, din, dout, off_in, off_out, limit):
    """Offset point at a corner: where the offset line of the incoming side
    (at off_in) meets the offset line of the outgoing side (at off_out)."""
    nin = (-din[1], din[0])
    nout = (-dout[1], dout[0])
    a = (x + nin[0] * off_in, y + nin[1] * off_in)
    b = (x + nout[0] * off_out, y + nout[1] * off_out)
    den = _cross(din, dout)
    if abs(den) < 1e-6:
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    s = _cross((b[0] - a[0], b[1] - a[1]), dout) / den
    px, py = a[0] + din[0] * s, a[1] + din[1] * s
    far = math.hypot(px - x, py - y)
    if far > limit:                      # a very sharp turn: cut the miter
        k = limit / far
        px, py = x + (px - x) * k, y + (py - y) * k
    return px, py


def _sides(pts, widths_in, widths_out):
    left, right = [], []
    for pt, wi, wo in zip(pts, widths_in, widths_out):
        x, y, din, dout, kind = pt
        on = kind == "c"
        if kind == "s" or abs(_cross(din, dout)) < 1e-6 and din[0] * dout[0] + din[1] * dout[1] > 0:
            n = (-din[1], din[0])
            left.append((x + n[0] * wi / 2, y + n[1] * wi / 2, on))
            right.append((x - n[0] * wi / 2, y - n[1] * wi / 2, on))
        else:
            limit = 0.9 * max(wi, wo)      # a sharp turn ends in a short point
            left.append((*_corner(x, y, din, dout, wi / 2, wo / 2, limit), on))
            right.append((*_corner(x, y, din, dout, -wi / 2, -wo / 2, limit), on))
    return left, right


def _arc(pts, closed=False):
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = acc[-1]
    if closed:
        total += math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
    return acc, total


TAPER_STEPS = 6     # inner points on a straight tapering end: the same in every weight


def _taper_points(pts, L):
    """A straight segment is sampled only at its two ends, so a taper along
    it could not ease out: the whole line would be drawn at the tip's width.
    Give each straight end segment TAPER_STEPS inner points over the taper
    length, so the width can grow from the tip to full width there.
    The points are added at both ends of every stroke, tapering or not: a
    glyph keeps the same points in every weight even where one weight
    tapers an end that another weight joins (variable-font masters must
    match point for point)."""
    out = [list(q) for q in pts]
    if len(out) < 2:
        return out
    straight = [out[1][4] in ("c", "j"), out[-2][4] in ("c", "j")]   # a segment end: a line
    if straight[0]:
        (x0, y0), (x1, y1) = out[0][:2], out[1][:2]
        reach = min(L, 0.45 * math.hypot(x1 - x0, y1 - y0))
        d = out[0][3]
        inner = [[x0 + d[0] * reach * k / TAPER_STEPS, y0 + d[1] * reach * k / TAPER_STEPS, d, d, "s"]
                 for k in range(1, TAPER_STEPS + 1)]
        out = out[:1] + inner + out[1:]
    if straight[1]:
        (x0, y0), (x1, y1) = out[-1][:2], out[-2][:2]
        if straight[0] and len(pts) == 2:          # one line: measure it whole
            x1, y1 = pts[0][:2]
        reach = min(L, 0.45 * math.hypot(x1 - x0, y1 - y0))
        d = out[-1][2]
        inner = [[x0 - d[0] * reach * k / TAPER_STEPS, y0 - d[1] * reach * k / TAPER_STEPS, d, d, "s"]
                 for k in range(TAPER_STEPS, 0, -1)]
        out = out[:-1] + inner + out[-1:]
    return out


def _base(thick, s, total):
    """The stroke's nominal width at arc length s (a number, a (start, end)
    pair or a function of the position 0..1, as in curves.stroke)."""
    return cv._width_at(thick, s / total if total else 0.0)


def stroke(path, thick, thin_of, taper=(False, False), taper_len=0.0, tip=0.2):
    """Outline of an open centre line drawn with the contrast pen.

    thick: the stroke's nominal (horizontal) width, a number or as in
    curves.stroke; thin_of(thick) gives the matching vertical width.
    taper: (start, end), which ends narrow over taper_len units (never more
    than 45 % of the stroke) to a tip of `tip` times the width; a vertical
    end narrows less."""
    pts = cv.sample(path)
    acc, total = _arc(pts)
    L = min(taper_len, 0.45 * total)
    if taper_len > 0:
        pts = _taper_points(pts, taper_len)
        acc, total = _arc(pts)
    # a vertical end narrows only a little: fine strokes must not turn
    # into needles
    tips = [tip + (1 - tip) * 0.75 * abs(d[1]) for d in (pts[0][3], pts[-1][2])]
    wi, wo = [], []
    for pt, s in zip(pts, acc):
        b = _base(thick, s, total)
        t = thin_of(b)
        m = 1.0
        if L > 0 and taper[0]:
            m = min(m, tips[0] + (1 - tips[0]) * _ease(s / L))
        if L > 0 and taper[1]:
            m = min(m, tips[1] + (1 - tips[1]) * _ease((total - s) / L))
        wi.append(width(b, t, pt[2]) * m)
        wo.append(width(b, t, pt[3]) * m)
    left, right = _sides(pts, wi, wo)
    contour = cv.untangle(left) + cv.untangle(right)[::-1]
    return [cv.orient(contour, clockwise=True)]


def ring(path, thick, thin_of):
    """Outline of a closed centre line drawn with the contrast pen: an outer
    and an inner contour."""
    path.closed = True
    pts = cv.sample(path)
    acc, total = _arc(pts, closed=True)
    wi, wo = [], []
    for pt, s in zip(pts, acc):
        b = _base(thick, s, total)
        t = thin_of(b)
        wi.append(width(b, t, pt[2]))
        wo.append(width(b, t, pt[3]))
    a, b = _sides(pts, wi, wo)
    a, b = cv.untangle(a, closed=True), cv.untangle(b, closed=True)
    outer, inner = (a, b) if abs(cv.signed_area(a)) > abs(cv.signed_area(b)) else (b, a)
    return [cv.orient(outer, clockwise=True), cv.orient(inner, clockwise=False)]


def diamond(cx, cy, size):
    """A dot: a square standing on its corner, `size` from corner to corner."""
    a = size / 2
    pts = [(cx, cy - a, True), (cx - a, cy, True), (cx, cy + a, True), (cx + a, cy, True)]
    return cv.orient(pts, clockwise=True)
