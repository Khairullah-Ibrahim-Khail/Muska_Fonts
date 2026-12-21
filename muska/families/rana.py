"""Rana (رڼا): the high-contrast family of the collection.

Rana means light. The letters follow the Naskh structure of Muska, so they
read as ordinary text, but they are drawn with a contrast pen: horizontal
strokes (the baseline, the bowls, the tails) are full and heavy, vertical
strokes (alef, the teeth, the sides of loops) are fine, and every curve
swells and thins as it turns. Free stroke ends narrow to a pointed tip and
dots are diamonds. Thin is delicate and light; Black is a poster face.

Every letter is a centre-line skeleton. Heights are OUTER edges of the
heavy (horizontal) strokes and stay the same in every weight; the stroke
grows inwards, so the weights interpolate. Arabic runs right to left: a
letter's right side meets the letter before it, its left side the letter
after it.
"""
import math

from .. import curves as cv
from .. import pen
from ..curves import Path

FAMILY = "Rana"
PASHTO = "رڼا"
MEANING = "light"
DESCRIPTION = "High contrast: heavy horizontals, fine verticals, pointed ends, diamond dots"
# (weight class, style name, master value = width of a horizontal stroke)
MASTERS = [(100, "Thin", 36), (400, "Regular", 92), (900, "Black", 150)]
INSTANCES = [(100, "Thin"), (200, "ExtraLight"), (300, "Light"), (400, "Regular"),
             (500, "Medium"), (600, "SemiBold"), (700, "Bold"), (800, "ExtraBold"),
             (900, "Black")]

# --------------------------------------------------------------------------
# Vertical metrics (outer edges, font units)
ASC = 730        # alef, lam, kaf, tah
T_INIT = 390     # tooth of an initial ب ت ن ی
T_MED = 310      # tooth of a medial ب ت ن ی
T_FIN = 330      # right tooth of a final ب
T_SEEN = 270     # teeth of س ش ښ
BEH_R = 330      # right horn of an isolated ب
TIP = 210        # left upturn of ب ک ف
NOON_R = 290     # right horn of ن
NOON_L = 250     # left upturn of ن ل س ص ق
BOWL = -250      # bottom of the ن ل س ص ق ی bowls
REH_T = 300      # top of ر
REH_B = -250     # bottom of the ر ز و tails
DAL_T = 430      # top of د
JEEM_T = 410     # top of ح
DEEP = -400      # bottom of the ح ع م deep strokes
AIN_T = 450      # top of ع
LOOP_T = 400     # top of the ف ق و loops
HEH_T = 360      # top of isolated ه
DIGIT = 640

# kerning after ر ز ژ ږ ړ و (muska/kerning.py): the next letter comes this
# close to the tail, and moves at most this share of the tail's reach
KERN_TARGET = lambda p: 1.3 * p.sb
KERN_REACH = 1.0

JV = 64          # joining stroke beyond a letter's body (each side)


def thin_of(w):
    """Width of a vertical stroke of a pen whose horizontal width is w."""
    return 0.38 * w + 12


RING = 0.8       # a loop's heavy (top and bottom) strokes, as a share of S
BASE = 1 / RING  # ring width for a loop on the baseline: heavy strokes = S,
                 # flush with the joining stroke it meets


class Params:
    def __init__(self, S):
        self.S = S
        self.h = S / 2
        self.yb = S / 2               # centre line of the baseline stroke
        self.thin = thin_of(S)        # a vertical stroke
        self.D = 0.6 * S + 92         # dot size: corner to corner
        self.gd = 0.15 * S + 20       # gap between dots
        self.gm = 0.3 * S + 40        # gap between a letter and its dots
        self.sb = 0.2 * S + 46        # side bearing of a non-joining side
        self.t = 0.45 * S + 24        # thin stroke: hamza, ring, harakat
        self.R = 0.45 * S + 66        # radius of the upturn at a bowl's left end
        self.tip = max(TIP, S + self.R + 34)  # top of that upturn (outer)
        self.taper = 0.8 * S + 70     # length of a pointed end

    def top(self, y):
        return y - self.h

    def bot(self, y):
        return y + self.h


class G:
    """A glyph being drawn: outlines plus joining edges and dot anchors.

    Strokes are kept as centre lines and outlined when the glyph is read, so
    every stroke can see the others: an end on a joining edge stays full
    width, an end inside another stroke runs on to that stroke's far edge
    when it meets it at a right angle, and every other end tapers to a
    point.
    """

    def __init__(self, p):
        self.p = p
        self._items = []          # [tag, closed, path, width]
        self._fixed = []          # (contours, tag) drawn as they are
        self._cache = None
        self.kind = "body"        # tag given to what is drawn from now on
        self.edge_l = None
        self.edge_r = None
        self.above = None         # (x, y) bottom-centre of decorations above
        self.below = None         # (x, y) top-centre of decorations below
        self.inner = None         # (x, y) centre of decorations inside a bowl
        self.hang = None          # x where the Pashto ring hangs (else below's x)
        self.taper_scale = 1.0    # shorter tips for short strokes (hyphen, ۔)
        self.mark_x = None

    @property
    def contours(self):
        return self._result()[0]

    @property
    def tags(self):
        return self._result()[1]

    def _add(self, contours):
        self._fixed.append((list(contours), self.kind))

    def stroke(self, path, w=None):
        self._items.append([self.kind, False, path, w if w is not None else self.p.S])

    def ring(self, path, w=None):
        path.closed = True
        self._items.append([self.kind, True, path, w if w is not None else self.p.S])

    def dot(self, cx, cy, size=None):
        self._add([pen.diamond(cx, cy, size or self.p.D)])

    def base(self, x0, x1):
        """A plain joining stroke on the baseline from x0 to x1."""
        self.stroke(Path(x0, self.p.yb).H(x1))

    def jl(self, x, ext=None):
        """Set the left joining edge; returns where the stroke ends: a
        little past the edge (cv.OVERLAP), under the neighbour's stroke."""
        self.edge_l = x - (ext if ext is not None else self.p.h + JV)
        return self.edge_l - cv.OVERLAP

    def jr(self, x, ext=None):
        """Set the right joining edge; returns where the stroke ends."""
        self.edge_r = x + (ext if ext is not None else self.p.h + JV)
        return self.edge_r + cv.OVERLAP

    # -- outlining ------------------------------------------------------

    def _result(self):
        key = (len(self._items), len(self._fixed), self.edge_l, self.edge_r)
        if self._cache is None or self._cache[0] != key:
            cs, ts = [], []
            for tag in ("body", "deco"):
                items = [it for it in self._items if it[0] == tag]
                if items:
                    drawn = self._draw(items)
                    cs += drawn
                    ts += [tag] * len(drawn)
            for contours, tag in self._fixed:
                cs += contours
                ts += [tag] * len(contours)
            self._cache = (key, cs, ts)
        return self._cache[1], self._cache[2]

    def _is_join(self, E, d):
        """Does an open end at E (going out along d) end a joining stroke?
        Joining strokes run cv.OVERLAP past the edge; they end square."""
        if abs(d[1]) > 1e-6:
            return False
        if d[0] < 0 and self.edge_l is not None and abs(E[0] - (self.edge_l - cv.OVERLAP)) < 0.5:
            return True
        return d[0] > 0 and self.edge_r is not None and abs(E[0] - (self.edge_r + cv.OVERLAP)) < 0.5

    def _draw(self, items):
        centres = [cv.sample(path) for _, _, path, _ in items]
        out = []
        for i, (_, closed, path, w) in enumerate(items):
            if closed:
                out += pen.ring(path, RING * w, thin_of)
                continue
            P = _copy(path)
            taper = []
            for at_start in (True, False):
                E, d = _end(path, at_start)
                if self._is_join(E, d):
                    taper.append(False)
                    continue
                m = _meeting(E, d, i, items, centres)
                if m is None:
                    taper.append(True)
                    continue
                taper.append(False)
                if m[0] is not None:
                    _set_end(P, at_start, m[0], d, m[1])
            full = w if isinstance(w, (int, float)) else self.p.S
            out += pen.stroke(P, w, thin_of, tuple(taper), self.p.taper * full / self.p.S * self.taper_scale)
        return out


