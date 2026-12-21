"""Muska Kufi (موسکا کوفي): square Kufi on a strict grid.

Every stroke is horizontal or vertical, with sharp right-angle corners and
flat ends; counters are rectangles and dots are squares. Only ح ج ع and ک
keep one 45 degree stroke, because without it they read as other letters.

The letters still follow the Pashto/Naskh structure (where a letter joins,
which letters drop below the baseline, where the dots sit), so the family
reads as ordinary text, not as a puzzle. Heights are OUTER edges that stay
fixed in every weight; strokes grow inwards, so the weights interpolate.
Arabic runs right to left: a letter's right side meets the letter before it,
its left side the letter after it.
"""
import math
from .. import curves as cv
from ..curves import Path
from . import muska as base

FAMILY = "Muska Kufi"
PASHTO = "موسکا کوفي"
MEANING = "square Kufi"
DESCRIPTION = "Square Kufi on a strict grid: right angles, flat ends, square dots"
MASTERS = [(300, "Light", 50), (400, "Regular", 84), (700, "Bold", 128)]
INSTANCES = [(300, "Light"), (400, "Regular"), (500, "Medium"), (600, "SemiBold"), (700, "Bold")]

# --------------------------------------------------------------------------
# Vertical metrics (outer edges, font units)
ASC = 760        # alef, lam, kaf, tah
T_INIT = 330     # tooth of an initial ب ت ن ی
T_MED = 300      # tooth of a medial ب ت ن ی
T_SEEN = 260     # teeth of س ش ښ
HORN_L = 170     # small left upturn of ب ک ف ی
NOON_L = 230     # left arm of ن ل س ص ق
DESC = -280      # bottom of the ن ل س ص ق ی bowls
REH_T = 290      # top of ر
REH_B = -270     # bottom of the ر ز و tails
DAL_T = 340      # top of د
JEEM_T = 410     # top of ح
DEEP = -300      # bottom of ح ع م
AIN_T = 440      # top of ع
DIGIT = 640

JV = 56          # joining stroke beyond a letter's body (each side)

# kerning after ر ز ژ ږ ړ و (muska/kerning.py)
KERN_TARGET = lambda p: 1.3 * p.sb
KERN_REACH = 1.0


class Params:
    def __init__(self, S):
        self.S = S
        self.h = S / 2
        self.yb = S / 2               # centre line of the baseline stroke
        self.D = 0.6 * S + 60         # dot size (square)
        self.gd = 0.3 * S + 22        # gap between dots
        self.gm = 0.35 * S + 40       # gap between a letter and its dots
        self.sb = 0.3 * S + 40        # side bearing of a non-joining side
        self.t = 0.5 * S + 18         # thin stroke: hamza, ring, harakat


