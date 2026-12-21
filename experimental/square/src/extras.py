"""Digits, punctuation and harakat for every family, in the same skeleton."""
from .design import G, DIGIT, hamza, madda

# ---------------------------------------------------------------------------
# Digits. Pashto uses the Extended Arabic-Indic digits (U+06F0..06F9);
# U+0660..0669 differ only in 4, 5 and 6.

def _d0(g):
    p = g.p
    r = 0.55 * p.S + 70
    c = 310
    g.poly([(0, c - r), (r, c), (0, c + r), (-r, c)])  # diamond at mid height


def _d1(g):
    p = g.p
    g.line([(0, p.B), (0, p.top(DIGIT))])


def _arm_y(p):
    return p.top(DIGIT) - p.S - 90


def _d2(g):
    p = g.p
    x0, x1 = 0, p.S + 150
    y = _arm_y(p)
    g.line([(x0, p.B), (x0, y), (x1, y), (x1, p.top(DIGIT))])


def _d3(g):
    p = g.p
    x0 = 0
    x1 = x0 + p.S + 95
    x2 = x1 + p.S + 95
    y = _arm_y(p)
    g.line([(x0, p.B), (x0, y), (x2, y), (x2, p.top(DIGIT))])
    g.line([(x1, y), (x1, p.top(DIGIT))], caps=("bt", "sq"))


def _d4_persian(g):
    """۴: stem with a long top arm hooking down and a short middle arm.
    The left side stays open, so it never reads as ۹."""
    p = g.p
    xs = p.S + 190
    x0 = 0
    yt = p.top(DIGIT)
    ym = yt - p.S - 150
    g.line([(xs, p.B), (xs, yt)])
    g.line([(xs, yt), (x0, yt), (x0, yt - 70 - 0.5 * p.S)], caps=("bt", "sq"))
    g.line([(xs, ym), (x0 + 0.45 * xs, ym)], caps=("bt", "sq"))


def _d5_persian(g):
    p = g.p
    x0, x1 = 0, p.S + 200
    yt = p.top(500)
    g.loop([(x0, p.B), (x1, p.B), (x1, yt), ((x0 + x1) / 2, yt - 90), (x0, yt)])


def _d6_persian(g):
    """۶: a long stroke rising from bottom left, with a short hook on top."""
    p = g.p
    x0, x1 = 0, 220 + 0.5 * p.S
    yt = p.top(DIGIT)
    k = 80 + 0.5 * p.S
    g.line([(x0, p.B), (x1, 380), (x1, yt), (x1 - k, yt), (x1 - k, yt - 60 - 0.3 * p.S)],
           caps=("bt", "sq"))


def _d4_arabic(g):
    p = g.p
    x0, x1 = 0, p.S + 190
    yt = p.top(DIGIT)
    ym = yt - p.S - 140
    g.line([(x1, yt), (x0, yt), (x0, ym), (x1 - 40, ym)])
    g.line([(x0, ym), (x0, p.B), (x1, p.B)], caps=("bt", "sq"))


def _d5_arabic(g):
    p = g.p
    x0, x1 = 0, p.S + 170
    g.loop([(x0, p.B), (x1, p.B), (x1, p.top(420)), (x0, p.top(420))])


def _d6_arabic(g):
    p = g.p
    x0, x1 = 0, p.S + 170
    g.line([(x0, p.top(DIGIT)), (x1, p.top(DIGIT)), (x1, p.B)])


def _d7(g):
    p = g.p
    w, a = p.S + 260, 40 + 0.3 * p.S
    m = w / 2
    yt = p.top(DIGIT)
    g.line([(0, yt), (m - a, p.B), (m + a, p.B), (w, yt)])


def _d8(g):
    p = g.p
    w, a = p.S + 260, 40 + 0.3 * p.S
    m = w / 2
    yt = p.top(DIGIT)
    g.line([(0, p.B), (m - a, yt), (m + a, yt), (w, p.B)])