def _copy(path):
    q = Path(*path.start)
    q.segs = list(path.segs)
    q.closed = path.closed
    return q


def _end(path, at_start):
    """An open end of a path: the end point and the outward direction."""
    pts = cv.sample(path)
    if at_start:
        x, y, _, dout, _ = pts[0]
        return (x, y), (-dout[0], -dout[1])
    x, y, din, _, _ = pts[-1]
    return (x, y), din


def _meeting(E, d, i, items, centres):
    """If the end E of stroke i lies inside another stroke: (X, half), X the
    point where its line crosses that stroke's centre line at a right angle
    (None if it meets it at a slant or runs on into it), half the pen's half
    width along that stroke there. None for a free end."""
    best = None
    for j, pts in enumerate(centres):
        if j == i:
            continue
        w = items[j][3]
        if not isinstance(w, (int, float)):
            w = cv._width_at(w, 0.5)
        if items[j][1]:
            w *= RING            # a ring is drawn RING times its nominal width
        segs = list(zip(pts, pts[1:] + ([pts[0]] if items[j][1] else [])))
        for a, b in segs:
            ax, ay, bx, by = a[0], a[1], b[0], b[1]
            sx, sy = bx - ax, by - ay
            L2 = sx * sx + sy * sy
            if L2 < 1e-9:
                continue
            Ls = math.sqrt(L2)
            half = pen.width(w, thin_of(w), (sx / Ls, sy / Ls)) / 2
            t = max(0.0, min(1.0, ((E[0] - ax) * sx + (E[1] - ay) * sy) / L2))
            dist = math.hypot(E[0] - ax - t * sx, E[1] - ay - t * sy)
            if dist > half + 0.5:
                continue
            den = d[0] * sy - d[1] * sx
            if abs(den) < 0.98 * Ls:
                along = None
            else:
                along = ((ax - E[0]) * sy - (ay - E[1]) * sx) / den
                if abs(along) > 2 * half:
                    continue
            if (best is None or dist < best[0] - 0.5
                    or (dist <= best[0] + 0.5 and best[1] is None and along is not None)):
                best = (dist, along, half)
    if best is None:
        return None
    if best[1] is None:
        return (None, best[2])
    along = best[1]
    return (E[0] + d[0] * along, E[1] + d[1] * along), best[2]


def _set_end(path, at_start, X, d, cap):
    """Move one end of a path to X, plus `cap` further out."""
    nx, ny = X[0] + d[0] * cap, X[1] + d[1] * cap
    if at_start:
        if path.segs and path.segs[0][0] == "L":
            path.start = (nx, ny)
    elif path.segs and path.segs[-1][0] == "L":
        path.segs[-1] = ("L", (nx, ny))


def oval(cx, cy, rx, ry, k=cv.K, n=6):
    """Closed centre line of an oval, starting at its right side."""
    return (Path(cx + rx, cy).vh(cx, cy + ry, k, n).hv(cx - rx, cy, k, n)
            .vh(cx, cy - ry, k, n).hv(cx + rx, cy, k, n))


def funnel(at, yt, ytip, rc):
    """Closed centre line of a flat-topped funnel: top edge at yt from -at
    to at, sides running down to a rounded tip at (0, ytip)."""
    side = (-at * 0.62, ytip - yt)          # right side, going down and in
    P = Path(-at + rc, yt).H(at - rc)
    P.to(at - 0.15 * rc, yt - rc, (1, 0), side, 0.5, 0.4, n=4)
    P.to(0, ytip, side, (-1, 0), 0.55, 0.45, n=6)
    up = (side[0], -side[1])                 # left side, going up and out
    P.to(-at + 0.15 * rc, yt - rc, (-1, 0), up, 0.45, 0.55, n=6)
    P.to(-at + rc, yt, up, (1, 0), 0.4, 0.5, n=4)
    return P


# --------------------------------------------------------------------------
# Decorations

def group_size(p, kind):
    D, g = p.D, p.gd
    if kind == 1:
        return D, D
    if kind == 2:
        return 2 * D + g, D
    if kind == "2v":
        return D, 2 * D + g
    if kind == 3:
        return 2 * D + g, 2 * D + g
    if kind == "ring":
        return ring_d(p), ring_d(p)
    if kind == "hamza":
        return 0.9 * hamza_h(p), hamza_h(p)
    if kind == "madda":
        return 230, 2 * p.t + 50
    raise ValueError(kind)


def dots(g, n, x, y, where, scale=1.0):
    p = g.p
    D = p.D * scale
    s = D + p.gd * scale
    up = where == "above"

    def put(cx, row):
        y0 = y + row * s if up else y - row * s
        g.dot(cx, y0 + D / 2 if up else y0 - D / 2, D)

    if n == 1:
        put(x, 0)
    elif n == 2:
        put(x - s / 2, 0)
        put(x + s / 2, 0)
    elif n == "2v":
        put(x, 0)
        put(x, 1)
    elif n == 3:
        put(x - s / 2, 0)
        put(x + s / 2, 0)
        put(x, 1)
    else:
        raise ValueError(n)


def best_inner_place(g, kind, scale=1.0, reach=(220, 170), step=10):
    """Centre for dots inside a bowl (ج چ): of all places near the nominal
    anchor, the one with the most room around the dots; among places with
    enough room (the usual dot gap), the one nearest the anchor."""
    from .. import checks
    p = g.p
    x0, y0 = g.inner
    body = checks.Ink([c for c, t in zip(g.contours, g.tags) if t == "body"])
    w, h = group_size(p, kind)
    probe = G(p)
    dots(probe, kind, 0, h * scale / 2, "below", scale)
    group = checks.Ink(probe.contours)
    enough = p.gm
    best, best_score = (x0, y0), None
    for i in range(-reach[0], reach[0] + 1, step):
        for j in range(-reach[1], reach[1] + 1, step):
            cx, cy = x0 + i, y0 + j
            if not body.inside(cx, cy):
                continue
            d = body.distance(group.moved(cx, cy), enough + 1)
            score = (min(d, enough), -(i * i + j * j))
            if best_score is None or score > best_score:
                best, best_score = (cx, cy), score
    return best, best_score[0] if best_score else 0.0


def ring_d(p):
    """Outer size of the Pashto ring: larger than a dot. With ring_w its
    counter is 100-115 units in every weight: always an open ring."""
    return 0.5 * p.S + 150


def kaf_gap(p):
    """ګ's ring is tucked close under the hat, as in printed Pashto: a
    smaller gap than other marks have, never under 40 units."""
    return max(42, 0.5 * p.gm + 10)


def ring_w(p):
    """The ring is as heavy as the dots, so it reads as part of the letter."""
    return 0.85 * p.t


def _bottom_at(contours, x):
    """Lowest ink on the vertical line through x, or None."""
    lo = None
    for c in contours:
        n = len(c)
        for i in range(n):
            x0, y0 = c[i][0], c[i][1]
            x1, y1 = c[(i + 1) % n][0], c[(i + 1) % n][1]
            if x0 == x1 or (x0 - x) * (x1 - x) > 0:
                continue
            y = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            lo = y if lo is None else min(lo, y)
    return lo


def hang_ring(g, x0):
    """The Pashto ring of ټ ډ ړ ڼ ګ, as Pashto is written: a round loop
    hanging from the underside of the letter's stroke, its top stroke on
    the stroke's lower edge. It is part of the letter's body.

    Near x0, the ring goes where the stroke's underside is flat across the
    whole ring (an initial ب's base ends at its tooth: the ring must not
    hang off that end); where there is no such place, at x0."""
    p = g.p
    body = [c for c, t in zip(g.contours, g.tags) if t == "body"]
    d = ring_d(p)
    tol = 10 + 0.05 * p.S
    x, y = x0, _bottom_at(body, x0)
    for dx in sorted(range(-240, 241, 4), key=abs):
        xc = x0 + dx
        yc = _bottom_at(body, xc)
        yl = _bottom_at(body, xc - 0.5 * d)
        yr = _bottom_at(body, xc + 0.5 * d)
        if None not in (yc, yl, yr) and abs(yl - yc) <= tol and abs(yr - yc) <= tol:
            x, y = xc, yc
            break
    assert y is not None, "no stroke to hang the ring from"
    w = ring_w(p)
    r = (d - RING * w) / 2
    kind, g.kind = g.kind, "body"
    g.ring(oval(x, y - r, r, r, k=0.56, n=5), w)
    g.kind = kind