class G(base.G):
    """A glyph being drawn. Like Muska's, but dots are sharp squares.

    Strokes are kept as centre lines and outlined when the glyph is read, so
    that every stroke can see the others: a stroke that ends inside another
    one (a tooth on the baseline, an L-corner made of two strokes) runs on to
    the far edge of that stroke. Butt ends alone would leave a square notch
    in the outer corner of every L.
    """

    def __init__(self, p):
        self._items = []          # strokes and rings: [tag, closed, path, width]
        self._fixed = []          # (contours, tag) drawn as they are
        self._cache = None
        super().__init__(p)

    @property
    def contours(self):
        return self._result()[0]

    @contours.setter
    def contours(self, value):
        assert not value, "glyphs are built from strokes"

    @property
    def tags(self):
        return self._result()[1]

    @tags.setter
    def tags(self, value):
        assert not value, "glyphs are built from strokes"

    def _add(self, contours):
        self._fixed.append((list(contours), self.kind))

    def stroke(self, path, w=None):
        self._items.append([self.kind, False, path, w if w is not None else self.p.S])

    def ring(self, path, w=None):
        path.closed = True
        self._items.append([self.kind, True, path, w if w is not None else self.p.S])

    def dot(self, cx, cy, size=None):
        self._add([cv.soft_square(cx, cy, size or self.p.D, 0.0)])

    def box(self, x0, y0, x1, y1, w=None):
        """A rectangular ring: centre line from (x0, y0) to (x1, y1)."""
        xm = (x0 + x1) / 2
        P = Path(xm, y0).H(x1).V(y1).H(x0).V(y0).H(xm)
        self.ring(P, w)

    def jl(self, x, ext=None):
        """Set the left joining edge; returns where the stroke ends: a
        little past the edge (cv.OVERLAP), under the neighbour's stroke."""
        self.edge_l = x - (ext if ext is not None else self.p.h + JV)
        return self.edge_l - cv.OVERLAP

    def jr(self, x, ext=None):
        """Set the right joining edge; returns where the stroke ends."""
        self.edge_r = x + (ext if ext is not None else self.p.h + JV)
        return self.edge_r + cv.OVERLAP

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
        Joining strokes run cv.OVERLAP past the edge."""
        if abs(d[1]) > 1e-6:
            return False
        if d[0] < 0 and self.edge_l is not None and abs(E[0] - (self.edge_l - cv.OVERLAP)) < 0.5:
            return True
        return d[0] > 0 and self.edge_r is not None and abs(E[0] - (self.edge_r + cv.OVERLAP)) < 0.5

    def _ends(self, items):
        """For every open stroke, both ends: (at_start, kind, E, d, X, half)
        with kind "join" (on a joining edge), "meet" (inside another stroke,
        whose centre line it meets at X; that stroke is 2 * half wide) or
        "free"."""
        centres = [cv.sample(path) for _, _, path, _ in items]
        out = []
        for i, (_, closed, path, width) in enumerate(items):
            ends = []
            if not closed:
                for at_start in (True, False):
                    E, d = _end(path, at_start)
                    if self._is_join(E, d):
                        ends.append((at_start, "join", E, d, None, None))
                        continue
                    m = _meeting(E, d, i, items, centres)
                    if m is None:
                        ends.append((at_start, "free", E, d, None, None))
                    else:
                        ends.append((at_start, "meet", E, d, m[0], m[1]))
            out.append(ends)
        return out

    def _draw(self, items):
        out = []
        for (_, closed, path, width), ends in zip(items, self._ends(items)):
            if closed:
                out += cv.ring(path, width)
                continue
            P = _copy(path)
            for at_start, kind, E, d, X, half in ends:
                if kind == "meet" and X is not None:
                    _set_end(P, at_start, X, d, half)
            out += cv.stroke(P, width)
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
    point where its line crosses that stroke's centre line (a T or an L;
    None if it runs straight on into it), half that stroke's half width.
    None for a free end."""
    best = None
    for j, pts in enumerate(centres):
        if j == i:
            continue
        half = items[j][3] / 2
        for a, b in zip(pts, pts[1:] + ([pts[0]] if items[j][1] else [])):
            ax, ay, bx, by = a[0], a[1], b[0], b[1]
            sx, sy = bx - ax, by - ay
            L2 = sx * sx + sy * sy
            if L2 < 1e-9:
                continue
            t = max(0.0, min(1.0, ((E[0] - ax) * sx + (E[1] - ay) * sy) / L2))
            dist = math.hypot(E[0] - ax - t * sx, E[1] - ay - t * sy)
            if dist > half + 0.5:
                continue
            den = d[0] * sy - d[1] * sx
            if abs(den) < 0.98 * math.sqrt(L2):
                # runs straight on into it, or meets it at a slant: only a
                # right-angle meeting leaves a corner to fill
                along = None
            else:
                # E + u d lies on the line through a, b
                along = ((ax - E[0]) * sy - (ay - E[1]) * sx) / den
                if abs(along) > 2 * half:
                    continue
            # nearest wins; on a tie (an end at a corner of the other
            # stroke) the crossing segment wins over the one it runs on into
            if (best is None or dist < best[0] - 0.5
                    or (dist <= best[0] + 0.5 and best[1] is None and along is not None)):
                best = (dist, along, half)
    if best is None:
        return None
    if best[1] is None:              # runs straight on: nothing to fill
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


# --------------------------------------------------------------------------
# Decorations: square dots, a square ring, a square hamza

def ring_d(p):
    return 0.45 * p.S + 120


def ring(g, x, y, where):
    """The Pashto ring, as a small square."""
    p = g.p
    d = ring_d(p)
    w = p.t
    r = (d - w) / 2
    cy = y + d / 2 if where == "above" else y - d / 2
    g.box(x - r, cy - r, x + r, cy + r, w)


def hamza_dims(w):
    """Width and height (outer) of a hamza drawn with stroke w: a square
    head open to the right, and a flat tail running down to the left."""
    hw = 2.6 * w + 30             # head width
    hh = 2.4 * w + 30             # head height
    return hw, hh, hh + 0.45 * hh


def draw_hamza(g, x, y0, w):
    """ء with its bottom edge at y0, centred on x."""
    hw, hh, H = hamza_dims(w)
    h = w / 2
    top = y0 + H - h
    mid = top - hh + w
    xl = x - hw / 2 + h
    xr = x + hw / 2 - h
    g.stroke(Path(xr, top).H(xl).V(mid).H(xr), w)
    g.stroke(Path(xr, mid).L(xl - 0.25 * hw, y0 + h), w)
    return H


def hamza_w(p):
    return 0.8 * p.t


