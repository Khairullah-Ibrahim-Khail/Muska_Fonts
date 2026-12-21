"""Muska: a square-cornered, monoline Pashto typeface drawn from skeletons.

Every letter is a set of straight strokes on one skeleton. Only the stroke
width S changes between weights; counters and joins are written as
"S + fixed amount", so the letters widen as they get bolder, like a real
weight family, and every weight interpolates.

Coordinates: font units, 1000 per em, x to the right, y up, baseline y = 0.
Arabic script runs right to left, so a letter's "right" side is where it
joins the letter before it and its "left" side joins the letter after it.
"""
from . import geometry as geo

# ---------------------------------------------------------------------------
# Vertical metrics: OUTER edges in font units, identical in every weight.
# Thicker weights grow inwards, so heights never change.
TOOTH = 250       # top of teeth (ب ت س ...)
SEEN_TOOTH = 230  # teeth of س ش ښ
LOW = 170         # top of the small upturn at the end of a bowl
LOOP = 310        # top of loops (ف ق و)
LOOP_M = 300      # meem loop
LOOP_S = 290      # wide loops of ص ط
LOOP_H = 320      # heh loop
DAL = 340         # top of د
HEAD = 360        # top of the ح head
HEAD_A = 330      # top of the ع head
MED_A = 300       # medial ع
ASC = 700         # alef, lam, kaf and ط stems
REH_TOP = 190     # top of isolated ر
REH_BOT = -220    # bottom of ر ز و
NOON_BOT = -240   # bottom of the ن ق ل س ص bowls
YEH_BOT = -190    # bottom of the ی bowl
DESC = -290       # bottom of the ح ع م deep strokes
MEEM_LOW = -200   # bottom of the medial meem loop
DIGIT = 620       # height of digits

JV = 60   # visible joining stroke beyond a letter's body (each side)
TC = 100  # counter between teeth


class Params:
    """Everything that depends on the weight (stroke width S)."""

    def __init__(self, S):
        self.S = S
        self.h = S / 2
        self.B = S / 2            # centre line of the baseline stroke
        self.D = 0.6 * S + 55     # square dot size
        self.g = 26 + 0.2 * S     # gap between dots, and dot to letter
        self.t = 0.4 * S + 18     # thin stroke: hamza, ring, harakat
        self.sb = 40 + 0.3 * S    # side bearing on a non-joining side
        self.gm = 40 + 0.2 * S    # gap between letter and harakat

    def top(self, y):
        """Centre line of a horizontal stroke whose top edge is at y."""
        return y - self.h

    def bot(self, y):
        """Centre line of a horizontal stroke whose bottom edge is at y."""
        return y + self.h


class G:
    """A glyph under construction: a list of drawing primitives.

    Primitives are rendered into outlines later by a family's style, once
    the joining edges are known, so one skeleton serves every family.
    """

    def __init__(self, p):
        self.p = p
        self.prims = []
        self.edge_l = None   # x where the joining stroke leaves on the left
        self.edge_r = None   # x where the joining stroke arrives on the right
        self.above = None    # (x, y): bottom-centre of dots above
        self.below = None    # (x, y): top-centre of dots below
        self.inner = None    # (x, y): centre of dots inside a bowl
        self.mark_x = None   # x for harakat; defaults to the dots' x

    def line(self, pts, caps=("sq", "sq"), w=None):
        self.prims.append(("line", [tuple(q) for q in pts], tuple(caps), w or self.p.S))

    def loop(self, pts, w=None):
        self.prims.append(("loop", [tuple(q) for q in pts], w or self.p.S))

    def box(self, x0, y0, x1, y1):
        self.prims.append(("box", (x0, y0, x1, y1)))

    def poly(self, pts):
        self.prims.append(("poly", [tuple(q) for q in pts]))

    def dot(self, cx, cy, size):
        self.prims.append(("dot", (cx, cy), size))

    # joining helpers: a stroke at centre x leaves/arrives JV beyond its edge
    def jl(self, x, ext=None):
        self.edge_l = x - (ext if ext is not None else self.p.h + JV)
        return self.edge_l

    def jr(self, x, ext=None):
        self.edge_r = x + (ext if ext is not None else self.p.h + JV)
        return self.edge_r