def ring(g, x, y, where):
    """A free ring above a letter (not used by Pashto, kept for marks)."""
    p = g.p
    d = ring_d(p)
    w = ring_w(p)
    r = (d - RING * w) / 2
    cy = y + d / 2 if where == "above" else y - d / 2
    g.ring(oval(x, cy, r, r, k=0.56, n=5), w)


def _hamza_dims(w, min_head):
    """Head height (outer), tail drop and total height of a hamza drawn with
    stroke w. The head is at least 2.4 strokes tall, so the opening inside
    it is always at least 0.4 of a stroke."""
    hh = max(min_head, 2.4 * w)
    td = 0.3 * hh
    return hh, td, hh + td + w


def hamza_w(p):
    return 0.8 * p.t


def hamza_h(p):
    return _hamza_dims(hamza_w(p), 100)[2]


def draw_hamza(g, x, y0, w, min_head):
    """ء with its bottom edge at y0, centred on x: a round head open to the
    right, then a straight tail sweeping down to the left."""
    hh, td, H = _hamza_dims(w, min_head)
    hw = w / 2
    top = y0 + H - hw              # centre line of the head's top
    hb = top - hh + w              # centre line of the head's bottom
    xr = x + 0.42 * hh
    xl = x - 0.38 * hh
    g.stroke(Path(xr, top - 0.05 * hh).to(xl, (top + hb) / 2, (-1, 0.12), (0, -1), 0.55, 0.5)
             .to(xr - 0.05 * hh, hb, (0, -1), (1, 0), 0.5, 0.55), w)
    g.stroke(Path(xr + 0.02 * hh, hb + 0.02 * hh).L(x - 0.55 * hh, y0 + hw), w)
    return H


def hamza(g, x, y, where):
    p = g.p
    H = hamza_h(p)
    draw_hamza(g, x, y if where == "above" else y - H, hamza_w(p), 100)


def madda(g, x, y):
    p = g.p
    w = p.t
    y0 = y + w / 2 + 8
    g.stroke(Path(x - 115, y0 + 4).to(x - 15, y0 + 34, (0.5, 1), (1, 0), 0.4, 0.4)
             .to(x + 115, y0 + 46, (1, 0), (0.5, 1), 0.4, 0.4), w)


def decorate(g, kind, where):
    g.kind = "deco"
    try:
        _decorate(g, kind, where)
    finally:
        g.kind = "body"


def _decorate(g, kind, where):
    p = g.p
    if where == "kaf":
        # ګ: the ring sits inside the kaf's "<", under the hat. Of the places
        # near the nominal one that keep the usual gap from all the ink, the
        # nearest is used.
        from .. import checks
        body = checks.Ink([c for c, t in zip(g.contours, g.tags) if t == "body"])
        probe = G(p)
        ring(probe, 0, -ring_d(p) / 2, "above")       # centred on (0, 0)
        rink = checks.Ink(probe.contours)
        x0, y0 = g.kaf_ring
        steps = sorted(((i, j) for i in range(-200, 201, 5) for j in range(-200, 201, 5)),
                       key=lambda q: q[0] * q[0] + q[1] * q[1])
        best = next(((None, x0 + i, y0 + j) for i, j in steps
                     if body.distance(rink.moved(x0 + i, y0 + j), kaf_gap(p) + 1) >= kaf_gap(p)), None)
        assert best is not None, "no room for the ring of ګ"
        ring(g, best[1], best[2] - ring_d(p) / 2, "above")
        return
    if where == "inner":
        # the largest dots (down to 72 %) that keep the usual clearance
        for scale in (1.0, 0.94, 0.88, 0.82, 0.77, 0.72):
            (x, yc), room = best_inner_place(g, kind, scale)
            if room >= 40:
                break
        w, h = group_size(p, kind)
        dots(g, kind, x, yc + h * scale / 2, "below", scale)
        return
    x, y = g.above if where == "above" else g.below
    if kind == "ring" and where == "below":
        hang_ring(g, g.hang if g.hang is not None else x)
    elif kind == "ring":
        ring(g, x, y, where)
    elif kind == "hamza":
        hamza(g, x, y, where)
    elif kind == "madda":
        madda(g, x, y)
    else:
        dots(g, kind, x, y, where)


def need_of(p, deco):
    widths = [group_size(p, k)[0] for k, _ in deco]
    return max(widths) if widths else 0


# --------------------------------------------------------------------------
# Skeletons. Each draws one form: f in isol / init / medi / fina.

def r_alef(g, f, need=0):
    p = g.p
    if f == "fina":
        g.stroke(Path(g.jr(0), p.yb).H(0).V(ASC - p.h))
    else:
        g.stroke(Path(0, 0).V(ASC))
    g.above = (0, ASC + p.gm)
    g.below = (0, -p.gm)


def _ext(p, need):
    return max(p.h + JV, need / 2 + 30)


def r_beh(g, f, need=0):
    p = g.p
    S, h, yb, R = p.S, p.h, p.yb, p.R
    if f in ("isol", "fina"):
        W = 520 + 1.2 * S
        tip = Path(W, yb) if f == "isol" else Path(g.jr(W), yb)
        tip.H(R).hv(0, yb + R).V(p.tip - h)
        g.stroke(tip)
        g.stroke(Path(W, yb).V((BEH_R if f == "isol" else T_FIN) - h))
        xc = W / 2
        g.above, g.below = (xc, S + p.gm + 25), (xc, -p.gm)
        return
    ext = _ext(p, need)
    if f == "init":
        g.stroke(Path(0, T_INIT - h).V(yb).H(g.jl(0, ext)))
        g.above, g.below = (0, T_INIT + p.gm), (0, -p.gm)
    else:
        g.stroke(Path(g.jr(0, ext), yb).H(g.jl(0, ext)))
        g.stroke(Path(0, yb).V(T_MED - h))
        g.above, g.below = (0, T_MED + p.gm), (0, -p.gm)


def _bowl(p, x_right, x_left, top_left, bottom=BOWL, depth_from=None):
    """Right wall down, round bottom, left wall up to an upturn."""
    h = p.h
    ym = depth_from if depth_from is not None else 10
    xc = (x_right + x_left) / 2
    return (Path(x_right, ym).vh(xc, bottom + h, n=8).hv(x_left, ym, n=8).V(top_left - h))