def hamza(g, x, y, where):
    p = g.p
    H = hamza_dims(hamza_w(p))[2]
    draw_hamza(g, x, y if where == "above" else y - H, hamza_w(p))


def madda(g, x, y):
    p = g.p
    w = p.t
    y0 = y + w / 2 + 6
    g.stroke(Path(x - 120, y0).H(x - 20).V(y0 + 60).H(x + 120), w)


def decorate(g, kind, where):
    g.kind = "deco"
    try:
        _decorate(g, kind, where)
    finally:
        g.kind = "body"


def _decorate(g, kind, where):
    p = g.p
    if where == "kaf":
        # ګ: the ring sits above the kaf's sloping top stroke, the usual gap
        # clear of it all along its width
        body = [c for c, t in zip(g.contours, g.tags) if t == "body"]
        y = cv.seat_above(body, g.kaf_x, ring_d(p), p.gm, round_bottom=False)
        ring(g, g.kaf_x, y, "above")
        return
    if where == "inner":
        for scale in getattr(p, "inner_scales", (1.0, 0.94, 0.88, 0.82, 0.77, 0.72)):
            (x, yc), room = base.best_inner_place(g, kind, scale)
            if room >= 40:
                break
        w, h = base.group_size(p, kind)
        base.dots(g, kind, x, yc + h * scale / 2, "below", scale)
        return
    x, y = g.above if where == "above" else g.below
    if kind == "ring":
        ring(g, x, y, where)
    elif kind == "hamza":
        hamza(g, x, y, where)
    elif kind == "madda":
        madda(g, x, y)
    else:
        base.dots(g, kind, x, y, where)


def _ext(p, need):
    return max(p.h + JV, need / 2 + 30)


# --------------------------------------------------------------------------
# Skeletons. Each draws one form: f in isol / init / medi / fina.

def r_alef(g, f, need=0):
    p = g.p
    if f == "fina":
        g.stroke(Path(g.jr(0), p.yb).H(0).V(ASC))
    else:
        g.stroke(Path(0, 0).V(ASC))
    g.above = (0, ASC + p.gm)
    g.below = (0, -p.gm)


def r_beh(g, f, need=0):
    """Initial and medial ب ت ن ی: one tooth on the baseline."""
    p = g.p
    ext = _ext(p, need)
    top = T_INIT if f == "init" else T_MED
    if f == "init":
        g.stroke(Path(0, top).V(p.yb).H(g.jl(0, ext)))
    else:
        g.stroke(Path(g.jr(0, ext), p.yb).H(g.jl(0, ext)))
        g.stroke(Path(0, top).V(p.yb))
    g.above = (0, top + p.gm)
    g.below = (0, -p.gm)


def r_tray(g, f, need=0):
    """Isolated and final ب ت ث پ ټ: a flat tray with a tall right horn."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 430 + 1.2 * S                # wide enough for ث between the horns
    g.stroke(Path(W, 320).V(yb).H(0).V(HORN_L))
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(W))
    g.above = (W / 2, S + p.gm)
    g.below = (W / 2, -p.gm)


def r_noon(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 300 + 0.7 * S
    if f == "isol":
        g.stroke(Path(W, 300).V(DESC + h).H(0).V(NOON_L))
    else:
        g.stroke(Path(g.jr(W), yb).H(W).V(DESC + h).H(0).V(NOON_L))
    g.above = (W / 2, NOON_L - p.D / 2)      # the dot sits between the arms
    g.below = (W / 2, DESC - p.gm)


def r_yeh(g, f, need=0):
    """Isolated and final ی ي ې ئ: a square S-shape, wide and shallow."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 520 + 0.8 * S
    bottom = -200
    top = 360 + 0.2 * S
    if f == "isol":
        mid = 110 + 0.2 * S          # the head's step: always longer than a stroke
        P = Path(0.66 * W, top - h).H(0.30 * W).V(mid).H(W).V(bottom + h)
    else:
        P = Path(g.jr(W), yb).H(W).V(bottom + h)
    P.H(0).V(130)
    g.stroke(P)
    g.above = (0.48 * W, top + p.gm)
    g.below = (0.5 * W, bottom - p.gm)
    g.mark_x = 0.5 * W


def r_yehtail(g, f, need=0):
    """ۍ: ی with a short flag at the end of its bowl."""
    r_yeh(g, f, need)
    p = g.p
    g.stroke(Path(p.h, 130 - p.h).H(-150 - 0.4 * p.S))