# ---------------------------------------------------------------------------
# Dots, rings, hamza, madda

def group_size(p, kind):
    """(width, height) of a decoration."""
    D, g = p.D, p.g
    if kind == 1:
        return D, D
    if kind == 2:
        return 2 * D + g, D
    if kind == "2v":
        return D, 2 * D + g
    if kind == 3:
        return 2 * D + g, 2 * D + g
    if kind == "ring":
        r = ring_size(p)
        return r, r
    if kind == "hamza":
        return hamza_size(p)
    if kind == "madda":
        return 150 + p.t, 2 * p.t + 30
    raise ValueError(kind)


def dots(g, n, x, y, where):
    """n dots. y is the edge nearest the letter (bottom when above)."""
    p = g.p
    D, s = p.D, p.D + p.g
    up = where == "above"

    def put(cx, row):  # row 0 is nearest the letter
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
    elif n == 3:  # two nearest the letter, one further: ∴ above, ∵ below
        put(x - s / 2, 0)
        put(x + s / 2, 0)
        put(x, 1)
    else:
        raise ValueError(n)


def ring_size(p):
    return 0.5 * p.S + 110


def ring(g, x, y, where):
    """Hollow square ring (the Pashto ring of ټ ډ ړ ګ ڼ)."""
    p = g.p
    r = ring_size(p)
    w = 0.35 * p.S + 12
    c = (r - w) / 2
    yc = y + r / 2 if where == "above" else y - r / 2
    g.loop([(x - c, yc - c), (x + c, yc - c), (x + c, yc + c), (x - c, yc + c)], w)


def hamza_dims(p, big=False):
    t = p.S if big else p.t
    c = 50 if big else 32          # height of each counter
    cw = 62 if big else 46         # inner width
    tail = 120 if big else 52      # tail reaching left past the head
    return t, c, cw, tail


def hamza_size(p, big=False):
    t, c, cw, tail = hamza_dims(p, big)
    return 2 * t + cw + tail, 3 * t + 2 * c


def hamza(g, x, y, where, big=False):
    """Square hamza: a head open to the right and a tail sweeping left."""
    p = g.p
    t, c, cw, tail = hamza_dims(p, big)
    W, H = hamza_size(p, big)
    left = x - W / 2 + tail
    bottom = y if where == "above" else y - H
    x0, x1 = left + t / 2, left + t + cw + t / 2
    y0 = bottom + t / 2
    y1 = bottom + t + c + t / 2
    y2 = bottom + H - t / 2
    g.line([(x1, y2), (x0, y2), (x0, y1), (x1, y1), (x1, y0), (x0 - tail, y0)], w=t)


def madda(g, x, y, where="above"):
    """Stepped square madda."""
    p = g.p
    t = p.t
    a = 75
    y0 = y + t / 2 if where == "above" else y - 1.5 * t - 30
    y1 = y0 + t + 30
    g.line([(x - a, y0), (x, y0), (x, y1), (x + a, y1)], w=t)


def decorate(g, kind, where):
    """Place one decoration on a drawn letter, using its anchors."""
    p = g.p
    if where == "inner":
        x, yc = g.inner
        w, h = group_size(p, kind)
        dots(g, kind, x, yc + h / 2, "below")
        return
    x, y = g.above if where == "above" else g.below
    if kind == "ring":
        ring(g, x, y, where)
    elif kind == "hamza":
        hamza(g, x, y, where)
    elif kind == "madda":
        madda(g, x, y, where)
    else:
        dots(g, kind, x, y, where)


# ---------------------------------------------------------------------------
# Letter skeletons ("rasm"). Each takes the glyph, the form and `need`: the
# widest decoration this letter carries, so narrow forms can make room.

def tick(p, yb):
    """End of a deep bowl's upturn: always stops well below the baseline
    stroke, so it can never touch the joining stroke of the letter before."""
    return min(yb + p.S + 70, -p.h - 60)


def r_alef(g, f, need=0):
    p = g.p
    x = 0
    if f == "fina":
        g.line([(g.jr(x), p.B), (x, p.B), (x, p.top(ASC))], caps=("bt", "sq"))
    else:
        g.line([(x, p.B), (x, p.top(ASC))])
    g.above = (x, ASC + p.g)
    g.below = (x, -p.g)