def r_noon(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 390 + 0.9 * S
    xc = W / 2
    if f == "isol":
        g.stroke(Path(W, NOON_R - h).V(10).vh(xc, BOWL + h, n=8).hv(0, 10, n=8).V(NOON_L - h))
    else:
        r = 80 + 0.4 * S
        g.stroke(Path(g.jr(W + r), yb).H(W + r).hv(W, yb - r).vh(xc, BOWL + h, n=8)
                 .hv(0, 10, n=8).V(NOON_L - h))
    # the dot sits between the horns, centred on the top of the left horn
    g.above = (xc, NOON_L - p.D / 2)
    g.below = (xc, BOWL - p.gm)


def _yeh_body(g, W, x_start=None):
    """The ی shape: a small reversed-c head over a wide bowl."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    top = 380
    if x_start is None:  # isolated: the head
        P = Path(0.70 * W, top - h).to(0.44 * W, 0.62 * top, (-1, 0), (0, -1), 0.45, 0.5)
        P.to(0.70 * W, yb + 0.25 * S + 40, (0, -1), (1, 0), 0.5, 0.45)
        P.to(W, -40, (1, 0), (0, -1), 0.5, 0.5)
    else:                # final: arrives along the baseline
        r = 90 + 0.4 * S
        P = Path(x_start, yb).H(W + r).hv(W, min(yb - r, -40))
    P.to(0.52 * W, BOWL + h, (0, -1), (-1, 0), 0.55, 0.5, n=8)
    P.to(0, 20, (-1, 0), (0, 1), 0.5, 0.55, n=8)
    P.V(170 - h)
    g.stroke(P)
    g.above = (0.55 * W, 380 + p.gm)
    g.below = (0.52 * W, BOWL - p.gm)
    g.mark_x = 0.52 * W


def r_yeh(g, f, need=0):
    p = g.p
    W = 520 + 1.0 * p.S
    if f == "isol":
        _yeh_body(g, W)
    else:
        _yeh_body(g, W, x_start=g.jr(W + 100))
        g.above = (0.52 * W, p.S + p.gm + 120)


def r_yehtail(g, f, need=0):
    """ۍ: ی whose left upturn ends in a short flag pointing outwards (to
    the left) and a little up: the Pashto tail that tells it from ی."""
    p = g.p
    r_yeh(g, f, need)
    # the upturn rises higher than in ی, so the flag stands well above the
    # baseline and is never mistaken for a join to the next letter
    yt = 270 - p.h
    g.stroke(Path(0, 150 - p.h).V(yt))
    g.stroke(Path(0, yt).L(-(130 + 0.4 * p.S), yt + 70 + 0.2 * p.S))


HEAD_RISE = 60   # the head of ح: its left end sits this much below its crest
HEAD_DROP = 22   # and its right corner (the beak) this much


def _jeem_head(hl, hr, ty):
    """The head of ح ج چ: a shallow arch from a fine left end, rising to ty
    and falling a little to the beak at hr, where the body turns down."""
    return Path(hl, ty - HEAD_RISE).to(hr, ty - HEAD_DROP, (1, 0.5), (1, -0.22), 0.42, 0.4, n=8)


def r_jeem(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 470 + 1.0 * S
    deep = DEEP - 0.9 * max(0, S - 54)   # heavier weights need a deeper bowl
    hl, hr = 0.16 * W, 0.82 * W       # ends of the head
    ty = JEEM_T - h
    if f in ("isol", "fina"):
        P = _jeem_head(hl, hr, ty)
        P.to(0.10 * W, -120, (-0.75, -1), (0, -1), 0.35, 0.3, n=6)
        P.to(0.50 * W, deep + h, (0, -1), (1, 0), 0.5, 0.5, n=8)
        P.to(W + 10, deep + h + 70 + 0.3 * S, (1, 0), (1, 0.6), 0.45, 0.35, n=6)
        g.stroke(P)
        if f == "fina":
            g.stroke(Path(g.jr(W + 20), yb).H(W - 40).L(hr, ty - HEAD_DROP))
        g.inner = (0.46 * W, -175 + 0.2 * S)
        g.above = (0.5 * W, JEEM_T + p.gm)
        g.below = (0.5 * W, deep - p.gm)
        return
    # init / medi: head on top, a diagonal down to the baseline
    Wi = 380 + 0.8 * S
    hl, hr = 0.10 * Wi, 0.85 * Wi
    xb = 0.25 * Wi
    P = _jeem_head(hl, hr, ty).L(xb, yb)
    ext = max(p.h + JV, need / 2)
    P.H(g.jl(min(xb, 0.5 * Wi - need / 2) - 20, ext if need else None))
    g.stroke(P)
    if f == "medi":
        # the beak (a pointed corner) stays inside the letter's joining edge
        g.stroke(Path(g.jr(hr + 0.02 * Wi), yb).H(xb))
    g.above = (0.5 * Wi, JEEM_T + p.gm)
    g.below = (0.45 * Wi, -p.gm)


def r_dal(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 300 + 0.7 * S
    r = 70 + 0.5 * S
    P = Path(0.28 * W, DAL_T - h).to(W, yb + r, (1, -0.75), (0, -1), 0.35, 0.4)
    P.vh(W - r, yb).H(0)
    g.stroke(P)
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(W - r))
    g.above = (0.45 * W, DAL_T + p.gm)
    g.below = (0.5 * W, -p.gm)


def r_reh(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 250 + 0.6 * S
    if f == "isol":
        P = Path(W, REH_T - h).V(20)
    else:
        P = Path(g.jr(W + h + 30), yb).H(W + h + 30).hv(W, yb - h - 30 - 0.2 * S)
    P.to(0, REH_B + h + 30, (0, -1), (-1, -0.25), 0.55, 0.45, n=8)
    g.stroke(P)
    g.above = (W - 10, REH_T + p.gm if f == "isol" else S + p.gm + 40)
    g.below = (0.35 * W, REH_B - p.gm + 10)
    g.hang = 0.55 * W                 # ړ: the ring hangs from the tail's bend


def r_waw(g, f, need=0):
    """و: a round loop resting on the baseline; the tail leaves its right
    side and sweeps down to the left, like ر. A joining stroke runs into the
    loop's foot."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    c = 60 + 0.1 * S                  # counter: about 2c across
    H = S                             # the loop's heavy (top, bottom) stroke
    T = thin_of(H)                    # and its fine sides
    ry = c + H / 2
    rx = c * 1.05 + T / 2 + 8
    W = 270 + 0.9 * S                 # the loop's right side, where the tail starts
    cx, cy = W - rx, ry + H / 2       # outer bottom on the baseline
    g.ring(oval(cx, cy, rx, ry, k=0.56), BASE * S)
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(cx))
    g.stroke(Path(W, cy).V(20).to(0, REH_B + h + 30, (0, -1), (-1, -0.25), 0.55, 0.45, n=8))
    g.above = (cx, cy + ry + H / 2 + p.gm)
    g.below = (0.35 * W, REH_B - p.gm + 10)


def _teeth(p, x0, n, top):
    step = p.S + 96 + 0.2 * p.S
    return [x0 - i * step for i in range(n)], step