def _d9(g):
    p = g.p
    x0 = 0
    xs = x0 + p.S + 150
    yt = p.top(DIGIT)
    yl = yt - p.S - 160
    g.loop([(x0, yl), (xs, yl), (xs, yt), (x0, yt)])
    g.line([(xs, yl), (xs, p.B)], caps=("bt", "sq"))


PERSIAN_DIGITS = [_d0, _d1, _d2, _d3, _d4_persian, _d5_persian, _d6_persian, _d7, _d8, _d9]
ARABIC_DIGITS = [_d0, _d1, _d2, _d3, _d4_arabic, _d5_arabic, _d6_arabic, _d7, _d8, _d9]

# ---------------------------------------------------------------------------
# Punctuation

def _period(g):
    D = g.p.D
    g.dot(D / 2, D / 2, D)


def _arabic_comma(g):  # ، : an upside-down comma, tail rising on the right
    p = g.p
    D = p.D
    g.dot(D / 2, D / 2, D)
    g.box(D - p.t, D, D, D + 120)


def _arabic_semicolon(g):  # ؛
    p = g.p
    D = p.D
    g.dot(D / 2, D / 2, D)
    y = D + 140
    g.dot(D / 2, y + D / 2, D)
    g.box(D - p.t, y + D, D, y + D + 120)


def _arabic_question(g):  # ؟ : the Latin question mark, mirrored
    p = g.p
    D = p.D
    xm = D / 2
    x0 = xm - p.S - 70
    x1 = xm + p.S + 110
    yt = p.top(DIGIT)
    ym = 300
    g.line([(x1, yt - 100), (x1, yt), (x0, yt), (x0, ym), (xm, ym), (xm, D + 90)],
           caps=("sq", "bt"))
    g.dot(xm, D / 2, D)


def _exclam(g):
    p = g.p
    D = p.D
    g.line([(D / 2, D + 90), (D / 2, p.top(DIGIT))], caps=("bt", "sq"))
    g.dot(D / 2, D / 2, D)


def _colon(g):
    D = g.p.D
    g.dot(D / 2, D / 2, D)
    g.dot(D / 2, 300 + D / 2, D)


def _percent(g):  # ٪
    p = g.p
    D = p.D
    g.line([(0, p.B), (p.S + 260, p.top(DIGIT))])
    g.dot(-20 + D / 2, DIGIT - D / 2, D)
    g.dot(p.S + 280 - D / 2, D / 2, D)


def _decimal(g):  # ٫
    p = g.p
    g.line([(0, -60), (60, 120)], w=p.t + 10)


def _thousands(g):  # ٬
    p = g.p
    g.line([(0, 380), (50, 520)], w=p.t + 10)


def _hyphen(g):
    p = g.p
    g.line([(0, 260), (240, 260)])


def _slash(g):
    p = g.p
    g.line([(0, -60), (230, DIGIT)])


def _paren_left(g):  # ( with cut corners; the bidi algorithm mirrors it in RTL
    p = g.p
    x0, x1, c = 0, p.S + 110, 70
    yt, yb = p.top(DIGIT + 80), p.bot(-180)
    g.line([(x1, yt), (x0 + c, yt), (x0, yt - c), (x0, yb + c), (x0 + c, yb), (x1, yb)])


def _paren_right(g):
    p = g.p
    x0, x1, c = 0, p.S + 110, 70
    yt, yb = p.top(DIGIT + 80), p.bot(-180)
    g.line([(x0, yt), (x1 - c, yt), (x1, yt - c), (x1, yb + c), (x1 - c, yb), (x0, yb)])


def _bracket_left(g):
    p = g.p
    x0, x1 = 0, p.S + 110
    yt, yb = p.top(DIGIT + 80), p.bot(-180)
    g.line([(x1, yt), (x0, yt), (x0, yb), (x1, yb)])