def r_beh(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    tT = p.top(TOOTH)
    ext = max(h + JV, need / 2 + 20)
    if f == "isol":
        x0, x1 = h, h + S + 330
        g.line([(x1, tT), (x1, B), (x0, B), (x0, p.top(LOW))])
        xc = (x0 + x1) / 2
        g.above, g.below = (xc, LOW + p.g), (xc, -p.g)
    elif f == "fina":
        x0, x1 = h, h + S + 290
        g.line([(g.jr(x1), B), (x0, B), (x0, p.top(LOW))], caps=("bt", "sq"))
        g.line([(x1, B), (x1, tT)], caps=("bt", "sq"))
        xc = (x0 + x1) / 2
        g.above, g.below = (xc, LOW + p.g), (xc, -p.g)
    elif f == "init":
        x0 = 0
        g.line([(x0, tT), (x0, B), (g.jl(x0, ext), B)], caps=("sq", "bt"))
        g.above, g.below = (x0, TOOTH + p.g), (x0, -p.g)
    else:  # medi
        x0 = 0
        g.line([(g.jr(x0, ext), B), (g.jl(x0, ext), B)], caps=("bt", "bt"))
        g.line([(x0, B), (x0, tT)], caps=("bt", "sq"))
        g.above, g.below = (x0, TOOTH + p.g), (x0, -p.g)


def r_noon(g, f, need=0):
    """Isolated and final ن: a deep square cup."""
    p = g.p
    S, h, B = p.S, p.h, p.B
    x0, x1 = h, h + S + 250
    yb = p.bot(NOON_BOT)
    tail = [(x1, yb), (x0, yb), (x0, p.top(LOW + 30))]
    if f == "fina":
        g.line([(g.jr(x1), B), (x1, B)] + tail, caps=("bt", "sq"))
    else:
        g.line([(x1, p.top(TOOTH))] + tail)
    xc = (x0 + x1) / 2
    g.above = (xc, NOON_BOT + S + 70)
    g.below = (xc, NOON_BOT - p.g)


def r_yeh(g, f, need=0, tail=False):
    """Isolated and final ی: square S-head over a wide bowl."""
    p = g.p
    S, h, B = p.S, p.h, p.B
    x0 = h
    x2 = x0 + S + 340
    x1 = x2 - S - 110
    yb = p.bot(YEH_BOT)
    end = [(x2, yb), (x0, yb), (x0, p.top(LOW))]
    if tail:  # ۍ: the end turns back into a short tail
        end.append((x0 - 130, p.top(LOW)))
    if f == "fina":
        g.line([(g.jr(x2), B), (x2, B)] + end, caps=("bt", "sq"))
        g.above = ((x0 + x2) / 2, S + p.g)
    else:
        yT = p.top(300)
        g.line([(x2, yT), (x1, yT), (x1, B), (x2, B)] + end)
        g.above = ((x1 + x2) / 2, 300 + p.g)
    g.below = ((x0 + x2) / 2, YEH_BOT - p.g)
    g.mark_x = (x0 + x2) / 2


def r_yehtail(g, f, need=0):
    r_yeh(g, f, need, tail=True)


def r_jeem(g, f, need=0):
    """ح family: a flat head with a beak, and a deep bowl when it ends a word."""
    p = g.p
    S, h, B = p.S, p.h, p.B
    yH = p.top(HEAD)
    if f in ("init", "isol"):
        x0 = 0 if f == "init" else h
        xr = x0 + 190 + 0.5 * S
        head = [(xr, yH), (x0, yH)]
    else:
        x0 = 0 if f == "medi" else h
        inner = max(130, need + 50) if f == "fina" else 130
        xm = x0 + S + inner
        xr = xm + 70
        head = [(xr, yH), (x0, yH)]
        g.line([(g.jr(xm), B), (xm, B), (xm, yH)], caps=("bt", "bt"))
    if f in ("init", "medi"):
        g.line(head + [(x0, B), (g.jl(x0), B)], caps=("sq", "bt"))
        xc = (x0 + xr) / 2 if f == "init" else (x0 + xm) / 2
        g.above, g.below = (xc, HEAD + p.g), (xc, -p.g)
    else:
        yb = p.bot(DESC)
        x2 = max(xr, x0 + S + 300)
        g.line(head + [(x0, yb), (x2, yb), (x2, tick(p, yb))])
        xin = xm if f == "fina" else x2
        g.inner = ((x0 + xin) / 2, (DESC + HEAD) / 2)
        g.above = ((x0 + xr) / 2, HEAD + p.g)
        g.below = ((x0 + x2) / 2, DESC - p.g)


def r_dal(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    x0 = h
    x1 = x0 + 190
    xa = x1 - 90 - 0.5 * S
    g.line([(xa, p.top(DAL)), (x1, p.top(DAL)), (x1, B), (x0, B)])
    if f == "fina":
        g.line([(g.jr(x1), B), (x1, B)], caps=("bt", "bt"))
    g.above = ((xa + x1) / 2, DAL + p.g)
    g.below = ((x0 + x1) / 2, -p.g)


def r_reh(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    x0 = h
    x1 = x0 + 150 + 0.5 * S
    yb = p.bot(REH_BOT)
    if f == "fina":
        g.line([(g.jr(x1), B), (x1, B), (x1, yb), (x0, yb)], caps=("bt", "sq"))
        g.above = (x1, S + p.g)
    else:
        g.line([(x1, p.top(REH_TOP)), (x1, yb), (x0, yb)])
        g.above = (x1, REH_TOP + p.g)
    g.below = ((x0 + x1) / 2, REH_BOT - p.g)


def r_waw(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    x0 = h
    xl = x0 + 120
    xr = xl + S + 110
    yL = p.top(LOOP)
    g.loop([(xl, B), (xr, B), (xr, yL), (xl, yL)])
    g.line([(xr, B), (xr, p.bot(REH_BOT)), (x0, p.bot(REH_BOT))], caps=("bt", "sq"))
    if f == "fina":
        g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
    g.above = ((xl + xr) / 2, LOOP + p.g)
    g.below = ((x0 + xr) / 2, REH_BOT - p.g)


def r_seen(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    yt = p.top(SEEN_TOOTH)
    step = S + TC
    if f in ("init", "medi"):
        xc = 0
    else:
        x0 = h
        xc = x0 + S + 260
    xb, xa = xc + step, xc + 2 * step
    if f in ("init", "isol"):
        end = (g.jl(xc), B) if f == "init" else (xc, B)
        g.line([(xa, yt), (xa, B), end], caps=("sq", "bt"))
    else:
        end = (g.jl(xc), B) if f == "medi" else (xc, B)
        g.line([(g.jr(xa), B), end], caps=("bt", "bt"))
        g.line([(xa, B), (xa, yt)], caps=("bt", "sq"))
    g.line([(xb, B), (xb, yt)], caps=("bt", "sq"))
    if f in ("init", "medi"):
        g.line([(xc, B), (xc, yt)], caps=("bt", "sq"))
    else:
        yb = p.bot(NOON_BOT)
        g.line([(xc, yt), (xc, yb), (x0, yb), (x0, p.top(LOW + 30))])
    g.above = (xb, SEEN_TOOTH + p.g)
    g.below = (xb, -p.g)


def r_sad(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    if f in ("init", "medi"):
        xt = 0
    else:
        x0 = h
        xt = x0 + S + 260
    xl = xt + S + 80
    xr = xl + S + 230
    yS = p.top(LOOP_S)
    g.loop([(xl, B), (xr, B), (xr, yS), (xl, yS)])
    g.line([(xl, B), (xt, B)], caps=("bt", "bt"))
    if f in ("init", "medi"):
        g.line([(xt, p.top(TOOTH)), (xt, B), (g.jl(xt), B)], caps=("sq", "bt"))
    else:
        yb = p.bot(NOON_BOT)
        g.line([(xt, p.top(TOOTH)), (xt, yb), (x0, yb), (x0, p.top(LOW + 30))])
    if f in ("medi", "fina"):
        g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
    g.above = ((xl + xr) / 2, LOOP_S + p.g)
    g.below = ((xl + xr) / 2, -p.g)


def r_tah(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    xl = 0 if f in ("init", "medi") else h
    xr = xl + S + 230
    yS = p.top(LOOP_S)
    xs = xl + 0.3 * (xr - xl)
    g.loop([(xl, B), (xr, B), (xr, yS), (xl, yS)])
    g.line([(xs, yS), (xs, p.top(ASC))], caps=("bt", "sq"))
    if f in ("init", "medi"):
        g.line([(xl, B), (g.jl(xl), B)], caps=("bt", "bt"))
    if f in ("medi", "fina"):
        g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
    dx = max((xs + xr) / 2 + 20, xs + h + p.g + p.D / 2)
    g.above = (dx, LOOP_S + p.g)
    g.below = ((xl + xr) / 2, -p.g)
    g.mark_x = xs


def r_ain(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    yb = p.bot(DESC)
    if f in ("init", "isol"):
        x0 = 0 if f == "init" else h
        yT = p.top(HEAD_A)
        xh = x0 + 190 + 0.3 * S
        g.line([(xh, yT), (x0, yT), (x0, B), (x0 + 150 + 0.3 * S, B)])
        if f == "init":
            g.line([(x0, B), (g.jl(x0), B)], caps=("bt", "bt"))
        else:
            g.line([(x0, B), (x0, yb), (x0 + S + 280, yb), (x0 + S + 280, tick(p, yb))],
                   caps=("bt", "sq"))
        g.above = ((x0 + xh) / 2, HEAD_A + p.g)
        g.below = ((x0 + xh) / 2, (-p.g if f == "init" else DESC - p.g))
        return
    # medial and final: a small open-topped funnel sitting on the baseline
    xa = 0 if f == "medi" else h + 60
    xb = xa + S + 90
    d = 70
    yt = p.top(MED_A)
    g.loop([(xa, B), (xb, B), (xb + d, yt), (xa - d, yt)])
    ext = max(h + JV, d + h + 30)
    g.line([(g.jr(xb, ext), B), (xb, B)], caps=("bt", "bt"))
    if f == "medi":
        g.line([(xa, B), (g.jl(xa, ext), B)], caps=("bt", "bt"))
    else:
        x2 = xb + d + 90
        g.line([(xa, B), (xa, yb), (x2, yb), (x2, tick(p, yb))], caps=("bt", "sq"))
    g.above = ((xa + xb) / 2, MED_A + p.g)
    g.below = ((xa + xb) / 2, (-p.g if f == "medi" else DESC - p.g))


def r_feh(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    yF = p.top(LOOP)
    if f in ("init", "medi"):
        xl = 0
    else:
        x0 = h
        xl = x0 + 300
    xr = xl + S + 120
    g.loop([(xl, B), (xr, B), (xr, yF), (xl, yF)])
    if f in ("init", "medi"):
        g.line([(xl, B), (g.jl(xl), B)], caps=("bt", "bt"))
    else:
        g.line([(xl, B), (x0, B), (x0, p.top(LOW))], caps=("bt", "sq"))
    if f in ("medi", "fina"):
        g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
    g.above = ((xl + xr) / 2, LOOP + p.g)
    g.below = ((xl + xr) / 2, -p.g)


def r_qaf(g, f, need=0):
    """Isolated and final ق: the loop drops into a deep cup."""
    p = g.p
    S, h, B = p.S, p.h, p.B
    yF = p.top(LOOP)
    x0 = h
    xr = x0 + S + 300
    xl = xr - S - 120
    g.loop([(xl, B), (xr, B), (xr, yF), (xl, yF)])
    yb = p.bot(NOON_BOT)
    g.line([(xr, B), (xr, yb), (x0, yb), (x0, p.top(LOW + 30))], caps=("bt", "sq"))
    if f == "fina":
        g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
    g.above = ((xl + xr) / 2, LOOP + p.g)
    g.below = ((x0 + xr) / 2, NOON_BOT - p.g)


def _kaf(g, f, flags):
    p = g.p
    S, h, B = p.S, p.h, p.B
    L = 250
    yS = p.top(ASC)
    flag_reach = L + 0.71 * h + 40   # base must reach past the flag
    if f in ("init", "medi"):
        xs = 0
    else:
        x0 = h
        xs = x0 + max(S + 330, flag_reach + 60)
    if f in ("init", "medi"):
        g.line([(xs, yS), (xs, B), (g.jl(xs, max(h + JV, flag_reach)), B)], caps=("sq", "bt"))
    else:
        g.line([(xs, yS), (xs, B), (x0, B), (x0, p.top(LOW))])
    if f in ("medi", "fina"):
        g.line([(g.jr(xs), B), (xs, B)], caps=("bt", "bt"))
    for k in range(flags):
        y = yS - k * (S + 70)
        g.line([(xs, y), (xs - L, y - L)], caps=("bt", "sq"))
    g.above = (xs - L / 2, ASC + p.g)
    g.below = (xs - L / 2 - 20, -p.g)
    g.mark_x = xs


def r_kaf(g, f, need=0):
    _kaf(g, f, 1)


def r_gaf(g, f, need=0):
    _kaf(g, f, 2)


def r_lam(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    if f in ("init", "medi"):
        x1 = 0
        g.line([(x1, p.top(ASC)), (x1, B), (g.jl(x1), B)], caps=("sq", "bt"))
        if f == "medi":
            g.line([(g.jr(x1), B), (x1, B)], caps=("bt", "bt"))
        g.above, g.below = (x1, ASC + p.g), (x1, -p.g)
        return
    x0 = h
    x1 = x0 + S + 250
    yb = p.bot(NOON_BOT)
    g.line([(x1, p.top(ASC)), (x1, yb), (x0, yb), (x0, p.top(LOW + 30))])
    if f == "fina":
        g.line([(g.jr(x1), B), (x1, B)], caps=("bt", "bt"))
    g.above = (x1, ASC + p.g)
    g.below = ((x0 + x1) / 2, NOON_BOT - p.g)


def r_meem(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    if f in ("init", "medi"):
        # the loop hangs below the baseline, as in Naskh
        xl = 0
        xr = xl + S + 140
        g.loop([(xl, B), (xr, B), (xr, p.bot(MEEM_LOW)), (xl, p.bot(MEEM_LOW))])
        g.line([(xl, B), (g.jl(xl), B)], caps=("bt", "bt"))
        if f == "medi":
            g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
        g.above = ((xl + xr) / 2, S + p.g)
        g.below = ((xl + xr) / 2, MEEM_LOW - p.g)
        return
    xl = h
    xr = xl + S + 140
    yM = p.top(LOOP_M)
    g.loop([(xl, B), (xr, B), (xr, yM), (xl, yM)])
    g.line([(xl, B), (xl, p.bot(DESC))], caps=("bt", "sq"))
    if f == "fina":
        g.line([(g.jr(xr), B), (xr, B)], caps=("bt", "bt"))
    g.above = ((xl + xr) / 2, LOOP_M + p.g)
    g.below = (xl, DESC - p.g)


def r_heh(g, f, need=0):
    p = g.p
    S, h, B = p.S, p.h, p.B
    if f == "init":  # ھ: one box, two counters
        x0 = 0
        x1 = x0 + S + 90
        x2 = x1 + S + 90
        y = p.top(350)
        g.loop([(x0, B), (x2, B), (x2, y), (x0, y)])
        g.line([(x1, B), (x1, y)], caps=("bt", "bt"))
        g.line([(x0, B), (g.jl(x0), B)], caps=("bt", "bt"))
        g.above, g.below = ((x0 + x2) / 2, 350 + p.g), ((x0 + x2) / 2, -p.g)
        return
    if f == "medi":  # one counter above the line, one below
        x0 = 0
        x1 = x0 + S + 120
        yt, yb = p.top(330), p.bot(-200)
        g.loop([(x0, yb), (x1, yb), (x1, yt), (x0, yt)])
        g.line([(g.jr(x1), B), (g.jl(x0), B)], caps=("bt", "bt"))
        g.above, g.below = ((x0 + x1) / 2, 330 + p.g), ((x0 + x1) / 2, -200 - p.g)
        return
    x0 = h
    x1 = x0 + S + 150
    y = p.top(LOOP_H)
    g.loop([(x0, B), (x1, B), (x1, y), (x0, y)])
    if f == "fina":
        g.line([(g.jr(x1), B), (x1, B)], caps=("bt", "bt"))
    g.above, g.below = ((x0 + x1) / 2, LOOP_H + p.g), ((x0 + x1) / 2, -p.g)


def r_lamalef(g, f, need=0):
    """لا: upright lam, short base, alef leaning out to the left."""
    p = g.p
    S, h, B = p.S, p.h, p.B
    x0 = h + 30
    xb = x0 + 200
    x2 = xb + S + 70
    g.line([(x2, p.top(ASC)), (x2, B), (xb, B), (x0, p.top(ASC))])
    if f == "fina":
        g.line([(g.jr(x2), B), (x2, B)], caps=("bt", "bt"))
    g.above = (x0, ASC + p.g)
    g.below = (xb, -p.g)
    g.mark_x = (x0 + x2) / 2


def r_hamza(g, f, need=0):
    hamza(g, 0, 0, "above", big=True)
    w, hh = hamza_size(g.p, True)
    g.above = (0, hh + g.p.g)
    g.below = (0, -g.p.g)


RASM = {
    "alef": r_alef, "beh": r_beh, "noon": r_noon, "yeh": r_yeh, "yehtail": r_yehtail,
    "jeem": r_jeem, "dal": r_dal, "reh": r_reh, "waw": r_waw, "seen": r_seen,
    "sad": r_sad, "tah": r_tah, "ain": r_ain, "feh": r_feh, "qaf": r_qaf,
    "kaf": r_kaf, "gaf": r_gaf, "lam": r_lam, "meem": r_meem, "heh": r_heh,
    "lamalef": r_lamalef, "hamza": r_hamza,
}

FORMS = {"D": ("isol", "init", "medi", "fina"), "R": ("isol", "fina"), "U": ("isol",)}


class Letter:
    """One Unicode letter: its skeleton per form and its decorations.

    rasm: skeleton name, or {form: name}
    deco: list of (kind, where), or {form: list}
    """

    def __init__(self, cp, joining, rasm, deco=(), extra_cps=()):
        self.cp = cp
        self.joining = joining
        self.rasm = rasm
        self.deco = deco
        self.extra_cps = tuple(extra_cps)

    def forms(self):
        return FORMS[self.joining]

    def rasm_for(self, f):
        return self.rasm[f] if isinstance(self.rasm, dict) else self.rasm

    def deco_for(self, f):
        d = self.deco.get(f, ()) if isinstance(self.deco, dict) else self.deco
        return list(d)


BEH_YEH = {"isol": "yeh", "fina": "yeh", "init": "beh", "medi": "beh"}
BEH_NOON = {"isol": "noon", "fina": "noon", "init": "beh", "medi": "beh"}
FEH_QAF = {"isol": "qaf", "fina": "qaf", "init": "feh", "medi": "feh"}
JEEM_DOTS = lambda n: {"init": [(n, "below")], "medi": [(n, "below")],
                       "isol": [(n, "inner")], "fina": [(n, "inner")]}

# The Pashto alphabet, plus the Arabic letters Pashto text also uses.
LETTERS = [
    Letter(0x0627, "R", "alef"),                                # ا
    Letter(0x0622, "R", "alef", [("madda", "above")]),          # آ
    Letter(0x0623, "R", "alef", [("hamza", "above")]),          # أ
    Letter(0x0625, "R", "alef", [("hamza", "below")]),          # إ
    Letter(0x0628, "D", "beh", [(1, "below")]),                 # ب
    Letter(0x067E, "D", "beh", [(3, "below")]),                 # پ
    Letter(0x062A, "D", "beh", [(2, "above")]),                 # ت
    Letter(0x067C, "D", "beh", [(2, "above"), ("ring", "below")]),  # ټ
    Letter(0x062B, "D", "beh", [(3, "above")]),                 # ث
    Letter(0x062C, "D", "jeem", JEEM_DOTS(1)),                  # ج
    Letter(0x0681, "D", "jeem", [("hamza", "above")]),          # ځ
    Letter(0x0686, "D", "jeem", JEEM_DOTS(3)),                  # چ
    Letter(0x0685, "D", "jeem", [(3, "above")]),                # څ
    Letter(0x062D, "D", "jeem"),                                # ح
    Letter(0x062E, "D", "jeem", [(1, "above")]),                # خ
    Letter(0x062F, "R", "dal"),                                 # د
    Letter(0x0689, "R", "dal", [("ring", "below")]),            # ډ
    Letter(0x0630, "R", "dal", [(1, "above")]),                 # ذ
    Letter(0x0631, "R", "reh"),                                 # ر
    Letter(0x0693, "R", "reh", [("ring", "below")]),            # ړ
    Letter(0x0632, "R", "reh", [(1, "above")]),                 # ز
    Letter(0x0696, "R", "reh", [(1, "above"), (1, "below")]),   # ږ
    Letter(0x0698, "R", "reh", [(3, "above")]),                 # ژ
    Letter(0x0633, "D", "seen"),                                # س
    Letter(0x0634, "D", "seen", [(3, "above")]),                # ش
    Letter(0x069A, "D", "seen", [(1, "above"), (1, "below")]),  # ښ
    Letter(0x0635, "D", "sad"),                                 # ص
    Letter(0x0636, "D", "sad", [(1, "above")]),                 # ض
    Letter(0x0637, "D", "tah"),                                 # ط
    Letter(0x0638, "D", "tah", [(1, "above")]),                 # ظ
    Letter(0x0639, "D", "ain"),                                 # ع
    Letter(0x063A, "D", "ain", [(1, "above")]),                 # غ
    Letter(0x0641, "D", "feh", [(1, "above")]),                 # ف
    Letter(0x0642, "D", FEH_QAF, [(2, "above")]),               # ق
    Letter(0x06A9, "D", "kaf", extra_cps=[0x0643]),             # ک (and ك)
    Letter(0x06AB, "D", "kaf", [("ring", "below")]),            # ګ
    Letter(0x06AF, "D", "gaf"),                                 # گ
    Letter(0x0644, "D", "lam"),                                 # ل
    Letter(0x0645, "D", "meem"),                                # م
    Letter(0x0646, "D", BEH_NOON, [(1, "above")]),              # ن
    Letter(0x06BC, "D", BEH_NOON, [(1, "above"), ("ring", "below")]),  # ڼ
    Letter(0x0648, "R", "waw"),                                 # و
    Letter(0x0624, "R", "waw", [("hamza", "above")]),           # ؤ
    Letter(0x0647, "D", "heh"),                                 # ه
    Letter(0x0629, "R", "heh", [(2, "above")]),                 # ة
    Letter(0x064A, "D", BEH_YEH, [(2, "below")]),               # ي
    Letter(0x06CC, "D", BEH_YEH, {"init": [(2, "below")], "medi": [(2, "below")]}),  # ی
    Letter(0x0649, "D", BEH_YEH),                               # ى
    Letter(0x06D0, "D", BEH_YEH, [("2v", "below")]),            # ې
    Letter(0x06CD, "R", "yehtail"),                             # ۍ
    Letter(0x0626, "D", BEH_YEH, [("hamza", "above")]),         # ئ
    Letter(0x0621, "U", "hamza"),                               # ء
]

# lam + alef ligatures: (alef code point, decoration on the alef)
LAM_ALEF = [
    (0x0627, []),
    (0x0622, [("madda", "above")]),
    (0x0623, [("hamza", "above")]),
    (0x0625, [("hamza", "below")]),
]


def glyph_name(cp, form="isol"):
    base = "uni%04X" % cp
    return base if form == "isol" else "%s.%s" % (base, form)


def lamalef_name(alef_cp, form):
    base = "uni0644%04X" % alef_cp
    return base if form == "isol" else base + ".fina"


def need_of(p, deco):
    widths = [group_size(p, k)[0] for k, _ in deco]
    return max(widths) if widths else 0


def draw_letter(p, letter, f):
    g = G(p)
    deco = letter.deco_for(f)
    RASM[letter.rasm_for(f)](g, f, need_of(p, deco))
    for kind, where in deco:
        decorate(g, kind, where)
    return g


def draw_lamalef(p, alef_cp, deco, f):
    g = G(p)
    r_lamalef(g, f)
    for kind, where in deco:
        decorate(g, kind, where)
    return g