def r_seen(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    xs, step = _teeth(p, 0, 3, T_SEEN)
    x3 = xs[2]
    if f in ("init", "medi"):
        g.stroke(Path(xs[0], yb).H(g.jl(x3)))
        for i, x in enumerate(xs):
            g.stroke(Path(x, yb).V(T_SEEN - h))
        if f == "medi":
            g.stroke(Path(g.jr(xs[0]), yb).H(xs[0]))
    else:
        g.stroke(Path(xs[0], yb).H(x3))
        g.stroke(Path(xs[0], yb).V(T_SEEN - h))
        g.stroke(Path(xs[1], yb).V(T_SEEN - h))
        Wb = 340 + 0.8 * S
        g.stroke(Path(x3, T_SEEN - h).V(10).vh(x3 - Wb / 2, BOWL + h, n=8)
                 .hv(x3 - Wb, 10, n=8).V(NOON_L - h))
        if f == "fina":
            g.stroke(Path(g.jr(xs[0]), yb).H(xs[0]))
    mid = xs[1]
    g.above = (mid, T_SEEN + p.gm)
    g.below = (mid, -p.gm)


def _sad_loop(g, x_right, x_left, top):
    """Flat loop of ص ط, its bottom on the baseline stroke."""
    p = g.p
    h, yb = p.h, p.yb
    ry = (top - h - yb) / 2
    cy = yb + ry
    k = 0.62
    rl = 0.85 * ry          # left end: a little flatter than the right
    P = Path(x_right, cy).vh(x_right - ry, top - h, k).H(x_left + rl)
    P.hv(x_left, cy, k).vh(x_left + rl, yb, k).H(x_right - ry).hv(x_right, cy, k)
    g.ring(P, BASE * p.S)


def r_sad(g, f, need=0, tah=False):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    top = (330 + 0.6 * S) if tah else (310 + 0.55 * S)   # open counters in Black
    W = (400 if tah else 330) + 1.0 * S   # loop width
    xt = 0                            # the tooth (ص ض) or the loop's left end (ط ظ)
    # ص: the tooth stands on its own left of the loop. Against the loop's
    # fine left side it would close off a tiny hole in the light weights.
    xl = xt if tah else xt + 70 + 0.5 * S
    _sad_loop(g, xl + W, xl, top)
    ry = (top - h - yb) / 2               # the loop's end radius (see _sad_loop)
    if tah:
        xs = xl + 0.18 * W + 0.3 * S
        g.stroke(Path(xs, top - h).V(ASC - h))     # stands on the loop, never inside it
    else:
        g.stroke(Path(xt, yb).V(200 - h))
    if f in ("init", "medi"):
        # joins start under the loop's flat bottom, so they meet it with no gap
        g.stroke(Path(xl + 0.85 * ry, yb).H(g.jl(xt)))
    else:
        if not tah:
            g.stroke(Path(xl + 0.85 * ry, yb).H(xt))
            Wb = 340 + 0.8 * S
            g.stroke(Path(xt, yb + 1).V(10).vh(xt - Wb / 2, BOWL + h, n=8)
                     .hv(xt - Wb, 10, n=8).V(NOON_L - h))
    if f in ("medi", "fina"):
        g.stroke(Path(g.jr(xl + W), yb).H(xl + W - ry))
    g.above = (xl + 0.6 * W, top + p.gm)
    g.below = (xl + 0.5 * W, -p.gm)
    if tah:
        g.above = (xl + 0.62 * W, top + p.gm)


def r_tah(g, f, need=0):
    r_sad(g, f, need, tah=True)


def r_ain(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    if f in ("isol", "init"):
        W = 300 + 0.8 * S
        ty = AIN_T - h
        P = Path(0.92 * W, ty - 20).to(0.18 * W, ty - 0.33 * (ty - 150), (-1, 0.1), (0, -1), 0.5, 0.45)
        if f == "isol":
            P.to(0.75 * W, 150 + 0.25 * S, (0, -1), (1, 0.05), 0.45, 0.5)
            g.stroke(P)
            Wb = 420 + 0.9 * S
            Q = Path(0.75 * W, 150 + 0.25 * S).to(0.0, -130, (-0.6, -1), (0, -1), 0.3, 0.3)
            Q.to(0.5 * Wb, DEEP + h, (0, -1), (1, 0), 0.5, 0.5, n=8)
            Q.to(Wb, DEEP + h + 70 + 0.3 * S, (1, 0), (1, 0.6), 0.45, 0.35)
            g.stroke(Q)
            g.above = (0.55 * W, AIN_T + p.gm)
            g.below = (0.5 * Wb, DEEP - p.gm)
        else:
            P.to(0.92 * W, yb, (0, -1), (1, 0), 0.5, 0.45)
            g.stroke(P)
            g.stroke(Path(0.92 * W, yb).H(g.jl(0.18 * W)))
            g.above = (0.55 * W, AIN_T + p.gm)
            g.below = (0.5 * W, -p.gm)
        return
    # medi / fina: a closed funnel, flat on top and narrowing to a rounded
    # tip on the baseline, so it never reads as the round loop of ـمـ
    a = 90 + 0.65 * S
    tt = 280 + 0.9 * S                # its heavy top needs room in Black
    yt = tt - h
    g.ring(funnel(a * 1.08, yt, yb + 4, 0.28 * a))
    edge = h + 32                     # joining stroke beyond the loop
    if f == "medi":
        g.stroke(Path(g.jr(a, edge), yb).H(g.jl(-a, edge)))
        g.above = (0, tt + p.gm)
        g.below = (0, -p.gm)
    else:
        g.stroke(Path(g.jr(a, edge), yb).H(0))
        Wb = 400 + 0.9 * S
        Q = Path(0, yb + 2).to(-0.55 * Wb, -150, (-0.5, -1), (0, -1), 0.35, 0.3)
        Q.to(0, DEEP + h, (0, -1), (1, 0), 0.5, 0.5, n=8)
        Q.to(0.8 * a, DEEP + h + 70 + 0.3 * S, (1, 0), (1, 0.6), 0.45, 0.35)
        g.stroke(Q)
        g.above = (0, tt + p.gm)
        g.below = (0, DEEP - p.gm)


def _feh_loop(g, xr, top=LOOP_T):
    """Loop of ف ق: sits on the baseline at the letter's right end."""
    p = g.p
    h, yb = p.h, p.yb
    ry = (top - h - yb) / 2
    rx = ry * 1.05 + 8
    cx, cy = xr - rx, yb + ry
    g.ring(oval(cx, cy, rx, ry), BASE * p.S)
    return cx, cy, rx, ry


def r_feh(g, f, need=0):
    p = g.p
    S, h, yb, R = p.S, p.h, p.yb, p.R
    if f in ("isol", "fina"):
        W = 560 + 1.2 * S
        cx, cy, rx, ry = _feh_loop(g, W)
        P = Path(cx, yb) if f == "isol" else Path(g.jr(W), yb)
        P.H(R).hv(0, yb + R).V(p.tip - h)
        g.stroke(P)
        g.above = (cx, LOOP_T + p.gm)
        g.below = (W / 2, -p.gm)
        return
    ry = (LOOP_T - h - yb) / 2
    rx = ry * 1.05 + 8
    cx, cy, rx, ry = _feh_loop(g, rx)
    g.stroke(Path(cx, yb).H(g.jl(cx - rx)))
    if f == "medi":
        g.stroke(Path(g.jr(cx + rx), yb).H(cx))
    g.above = (cx, LOOP_T + p.gm)
    g.below = (cx, -p.gm)


def r_qaf(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    Wb = 360 + 0.9 * S
    ry = (LOOP_T - h - yb) / 2
    rx = ry * 1.05 + 8
    xr = Wb + rx
    cx, cy, rx, ry = _feh_loop(g, xr)
    P = Path(cx - rx * 0.2, yb + 1) if f == "isol" else Path(g.jr(xr), yb).H(cx - rx * 0.2)
    if f == "fina":
        g.stroke(P)
        P = Path(cx - rx * 0.2, yb + 1)
    P.to(Wb * 0.5, BOWL + h, (-0.4, -1), (-1, 0), 0.4, 0.45, n=8)
    P.hv(0, 10, n=8).V(NOON_L - h)
    g.stroke(P)
    g.above = (cx, LOOP_T + p.gm)
    g.below = (Wb * 0.5, BOWL - p.gm)


def _kaf(g, f, gaf=False, need=0):
    """ک ګ گ: a straight slanted top stroke (the hat) and the body stroke
    meet in a sharp corner at the upper left, a "<" open to the right. The
    body comes down to the right and swings round into the baseline. ګ's
    ring sits inside the "<", under the hat; گ has a second hat above."""
    p = g.p
    S, h, yb, R = p.S, p.h, p.yb, p.R
    vy = 430                          # the corner (centre line)
    rise = ASC - h - vy               # the hat climbs this much ...
    run = 1.5 * rise + 1.2 * S        # ... over this run (about 34 degrees in
                                      # Thin, longer when heavy: room for ګ's ring)
    drop = vy - yb
    if f in ("isol", "fina"):
        xe = 470 + 1.0 * S            # the body arrives on the baseline here
    else:
        xe = 230 + 0.6 * S
    # the body leans down to the right along u, then turns through a true
    # circular arc (radius rt, wide enough that its inside never folds)
    # and arrives on the baseline at xe, going left
    ul = math.hypot(0.42, 1)
    ux_, uy_ = 0.42 / ul, -1 / ul
    rt = 0.6 * S + 70
    sx, sy = xe - rt * uy_, yb + rt + rt * ux_     # where the turn begins
    L = (vy - sy) / -uy_
    xv = sx - L * ux_                 # the corner
    tx, ty = xv + run, ASC - h        # the hat's tip
    turn = math.pi - math.atan2(-uy_, ux_)          # the angle the arc turns through
    body = (Path(tx, ty).L(xv, vy).L(sx, sy)
            .to(xe, yb, (ux_, uy_), (-1, 0), arc_k(turn), arc_k(turn)))
    swing = xe + rt                   # the turn's outer reach (centre line)
    reach = max(tx + 0.6 * h, swing + h)
    if f in ("isol", "fina"):
        body.H(R).hv(0, yb + R).V(p.tip - h)
        g.stroke(body)
        if f == "fina":
            g.stroke(Path(g.jr(reach, 0), yb).H(xe))
        g.below = (xe * 0.5, -p.gm)
        g.above = (xe * 0.5, S + p.gm)
    else:
        body.H(g.jl(xv - 60))
        g.stroke(body)
        if f == "medi":
            g.stroke(Path(g.jr(reach, 0), yb).H(xe))
        g.below = (xe - 70, -p.gm)
        g.above = (xv, vy)
    ux, uy = run / math.hypot(run, rise), rise / math.hypot(run, rise)
    if gaf:
        # a second hat, parallel, one stroke and a gap above the first
        d = (0.9 * S + 80) / ux
        g.stroke(Path(xv + 0.18 * run, vy + 0.18 * rise + d).L(tx, ty + d))
    g.mark_x = xv + run * 0.5
    # ګ: the ring's nominal centre hugs the underside of the hat, past its
    # middle; _decorate moves it only as far as the clearance needs
    t = 0.58 * math.hypot(run, rise)
    off = 0.45 * S + kaf_gap(p) + ring_d(p) / 2
    g.kaf_ring = (xv + ux * t + uy * off, vy + uy * t - ux * off)


def r_kaf(g, f, need=0):
    _kaf(g, f, need=need)


def r_gaf(g, f, need=0):
    _kaf(g, f, gaf=True, need=need)


def r_lam(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    if f in ("init", "medi"):
        if f == "init":
            g.stroke(Path(0, ASC - h).V(yb).H(g.jl(0)))
        else:
            g.stroke(Path(0, yb).V(ASC - h))
            g.stroke(Path(g.jr(0), yb).H(g.jl(0)))
        g.above, g.below = (0, ASC + p.gm), (0, -p.gm)
        return
    W = 360 + 0.8 * S
    g.stroke(Path(W, ASC - h).V(10).vh(W / 2, BOWL + h, n=8).hv(0, 10, n=8).V(NOON_L - h))
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(W))
    g.above, g.below = (W, ASC + p.gm), (W / 2, BOWL - p.gm)
    g.mark_x = W / 2


def r_meem(g, f, need=0):
    """م: a round loop. In the middle of a word it hangs under the baseline
    and the joining stroke runs along its top; elsewhere it sits on the
    baseline: the initial form leaves it from its foot, the isolated and
    final forms end in a tail curving down from its left side."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    c = 58 + 0.15 * S
    H = S
    rx, ry = c + h + 8, c + H / 2
    cx = 0
    left = cx - rx
    if f == "medi":
        cy = yb - ry                  # the loop's top runs along the join
        g.ring(oval(cx, cy, rx, ry, k=0.56), BASE * S)
        g.stroke(Path(g.jr(cx + rx), yb).H(g.jl(left + 10)))
        g.above = (cx, S + p.gm)
        g.below = (cx, cy - ry - H / 2 - p.gm)
        return
    cy = yb + ry
    if f == "init":
        g.ring(oval(cx, cy, rx, ry, k=0.56), BASE * S)
        g.stroke(Path(cx, yb).H(g.jl(left + 10)))
        g.above = (cx, cy + ry + H / 2 + p.gm)
        g.below = (cx, -p.gm)
        return
    g.ring(oval(cx, cy, rx, ry, k=0.56), BASE * S)
    g.stroke(Path(left, cy).V(yb).to(left - 40 - 0.25 * S, DEEP + 40, (0, -1), (-0.3, -1), 0.45, 0.45))
    if f == "fina":
        g.stroke(Path(g.jr(cx + rx), yb).H(cx))
    g.above = (cx, cy + ry + H / 2 + p.gm)
    g.below = (cx, DEEP - p.gm)


def arc_k(a):
    """Handle length, as a share of the chord, that makes a cubic curve a
    true circular arc of angle a (radians)."""
    return (4 / 3) * math.tan(a / 4) / (2 * math.sin(a / 2))


def r_heh(g, f, need=0):
    """ه: round loops with no corners.
    isolated and final: one round loop on the baseline;
    initial: a taller loop split by a curved stroke into a large counter and
    a small one at its lower left;
    medial: an arch above the joining stroke and a smaller bowl under it."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    H = S                             # heavy (top, bottom) stroke of a loop
    T = thin_of(H)                    # its fine sides
    if f == "isol":
        top = HEH_T + 0.5 * S - 30    # taller when heavy: the counter stays open
        ry = (top - H) / 2
        rx = ry + (H - T) / 2 - 10    # as wide as it is tall: a round o
        cx, cy = rx + T / 2, H / 2 + ry
        g.ring(oval(cx, cy, rx, ry, k=0.56), BASE * S)
        g.above = (cx, top + p.gm)
        g.below = (cx, -p.gm)
        return
    if f == "fina":
        # a teardrop: from its point on the joining stroke a straight line
        # climbs up to the left and meets a round head as its tangent; the
        # head turns over its top, down its left side and back along the
        # baseline to the point. True circular arcs: no flat sides.
        top = HEH_T + 0.5 * S + 30    # outer top of the head
        yt = top - H / 2              # top and bottom of the head (centre lines)
        r = (yt - yb) / 2
        cx, cy = r + T / 2, yb + r    # the head: a circle sitting on the baseline
        x0 = cx + 1.95 * r            # the point, on the baseline
        # where the line from the point touches the circle (upper side)
        vx, vy = x0 - cx, yb - cy
        d2 = vx * vx + vy * vy
        k1, k2 = r * r / d2, r * math.sqrt(d2 - r * r) / d2
        tx, ty = cx + k1 * vx - k2 * vy, cy + k1 * vy + k2 * vx
        th = math.atan2(ty - cy, tx - cx)
        along = (-math.sin(th), math.cos(th))      # the circle's direction there
        # one pen stroke, as written: from the point up the straight side,
        # round the head and back along the baseline; both its ends land
        # inside the joining stroke, which closes the counter
        g.stroke(Path(x0, yb).L(tx, ty)
                 .to(cx, yt, along, (-1, 0), arc_k(math.pi / 2 - th), arc_k(math.pi / 2 - th))
                 .to(cx - r, cy, (-1, 0), (0, -1), arc_k(math.pi / 2), arc_k(math.pi / 2))
                 .to(cx, yb, (0, -1), (1, 0), arc_k(math.pi / 2), arc_k(math.pi / 2)))
        g.stroke(Path(g.jr(x0), yb).H(cx))
        g.above = (cx, top + p.gm)
        g.below = (cx, -p.gm)
        return
    if f == "init":
        # a wide round dome split by a curved stroke: from its crown the
        # stroke bows a little right, then sweeps down to the left, leaving
        # a large counter on the right and a smaller one on the left
        top = 410
        ry = (top - H) / 2
        rx = 1.15 * ry + (H - T) / 2
        cx, cy = 0, H / 2 + ry
        g.ring(oval(cx, cy, rx, ry, k=0.56), BASE * S)
        g.stroke(Path(cx + 0.1 * rx, cy + ry)
                 .to(cx - 0.35 * rx, cy - ry, (0.15, -1), (-0.6, -1), 0.55, 0.45), 0.8 * S)
        g.stroke(Path(cx, yb).H(g.jl(cx - rx + 20)))
        g.above = (cx, top + p.gm)
        g.below = (cx, -p.gm)
        return
    # medial
    w = 0.85 * S
    a = 70 + 0.6 * S                  # half the arch's span
    top = 300 + 0.5 * S               # outer top of the arch
    bot = -(140 + 0.6 * S)            # outer bottom of the bowl
    b = 0.8 * a
    ax = -0.15 * a                    # the arch leans a little to the left
    g.stroke(Path(g.jr(a), yb).H(g.jl(-a)))
    g.stroke(Path(a, yb).to(ax, top - w / 2, (-0.15, 1), (-1, 0), 0.5, 0.5)
             .to(-a, yb, (-1, 0), (0.1, -1), 0.5, 0.5), w)
    g.stroke(Path(b, yb).to(0, bot + w / 2, (0, -1), (-1, 0), 0.5, 0.5)
             .to(-b, yb, (-1, 0), (0, 1), 0.5, 0.5), w)
    g.above = (ax, top + p.gm)
    g.below = (0, bot - p.gm)


def r_lamalef(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 330 + 0.9 * S
    r = 60 + 0.5 * S
    P = Path(W, ASC - h).V(yb + r).vh(W - r, yb).H(0.30 * W).L(0, ASC - h)
    g.stroke(P)
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(W))
    g.above = (0.1 * W, ASC + p.gm)
    g.below = (0.3 * W, -p.gm)


def r_hamza(g, f, need=0):
    p = g.p
    H = draw_hamza(g, 0, 0, 0.85 * p.S, 170)
    g.above = (0, H + p.gm)
    g.below = (0, -p.gm)


RASM = {
    "alef": r_alef, "beh": r_beh, "noon": r_noon, "yeh": r_yeh, "yehtail": r_yehtail,
    "jeem": r_jeem, "dal": r_dal, "reh": r_reh, "waw": r_waw, "seen": r_seen,
    "sad": r_sad, "tah": r_tah, "ain": r_ain, "feh": r_feh, "qaf": r_qaf,
    "kaf": r_kaf, "gaf": r_gaf, "lam": r_lam, "meem": r_meem, "heh": r_heh,
    "lamalef": r_lamalef, "hamza": r_hamza,
}


def draw_letter(p, letter, f):
    g = G(p)
    deco = letter.deco_for(f)
    RASM[letter.rasm_for(f)](g, f, need_of(p, deco))
    for kind, where in deco:
        decorate(g, kind, where)
    return g


def draw_lamalef(p, deco, f):
    g = G(p)
    r_lamalef(g, f)
    for kind, where in deco:
        decorate(g, kind, where)
    return g


# --------------------------------------------------------------------------
# Digits, punctuation and harakat

def _digit(p):
    g = G(p)
    return g, p.S, p.h, DIGIT


def d0(p):
    g, S, h, H = _digit(p)
    r = 0.3 * S + 46
    g.ring(oval(0, 0.42 * H, r, r * 1.1, k=0.58, n=5), 0.8 * S)
    return g


def d1(p):
    g, S, h, H = _digit(p)
    g.stroke(Path(0, 0).V(H))
    return g


def _scallops(g, n, H, h):
    step = 60 + 0.75 * 2 * h
    g.stroke(Path(0, 0).V(H))
    P = Path(0, H - 70 - h)
    for i in range(n):
        x0 = i * step
        P.to(x0 + 0.5 * step, H - 150 - h, (0.35, -1), (1, 0), 0.4, 0.4)
        P.to(x0 + step, H - h, (1, 0), (0, 1), 0.45, 0.45)
    g.stroke(P)


def d2(p):
    g, S, h, H = _digit(p)
    _scallops(g, 1, H, h)
    return g


def d3(p):
    g, S, h, H = _digit(p)
    _scallops(g, 2, H, h)
    return g


def d4_persian(p):
    g, S, h, H = _digit(p)
    W = 230 + 0.4 * S
    g.stroke(Path(W, 0).V(H - h))
    # the notch between the two bowls stops 50 units short of the stem in
    # every weight, so the counter stays one open space (its sharp turn
    # reaches up to 0.9 S past the centre line, the pen's miter limit)
    notch = W - thin_of(S) / 2 - 0.9 * S - 50
    P = Path(W, H - h).to(0.10 * W, 0.80 * H, (-1, 0), (0, -1), 0.5, 0.45)
    P.to(notch, 0.63 * H, (0, -1), (1, 0), 0.45, 0.45)
    P.to(0.06 * W, 0.46 * H, (-1, -0.1), (0, -1), 0.5, 0.45)
    P.to(W, 0.28 * H, (0, -1), (1, 0), 0.45, 0.5)
    g.stroke(P)
    return g


def d4_arabic(p):
    g, S, h, H = _digit(p)
    W = 220 + 0.4 * S
    P = Path(W, H - h).to(0.12 * W, 0.80 * H, (-1, 0), (0, -1), 0.5, 0.45)
    P.to(0.65 * W, 0.58 * H, (0, -1), (1, 0), 0.45, 0.45)
    P.to(0.05 * W, 0.30 * H, (-1, -0.1), (0, -1), 0.5, 0.45)
    P.to(W, h, (0, -1), (1, 0), 0.45, 0.5)
    g.stroke(P)
    return g


def d5_persian(p):
    g, S, h, H = _digit(p)
    W = 250 + 0.5 * S
    top = 0.68 * H
    P = Path(0.5 * W, top - 60 - 0.2 * S).to(W - h, top - 80, (0.6, 1), (0, -1), 0.6, 0.35)
    P.to(0.5 * W, h, (0, -1), (-1, 0), 0.55, 0.55)
    P.to(h, top - 80, (-1, 0), (0, 1), 0.55, 0.55)
    P.to(0.5 * W, top - 60 - 0.2 * S, (0, 1), (0.6, -1), 0.35, 0.6)
    g.ring(P)
    return g


def d5_arabic(p):
    g, S, h, H = _digit(p)
    W = 250 + 0.5 * S
    g.ring(oval(W / 2, 0.32 * H, W / 2 - h, 0.32 * H - h, k=0.62))
    return g


def d6_persian(p):
    g, S, h, H = _digit(p)
    W = 230 + 0.4 * S
    P = Path(0.05 * W, 0.80 * H).to(0.55 * W, H - h, (0.3, 1), (1, 0), 0.4, 0.4)
    P.to(W - 0.2 * h, 0.78 * H, (1, 0), (0, -1), 0.45, 0.4)
    P.L(0.1 * W, 0)
    g.stroke(P)
    return g


def d6_arabic(p):
    g, S, h, H = _digit(p)
    W = 210 + 0.4 * S
    g.stroke(Path(0, H - h).H(W).V(0))
    return g


def d7(p):
    g, S, h, H = _digit(p)
    W = 280 + 0.6 * S
    g.stroke(Path(0, H).L(W / 2, 0.25 * h))
    g.stroke(Path(W, H).L(W / 2, 0.25 * h))
    return g


def d8(p):
    g, S, h, H = _digit(p)
    W = 280 + 0.6 * S
    g.stroke(Path(0, 0).L(W / 2, H - 0.25 * h))
    g.stroke(Path(W, 0).L(W / 2, H - 0.25 * h))
    return g


def d9(p):
    g, S, h, H = _digit(p)
    r = 75 + 0.4 * S
    W = 2 * r + S
    cx, cy = r + h, H - r - h
    g.ring(oval(cx, cy, r, r, k=0.6))
    g.stroke(Path(W, cy).V(0))
    return g


PERSIAN_DIGITS = [d0, d1, d2, d3, d4_persian, d5_persian, d6_persian, d7, d8, d9]
ARABIC_DIGITS = [d0, d1, d2, d3, d4_arabic, d5_arabic, d6_arabic, d7, d8, d9]


def _dot_glyph(p, ys):
    g = G(p)
    for y in ys:
        g.dot(0, y, p.D * 1.05)
    return g


def _comma(g, x, y, s=1):
    """Arabic comma ، : a head at the bottom, its tail curling up.
    s = -1 turns it half round: the head on top at y, the tail hanging down."""
    p = g.p
    D = p.D * 1.05
    g.dot(x, y + s * D / 2, D)
    g.stroke(Path(x + s * 0.1 * D, y + s * 0.6 * D).to(
        x + s * 0.55 * D, y + s * 2.3 * D, (s * 0.1, s), (s * 0.6, s), 0.4, 0.4),
        lambda u: D * (0.62 - 0.4 * u))


def p_period(p):
    return _dot_glyph(p, [p.D * 0.55])


def p_colon(p):
    return _dot_glyph(p, [p.D * 0.55, 330])


def p_comma(p):
    g = G(p)
    _comma(g, 0, 0)
    return g


def p_semicolon(p):
    g = G(p)
    g.dot(0, p.D * 0.55, p.D * 1.05)
    _comma(g, 0, 230)
    return g


def _stem_end(p):
    """Foot of the stem of ! and ؟: 75 units above the dot in every weight."""
    return p.D * 0.55 + p.D * 1.05 / 2 + 75


def p_question(p):
    g = G(p)
    S, h = p.S, p.h
    W = 260 + 0.4 * S
    P = Path(0.05 * W, 510).to(0.5 * W, 680 - h, (0, 1), (1, 0), 0.5, 0.5)
    P.to(W - h, 520, (1, 0), (0, -1), 0.5, 0.5).to(0.5 * W, 340, (0, -1), (-1, 0), 0.45, 0.45)
    P.V(_stem_end(p))
    g.stroke(P)
    g.dot(0.5 * W, p.D * 0.55, p.D * 1.05)
    return g


def p_exclam(p):
    g = G(p)
    g.stroke(Path(0, 690).V(_stem_end(p)))
    g.dot(0, p.D * 0.55, p.D * 1.05)
    return g


def p_hyphen(p):
    g = G(p)
    g.taper_scale = 0.35          # short: full tips would meet and make a lens
    g.stroke(Path(0, 270).H(240))
    return g


def p_slash(p):
    g = G(p)
    g.stroke(Path(0, -60).L(260, 720))
    return g


def p_percent(p):
    g = G(p)
    g.stroke(Path(0, 0).L(300, 640))
    g.dot(30, 520, p.D)
    g.dot(270, 120, p.D)
    return g


def p_decimal(p):
    g = G(p)
    g.stroke(Path(0, -20).L(70, 170), p.S * 0.9)
    return g


def p_thousands(p):
    g = G(p)
    _comma(g, 0, 0)
    return g


def _paren(p, left):
    g = G(p)
    s = -1 if left else 1
    g.stroke(Path(0, 760).to(s * 130, 300, (s * 1, -0.8), (0, -1), 0.45, 0.45)
             .to(0, -160, (0, -1), (-s * 1, -0.8), 0.45, 0.45))
    return g


def p_paren_left(p):
    return _paren(p, True)


def p_paren_right(p):
    return _paren(p, False)


def _bracket(p, left):
    g = G(p)
    s = 1 if left else -1
    g.stroke(Path(s * 120, 760).H(0).V(-160).H(s * 120))
    return g


def p_bracket_left(p):
    return _bracket(p, True)


def p_bracket_right(p):
    return _bracket(p, False)


def _guillemet(p, left, n=2):
    g = G(p)
    s = -1 if left else 1
    for dx in (0, 94 + 0.66 * p.S)[:n]:     # about 60 units between the chevrons in every weight
        x = dx if not left else -dx
        g.stroke(Path(x, 400).L(x + s * 110, 260).L(x, 120), p.S * 0.85)
    return g


def p_guill_left(p):
    return _guillemet(p, True)


def p_guill_right(p):
    return _guillemet(p, False)


# --- General Punctuation: dashes, quotes, ellipsis, single guillemets, ۔ ---

QUOTE_TOP = 700     # quotes hang from the height of alef


def p_endash(p):
    g = G(p)
    g.taper_scale = 0.6           # a bar with pointed ends, like the em dash
    g.stroke(Path(0, 270).H(480))
    return g


def p_emdash(p):
    g = G(p)
    g.stroke(Path(0, 270).H(960))
    return g


def _quote(p, n, s):
    """n commas side by side; s = 1 opening (‘ head below), -1 closing (’)."""
    g = G(p)
    D = p.D * 1.05
    step = 1.2 * D + p.gd + 20
    for i in range(n):
        x = i * step
        if s > 0:
            _comma(g, x, QUOTE_TOP - 2.35 * D)
        else:
            _comma(g, x + 0.55 * D, QUOTE_TOP, -1)
    return g


def p_quote_left(p):
    return _quote(p, 1, 1)


def p_quote_right(p):
    return _quote(p, 1, -1)


def p_dquote_left(p):
    return _quote(p, 2, 1)


def p_dquote_right(p):
    return _quote(p, 2, -1)


def p_ellipsis(p):
    g = G(p)
    D = p.D * 1.05
    for i in range(3):
        g.dot(i * 2.1 * D, p.D * 0.55, D)
    return g


def p_single_guill_left(p):
    return _guillemet(p, True, 1)


def p_single_guill_right(p):
    return _guillemet(p, False, 1)


def p_full_stop(p):
    """Arabic full stop ۔ : a short dash lying on the baseline."""
    g = G(p)
    g.taper_scale = 0.35
    g.stroke(Path(0, p.S / 2).H(1.7 * p.D))
    return g


PUNCT = {
    0x002E: p_period, 0x060C: p_comma, 0x061B: p_semicolon, 0x061F: p_question,
    0x0021: p_exclam, 0x003A: p_colon, 0x066A: p_percent, 0x066B: p_decimal,
    0x066C: p_thousands, 0x002D: p_hyphen, 0x002F: p_slash, 0x0028: p_paren_left,
    0x0029: p_paren_right, 0x005B: p_bracket_left, 0x005D: p_bracket_right,
    0x00AB: p_guill_left, 0x00BB: p_guill_right, 0x0025: p_percent,
    0x2013: p_endash, 0x2014: p_emdash, 0x2018: p_quote_left, 0x2019: p_quote_right,
    0x201C: p_dquote_left, 0x201D: p_dquote_right, 0x2026: p_ellipsis,
    0x2039: p_single_guill_left, 0x203A: p_single_guill_right, 0x06D4: p_full_stop,
}


def m_fatha(p):
    g = G(p)
    g.stroke(Path(-70, 0).L(70, 62), p.t)
    return g


def m_two_fatha(p):
    g = G(p)
    g.stroke(Path(-70, 0).L(70, 62), p.t)
    g.stroke(Path(-70, 62 + p.t + 20).L(70, 124 + p.t + 20), p.t)
    return g


def m_damma(p):
    g = G(p)
    t = p.t
    r = 26 + 0.2 * t
    g.ring(oval(20, 120, r + t / 2, r + t / 2, k=0.58, n=5), t)
    g.stroke(Path(20 + r + t / 2, 120).V(80).to(-60, 0, (0, -1), (-1, -0.4), 0.5, 0.4), t)
    return g


def m_dammatan(p):
    g = m_damma(p)
    t = p.t
    g.stroke(Path(-40, 70).to(-110, 150, (-0.3, 1), (-0.6, 1), 0.4, 0.4), t)
    return g


def m_sukun(p):
    g = G(p)
    t = p.t
    r = 40 + 0.3 * t
    g.ring(oval(0, 0, r, r, k=0.56, n=5), 0.7 * t)
    return g


def m_shadda(p):
    g = G(p)
    t = p.t
    for x0 in (-95, 0):
        g.stroke(Path(x0, 100).to(x0 + 47, 10, (0, -1), (1, 0), 0.5, 0.5)
                 .to(x0 + 95, 100, (1, 0), (0, 1), 0.5, 0.5), t)
    return g


def m_super_alef(p):
    g = G(p)
    g.stroke(Path(0, 0).V(170), p.t)
    return g


def m_hamza(p):
    g = G(p)
    hamza(g, 0, 0, "above")
    return g


def m_madda(p):
    g = G(p)
    madda(g, 0, 0)
    return g


TOP_MARKS = {0x064E: m_fatha, 0x064B: m_two_fatha, 0x064F: m_damma, 0x064C: m_dammatan,
             0x0652: m_sukun, 0x0651: m_shadda, 0x0670: m_super_alef, 0x0654: m_hamza,
             0x0653: m_madda}
BOTTOM_MARKS = {0x0650: m_fatha, 0x064D: m_two_fatha, 0x0655: m_hamza}


def extra_glyphs(p):
    """Digits (tabular), punctuation and harakat, as glyphset expects them."""
    out = []
    for first, fns in ((0x06F0, PERSIAN_DIGITS), (0x0660, ARABIC_DIGITS)):
        drawn = [fn(p) for fn in fns]
        boxes = [cv.bbox(g.contours) for g in drawn]
        width = max(b[2] - b[0] for b in boxes) + 40
        for i, (g, b) in enumerate(zip(drawn, boxes)):
            pad = (width - (b[2] - b[0])) / 2
            left = b[0] - pad - p.sb * 0.7
            out.append(("base", "uni%04X" % (first + i), [first + i], g,
                        (left, left + width + 1.4 * p.sb)))
    for cp, fn in PUNCT.items():
        out.append(("base", "uni%04X" % cp, [cp], fn(p), None))
    for cp, fn in TOP_MARKS.items():
        out.append(("mark", "uni%04X" % cp, [cp], fn(p), True))
    for cp, fn in BOTTOM_MARKS.items():
        out.append(("mark", "uni%04X" % cp, [cp], fn(p), False))
    return out