def _bracket_right(g):
    p = g.p
    x0, x1 = 0, p.S + 110
    yt, yb = p.top(DIGIT + 80), p.bot(-180)
    g.line([(x0, yt), (x1, yt), (x1, yb), (x0, yb)])


def _chevron(g, pointing_left, x):
    p = g.p
    a = 130
    yc = 270
    if pointing_left:
        g.line([(x + a, yc + a), (x, yc), (x + a, yc - a)])
    else:
        g.line([(x, yc + a), (x + a, yc), (x, yc - a)])


def _guillemet_left(g):  # «
    s = g.p.S + 70
    _chevron(g, True, 0)
    _chevron(g, True, s)


def _guillemet_right(g):  # »
    s = g.p.S + 70
    _chevron(g, False, 0)
    _chevron(g, False, s)


PUNCT = {
    0x002E: _period, 0x060C: _arabic_comma, 0x061B: _arabic_semicolon,
    0x061F: _arabic_question, 0x0021: _exclam, 0x003A: _colon, 0x066A: _percent,
    0x066B: _decimal, 0x066C: _thousands, 0x002D: _hyphen, 0x002F: _slash,
    0x0028: _paren_left, 0x0029: _paren_right, 0x005B: _bracket_left,
    0x005D: _bracket_right, 0x00AB: _guillemet_left, 0x00BB: _guillemet_right,
}

# ---------------------------------------------------------------------------
# Harakat. Top marks are drawn with their bottom on y = 0, bottom marks with
# their top on y = 0, both centred on x = 0; the build attaches them there.

def _slant(g):
    p = g.p
    g.line([(-60, 0), (60, 42)], w=p.t + 6)


def _two_slants(g):
    p = g.p
    g.line([(-60, 0), (60, 42)], w=p.t + 6)
    g.line([(-60, p.t + 70), (60, p.t + 112)], w=p.t + 6)


def _damma(g, dx=0, mirror=False):
    p = g.p
    t = p.t
    s = -1 if mirror else 1
    xl, xr = dx - s * (t / 2 + 22), dx + s * (t / 2 + 22)
    y0 = t / 2
    y1 = y0 + 60
    y2 = y1 + t + 44
    g.loop([(xl, y1), (xr, y1), (xr, y2), (xl, y2)], w=t)
    g.line([(xr, y1), (xr, y0), (xl - s * 40, y0)], caps=("bt", "sq"), w=t)


def _dammatan(g):
    off = g.p.t + 60
    _damma(g, -off / 2)
    _damma(g, off / 2 + 10, mirror=True)


def _sukun(g):
    p = g.p
    t = p.t
    c = (t + 56) / 2
    yc = c + t / 2
    g.loop([(-c, yc - c), (c, yc - c), (c, yc + c), (-c, yc + c)], w=t)


def _shadda(g):
    p = g.p
    t = p.t
    a = t + 38
    y0 = t / 2
    g.line([(-a, y0 + 95), (-a, y0), (a, y0), (a, y0 + 95)], w=t)
    g.line([(0, y0), (0, y0 + 65)], caps=("bt", "sq"), w=t)


def _super_alef(g):
    p = g.p
    g.line([(0, 0), (0, 150)], caps=("bt", "sq"), w=p.t + 6)


def _hamza_mark(g):
    hamza(g, 0, 0, "above")


def _madda_mark(g):
    madda(g, 0, 0, "above")


TOP_MARKS = {
    0x064E: _slant,        # zwar (fatha)
    0x064B: _two_slants,   # fathatan
    0x064F: _damma,        # pesh (damma)
    0x064C: _dammatan,
    0x0652: _sukun,        # jazm (sukun)
    0x0651: _shadda,       # shadd
    0x0670: _super_alef,
    0x0654: _hamza_mark,
    0x0653: _madda_mark,
}

BOTTOM_MARKS = {
    0x0650: _slant,        # zer (kasra)
    0x064D: _two_slants,   # kasratan
    0x0655: _hamza_mark,
}


def draw(p, fn):
    g = G(p)
    fn(g)
    return g