def r_jeem(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    tb = JEEM_T - h                      # centre line of the top bar
    if f in ("init", "medi"):
        d = tb - yb                      # the 45 degree drop to the baseline
        W = d + 40
        g.stroke(Path(0, tb).H(W).L(W - d, yb).H(g.jl(0)))
        if f == "medi":
            g.stroke(Path(g.jr(W), yb).H(W - d))
        g.above = (0.5 * W, JEEM_T + p.gm)
        g.below = (0.35 * W, -p.gm)
        return
    W = tb - 110                         # the diagonal ends 110 above y = 0
    # the final form's join closes the bowl from above: it goes deeper, so
    # the three dots of چ keep their room in every weight
    deep = DEEP - (2.0 if f == "fina" else 0.6) * max(0, S - 50)
    Wb = W + 90 + 0.3 * S
    g.stroke(Path(0.18 * W, tb).H(W).L(0, tb - W).V(deep + h).H(Wb).V(deep + h + 150))
    if f == "fina":
        g.stroke(Path(g.jr(Wb), yb).H(0))
    g.above = (0.55 * W, JEEM_T + p.gm)
    g.below = (0.5 * Wb, deep - p.gm)
    g.inner = (0.55 * Wb, (deep + (yb if f == "fina" else 110)) / 2)


def r_dal(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 230 + 0.6 * S
    g.stroke(Path(0.28 * W, DAL_T - h).H(W).V(yb))
    g.stroke(Path(g.jr(W) if f == "fina" else W, yb).H(0))
    g.above = (0.6 * W, DAL_T + p.gm)
    g.below = (0.45 * W, -p.gm)


def r_reh(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 210 + 0.5 * S
    if f == "isol":
        P = Path(W, REH_T).V(REH_B + h)
    else:   # a wide join keeps the three dots of ژ off the letter before
        P = Path(g.jr(W, max(h + JV, need / 2 + 30)), yb).H(W).V(REH_B + h)
    g.stroke(P.H(0))
    g.above = (W, (REH_T if f == "isol" else S) + p.gm)
    g.below = (0.35 * W, REH_B - p.gm)


def r_waw(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    B = 200 + 1.2 * S                    # outer width of the box
    T = 330 + 0.6 * S                    # outer top of the box
    W = B + 40
    xr, xl = W - h, W - B + h
    g.box(xl, yb, xr, T - h)
    if f == "fina":
        g.stroke(Path(g.jr(xr), yb).H(xr))
    g.stroke(Path(xr, yb).V(REH_B + h).H(0))
    g.above = ((xl + xr) / 2, T + p.gm)
    g.below = (0.35 * W, REH_B - p.gm)


def _teeth(p):
    return p.S + 110


def r_seen(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    step = _teeth(p)
    xs = [0, -step, -2 * step]
    if f in ("init", "medi"):
        g.stroke(Path(g.jr(0) if f == "medi" else 0, yb).H(g.jl(xs[-1])))
        for x in xs:
            g.stroke(Path(x, T_SEEN).V(yb))
        g.above = (xs[1], T_SEEN + p.gm)
        g.below = (xs[1], -p.gm)
        return
    Wb = 300 + 0.7 * S
    g.stroke(Path(g.jr(0) if f == "fina" else 0, yb).H(xs[-1]))
    for x in xs[:-1]:
        g.stroke(Path(x, T_SEEN).V(yb))
    g.stroke(Path(xs[-1], T_SEEN).V(DESC + h).H(xs[-1] - Wb).V(NOON_L))
    g.above = (xs[1], T_SEEN + p.gm)
    g.below = (xs[1], -p.gm)


def _box_letter(g, f, top, W, tooth):
    """ص ض ط ظ: a box on the baseline; ص has a tooth after it."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    g.box(0, yb, W, top - h)
    left = 0
    if tooth:
        xt = -(S + 100)
        g.stroke(Path(0, yb).H(xt))
        left = xt
        if f in ("isol", "fina"):
            Wb = 300 + 0.7 * S
            g.stroke(Path(xt, 220).V(DESC + h).H(xt - Wb).V(NOON_L))
        else:
            g.stroke(Path(xt, 220).V(yb))
    if f in ("init", "medi"):
        g.stroke(Path(left, yb).H(g.jl(left)))
    if f in ("medi", "fina"):
        g.stroke(Path(g.jr(W), yb).H(W))
    return left


def r_sad(g, f, need=0):
    p = g.p
    W = 300 + 1.0 * p.S
    top = 320 + 0.5 * p.S
    _box_letter(g, f, top, W, tooth=True)
    g.above = (0.5 * W, top + p.gm)
    g.below = (0.5 * W, -p.gm)


def r_tah(g, f, need=0):
    p = g.p
    W = 320 + 1.0 * p.S
    top = 330 + 0.6 * p.S
    _box_letter(g, f, top, W, tooth=False)
    # a family with round corners keeps the stem off the corner's curve
    xs = max(0.3 * W, getattr(p, "corner_clear", 0))
    g.stroke(Path(xs, top - p.h).V(ASC))
    # the dot of ظ keeps a full dot gap from the stem
    g.above = (max(0.68 * W, xs + p.h + p.D / 2 + p.gm), top + p.gm)
    g.below = (0.5 * W, -p.gm)


def r_ain(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    tb = AIN_T - h
    if f in ("isol", "init"):
        W = 260 + 0.5 * S
        if f == "init":
            g.stroke(Path(W, tb).H(0).V(yb).H(W))
            g.stroke(Path(0.5 * W, yb).H(g.jl(0)))
            g.above = (0.5 * W, AIN_T + p.gm)
            g.below = (0.5 * W, -p.gm)
            return
        mid = tb - S - 110
        k = 0.7 * W
        deep = DEEP
        Wb = W + 60
        g.stroke(Path(W, tb).H(0).V(mid).H(k).L(0, mid - k).V(deep + h).H(Wb).V(deep + h + 150))
        g.above = (0.5 * W, AIN_T + p.gm)
        g.below = (0.5 * Wb, deep - p.gm)
        return
    # medial and final: a flat-topped triangle on the baseline
    at = 150 + 0.6 * S
    top = 300 + 0.6 * S - h
    g.ring(Path(0, top).H(at).L(0, yb).L(-at, top).H(0))
    if f == "medi":
        g.stroke(Path(g.jr(at), yb).H(g.jl(-at)))
        g.below = (0, -p.gm)
    else:
        g.stroke(Path(g.jr(at), yb).H(0))
        Wt = at - 40                 # the upturn stays under the triangle, clear of the join
        g.stroke(Path(0, yb).V(DEEP + h).H(Wt).V(DEEP + h + 150))
        g.below = (0.5 * Wt, DEEP - p.gm)
    g.above = (0, top + h + p.gm)


def _feh_box(p):
    W = 170 + 0.9 * p.S              # centre-line width
    top = 360 + 0.4 * p.S            # outer top
    return W, top


def r_feh(g, f, need=0):
    """Initial and medial ف ق, and isolated / final ف: a box on the baseline."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W, top = _feh_box(p)
    if f in ("init", "medi"):
        g.box(0, yb, W, top - h)
        g.stroke(Path(0, yb).H(g.jl(0)))
        if f == "medi":
            g.stroke(Path(g.jr(W), yb).H(W))
        g.above = (W / 2, top + p.gm)
        g.below = (W / 2, -p.gm)
        return
    tail = 320 + 0.5 * S
    g.box(tail, yb, tail + W, top - h)
    g.stroke(Path(tail, yb).H(0).V(HORN_L))
    if f == "fina":
        g.stroke(Path(g.jr(tail + W), yb).H(tail + W))
    g.above = (tail + W / 2, top + p.gm)
    g.below = (tail / 2, -p.gm)


def r_qaf(g, f, need=0):
    """Isolated and final ق: the box and a deep bowl under it."""
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W, top = _feh_box(p)
    Wb = 260 + 0.6 * S
    x0 = Wb                          # the box's left side, above the bowl's right arm
    g.box(x0, yb, x0 + W, top - h)
    g.stroke(Path(x0, yb).V(DESC + h).H(0).V(NOON_L))
    if f == "fina":
        g.stroke(Path(g.jr(x0 + W), yb).H(x0 + W))
    g.above = (x0 + W / 2, top + p.gm)
    g.below = (Wb / 2, DESC - p.gm)


def _kaf(g, f, gaf=False):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    stem_top = 470
    hat = ASC - h - stem_top             # 45 degrees up to the ascender
    if f in ("isol", "fina"):
        W = 420 + 0.7 * S
        xs = W
    else:
        xs = 110 + 0.5 * S
    reach = xs + hat + h + (40 if gaf else 20)   # right end of the top stroke's ink
    P = Path(xs + hat, ASC - h).L(xs, stem_top).V(yb)
    if f in ("isol", "fina"):
        P.H(0).V(HORN_L)
        g.stroke(P)
        if f == "fina":
            g.stroke(Path(g.jr(reach, 0), yb).H(xs))
        g.below = (W * 0.5, -p.gm)
        g.above = (W * 0.5, S + p.gm)
    else:
        P.H(g.jl(xs - 60))
        g.stroke(P)
        if f == "medi":
            g.stroke(Path(g.jr(reach, 0), yb).H(xs))
        g.below = (xs - 70, -p.gm)
        g.above = (xs, stem_top)
    if gaf:
        off = S + 70
        g.stroke(Path(xs + hat + 20, ASC - h + off).L(xs + 40 - 20, stem_top + off - 60 + 20))
    g.mark_x = xs + hat * 0.5
    g.kaf_x = xs + hat * 0.55       # ګ: its ring sits over the top stroke here


def r_kaf(g, f, need=0):
    _kaf(g, f)


def r_gaf(g, f, need=0):
    _kaf(g, f, gaf=True)


def r_lam(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    if f in ("init", "medi"):
        g.stroke(Path(0, ASC).V(yb).H(g.jl(0)))
        if f == "medi":
            g.stroke(Path(g.jr(0), yb).H(0))
        g.above = (0, ASC + p.gm)
        g.below = (0, -p.gm)
        return
    W = 300 + 0.7 * S
    if f == "isol":
        g.stroke(Path(W, ASC).V(DESC + h).H(0).V(NOON_L))
    else:
        g.stroke(Path(W, ASC).V(DESC + h).H(0).V(NOON_L))
        g.stroke(Path(g.jr(W), yb).H(W))
    g.above = (W, ASC + p.gm)
    g.below = (W / 2, DESC - p.gm)


def r_meem(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 180 + 0.9 * S
    if f in ("init", "medi"):
        # hangs from the baseline, so it never looks like the ف box above it
        bottom = -(200 + 0.5 * S)
        g.box(0, yb, W, bottom + h)
        g.stroke(Path(0, yb).H(g.jl(0)))
        if f == "medi":
            g.stroke(Path(g.jr(W), yb).H(W))
        g.above = (W / 2, S + p.gm)
        g.below = (W / 2, bottom - p.gm)
        return
    top = 260 + 0.6 * S
    g.box(0, yb, W, top - h)
    g.stroke(Path(0, yb).V(DEEP + h))
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(W))
    g.above = (W / 2, top + p.gm)
    g.below = (0, DEEP - p.gm)


def r_heh(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    if f in ("isol", "fina"):
        W = 230 + 0.9 * S
        top = 360 + 0.4 * S
        g.box(0, yb, W, top - h)
        if f == "fina":
            g.stroke(Path(g.jr(W), yb).H(W))
        g.above = (W / 2, top + p.gm)
        g.below = (W / 2, -p.gm)
        return
    if f == "init":
        W = 300 + 1.0 * S
        top = 360 + 0.4 * S
        g.box(0, yb, W, top - h)
        g.stroke(Path(W / 2, top - h).V(yb))
        g.stroke(Path(0, yb).H(g.jl(0)))
        g.above = (W / 2, top + p.gm)
        g.below = (W / 2, -p.gm)
        return
    W = 170 + 0.9 * S
    top = 260 + 0.4 * S
    bottom = -(170 + 0.4 * S)
    g.box(0, yb, W, top - h)
    g.box(0, yb, W, bottom + h)
    g.stroke(Path(g.jr(W), yb).H(g.jl(0)))
    g.above = (W / 2, top + p.gm)
    g.below = (W / 2, bottom - p.gm)


def r_lamalef(g, f, need=0):
    p = g.p
    S, h, yb = p.S, p.h, p.yb
    W = 260 + 0.8 * S
    g.stroke(Path(W, ASC).V(yb).H(0).V(ASC))
    if f == "fina":
        g.stroke(Path(g.jr(W), yb).H(W))
    g.above = (0, ASC + p.gm)
    g.below = (0, -p.gm)
    g.mark_x = W / 2


def r_hamza(g, f, need=0):
    p = g.p
    draw_hamza(g, 0, 0, 0.85 * p.S)
    g.above = (0, 420 + p.gm)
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
    name = letter.rasm_for(f)
    if name == "beh" and f in ("isol", "fina"):
        name = "tray"
    (r_tray if name == "tray" else RASM[name])(g, f, base.need_of(p, deco))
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
# Digits: square, on the same grid

def _dg(p):
    return G(p), p.S, p.h, DIGIT


def d0_persian(p):
    g, S, h, H = _dg(p)
    r = 70 + 0.25 * S
    g.box(-r + h * 0.6, 0.42 * H - r, r - h * 0.6, 0.42 * H + r, 0.8 * S)
    return g


def d0_arabic(p):
    g, S, h, H = _dg(p)
    g.dot(0, 0.42 * H, 0.9 * p.D)
    return g


def d1(p):
    g, S, h, H = _dg(p)
    g.stroke(Path(0, 0).V(H))
    return g


def d2(p):
    g, S, h, H = _dg(p)
    g.stroke(Path(0, 0).V(H - 170).H(170 + 0.4 * S).V(H))
    return g


def d3(p):
    g, S, h, H = _dg(p)
    step = 110 + 0.6 * S
    g.stroke(Path(0, 0).V(H - 170).H(2 * step).V(H))
    g.stroke(Path(step, H - 170).V(H - 50))
    return g


def d4_persian(p):
    g, S, h, H = _dg(p)
    W = 240 + 0.6 * S
    m1 = H - h - S - 90             # each step is a stroke plus a clear gap
    m2 = m1 - S - 90
    g.stroke(Path(W, 0).V(H))
    g.stroke(Path(W, H - h).H(0.1 * W).V(m1).H(0.6 * W))
    g.stroke(Path(0.6 * W, m1).H(0).V(m2).H(W))
    return g


def d4_arabic(p):
    g, S, h, H = _dg(p)
    W = 260 + 0.6 * S
    m = 0.55 * H
    g.stroke(Path(W, H - h).H(0).V(m).H(0.62 * W))
    g.stroke(Path(0.62 * W, m).H(0).V(h).H(W))
    return g


def d5_persian(p):
    g, S, h, H = _dg(p)
    W = 260 + 0.7 * S
    top = 0.62 * H
    g.box(0, h, W, top - h)
    g.stroke(Path(W / 2, top + 40).V(top - h - 0.6 * S - 30))
    return g


def d5_arabic(p):
    g, S, h, H = _dg(p)
    W = 220 + 0.7 * S
    g.box(0, 0.12 * H + h, W, 0.62 * H - h)
    return g


def d6_persian(p):
    g, S, h, H = _dg(p)
    W = 230 + 0.6 * S
    g.stroke(Path(0, 0.66 * H).V(H - h).H(W).L(0.25 * W, 0))
    return g


def d6_arabic(p):
    g, S, h, H = _dg(p)
    W = 230 + 0.6 * S
    g.stroke(Path(0, H - h).H(W).V(0))
    return g


def d7(p):
    g, S, h, H = _dg(p)
    W = 300 + 0.6 * S
    g.stroke(Path(0, H).L(W / 2 - 30, h).H(W / 2 + 30).L(W, H))
    return g


def d8(p):
    g, S, h, H = _dg(p)
    W = 300 + 0.6 * S
    g.stroke(Path(0, 0).L(W / 2 - 30, H - h).H(W / 2 + 30).L(W, 0))
    return g


def d9(p):
    g, S, h, H = _dg(p)
    W = 230 + 0.7 * S
    g.box(0, 0.48 * H, W, H - h)
    g.stroke(Path(W, 0.48 * H).V(0))
    return g


PERSIAN_DIGITS = [d0_persian, d1, d2, d3, d4_persian, d5_persian, d6_persian, d7, d8, d9]
ARABIC_DIGITS = [d0_arabic, d1, d2, d3, d4_arabic, d5_arabic, d6_arabic, d7, d8, d9]


# --------------------------------------------------------------------------
# Punctuation

def _sq(g, x, y, s):
    g.dot(x, y, s)


def p_period(p):
    g = G(p)
    _sq(g, 0, p.D / 2, p.D)
    return g


def _comma(g, x, y, s=1):
    """Arabic comma: a square with a short tail going up and right.
    s = -1 turns it half round: the tail hangs down and to the left."""
    p = g.p
    D = p.D
    _sq(g, x, y, D)
    g.stroke(Path(x - s * (D / 2 - p.h * 0.8), y + s * (D / 2 - 1)).V(y + s * (D / 2 + 0.8 * D))
             .H(x + s * (D / 2 + 20)), 0.75 * p.S)


def p_comma(p):
    g = G(p)
    _comma(g, 0, p.D / 2)
    return g


def p_semicolon(p):
    g = G(p)
    _comma(g, 0, 330)
    _sq(g, 0, p.D / 2, p.D)
    return g


def p_colon(p):
    g = G(p)
    _sq(g, 0, p.D / 2, p.D)
    _sq(g, 0, 380, p.D)
    return g


def p_exclam(p):
    g = G(p)
    _sq(g, 0, p.D / 2, p.D)
    g.stroke(Path(0, p.D + 90).V(DIGIT), 0.9 * p.S + 10)
    return g


def p_question(p):
    """Arabic question mark: the Latin one mirrored."""
    g = G(p)
    S, h = p.S, p.h
    W = 230 + 0.5 * S
    _sq(g, 0, p.D / 2, p.D)
    g.stroke(Path(0, p.D + 90).V(390).H(-W / 2).V(DIGIT - h).H(W / 2).V(DIGIT - h - 1.2 * S - 40))
    return g


def p_percent(p):
    g = G(p)
    s = 0.8 * p.D
    _sq(g, -150, 540, s)
    _sq(g, 150, 100, s)
    g.stroke(Path(-170, 0).L(170, DIGIT), 0.8 * p.S)
    return g


def p_decimal(p):
    g = G(p)
    g.stroke(Path(40, 160).L(-40, -40), 0.9 * p.S)
    return g


def p_thousands(p):
    g = G(p)
    g.stroke(Path(40, 500).L(-40, 300), 0.9 * p.S)
    return g


def p_hyphen(p):
    g = G(p)
    g.stroke(Path(-120, 280).H(120))
    return g


def p_slash(p):
    g = G(p)
    g.stroke(Path(-150, -60).L(150, DIGIT + 40))
    return g


def _bracket(p, sign, inner):
    g = G(p)
    w = 90 + 0.3 * p.S
    g.stroke(Path(sign * w, DIGIT + 60).H(0).V(-140).H(sign * w))
    if inner:
        pass
    return g


def p_paren_left(p):
    return _bracket(p, 1, False)


def p_paren_right(p):
    return _bracket(p, -1, False)


def p_bracket_left(p):
    g = _bracket(p, 1, True)
    g.stroke(Path(0, DIGIT + 60 - p.S - 40).H(40))
    return g


def p_bracket_right(p):
    g = _bracket(p, -1, True)
    g.stroke(Path(0, DIGIT + 60 - p.S - 40).H(-40))
    return g


def _guill(p, sign, n=2):
    g = G(p)
    for dx in (0, 150 + 0.4 * p.S)[:n]:
        x = sign * dx
        g.stroke(Path(x + sign * 110, 440).L(x, 280).L(x + sign * 110, 120), 0.85 * p.S)
    return g


def p_guill_left(p):
    return _guill(p, 1)


def p_guill_right(p):
    return _guill(p, -1)


# --- General Punctuation: dashes, quotes, ellipsis, single guillemets, ۔ ---

QUOTE_TOP = DIGIT   # quotes hang from the height of the digits


def p_endash(p):
    g = G(p)
    g.stroke(Path(-240, 280).H(240))
    return g


def p_emdash(p):
    g = G(p)
    g.stroke(Path(-480, 280).H(480))
    return g


def _quote(p, n, s):
    """n commas side by side; s = 1 opening (‘ square below), -1 closing (’)."""
    g = G(p)
    D = p.D
    step = D + 20 + 0.375 * p.S + p.gd + 60     # the next square clears the tail
    for i in range(n):
        x = i * step
        if s > 0:
            _comma(g, x, QUOTE_TOP - 1.3 * D - 0.375 * p.S)
        else:
            _comma(g, x + D + 20, QUOTE_TOP - D / 2, -1)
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
    for i in range(3):
        _sq(g, i * 2 * p.D, p.D / 2, p.D)
    return g


def p_single_guill_left(p):
    return _guill(p, 1, 1)


def p_single_guill_right(p):
    return _guill(p, -1, 1)


def p_full_stop(p):
    """Arabic full stop ۔ : a short bar of the full stroke lying on the
    baseline (Inline draws it as a ribbon, like its hyphen)."""
    g = G(p)
    g.stroke(Path(0, p.S / 2).H(1.8 * p.D))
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


# --------------------------------------------------------------------------
# Harakat: flat bars and small squares

def _mark(p):
    return G(p), p.t


def m_fatha(p):
    g, w = _mark(p)
    g.stroke(Path(-90, 0).H(90), w)
    return g


def m_two_fatha(p):
    g, w = _mark(p)
    g.stroke(Path(-90, 0).H(90), w)
    g.stroke(Path(-90, w + 40).H(90), w)
    return g


def _damma_half(w):
    """Half width of the damma's loop (centre line): its counter stays
    60 units wide in every weight, so the loop never fills in."""
    return 0.5 * w + 30


def _damma(g, x, w):
    """A square loop (counter 60 x 70) with its right side running on down
    into a foot that turns back under the loop, 40 units below it."""
    half = _damma_half(w)
    g.box(x - half, 0, x + half, 70 + w, w)
    g.stroke(Path(x + half, w / 2).V(-(w + 40)).H(x - half), w)


def m_damma(p):
    g, w = _mark(p)
    _damma(g, 0, w)
    return g


def m_dammatan(p):
    g, w = _mark(p)
    step = 2 * _damma_half(w) + w + 50     # 50 units between the two loops
    _damma(g, -step / 2, w)
    _damma(g, step / 2, w)
    return g


def m_sukun(p):
    g, w = _mark(p)
    r = 55 + w / 2
    g.box(-r, 0, r, 2 * r, w)
    return g


def m_shadda(p):
    g, w = _mark(p)
    g.stroke(Path(-110, 110).V(w / 2).H(110).V(110), w)
    g.stroke(Path(0, w / 2).V(90), w)
    return g


def m_super_alef(p):
    g, w = _mark(p)
    g.stroke(Path(0, 0).V(190), w)
    return g


def m_hamza(p):
    g, w = _mark(p)
    draw_hamza(g, 0, 0, hamza_w(p))
    return g


def m_madda(p):
    g, w = _mark(p)
    madda(g, 0, -w / 2 - 6)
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
