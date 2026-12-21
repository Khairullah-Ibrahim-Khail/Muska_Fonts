"""Square Latin letters, digits and punctuation to go with the Pashto.

Same grid and stroke as the Pashto: cap height 640, x-height 460,
ascenders reach the alef (700), descenders go to -190.
"""
from .design import ASC

CAP, XH, DESC = 640, 460, -190
A = 70  # short vertical stub at the end of a diagonal: keeps tops flat


class C:
    """Common coordinates for one glyph width."""

    def __init__(self, p, inner, height):
        self.p = p
        self.x0 = p.h
        self.x1 = p.h + p.S + inner
        self.xm = (self.x0 + self.x1) / 2
        self.yt = p.top(height)
        self.yb = p.B
        self.ym = height / 2


def _cap(g, inner=330):
    return C(g.p, inner, CAP)


def _low(g, inner=270):
    return C(g.p, inner, XH)


# --- capitals ----------------------------------------------------------------
def A_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yb)])
    g.line([(c.x0, c.ym), (c.x1, c.ym)], caps=("bt", "bt"))


def B_(g):
    c = _cap(g)
    xb = c.x1 - 60
    g.loop([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.ym), (c.x0, c.ym)])
    g.line([(c.x0, c.ym), (c.x0, c.yt), (xb, c.yt), (xb, c.ym)], caps=("bt", "bt"))


def C_(g):
    c = _cap(g)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)])


def D_(g):
    c = _cap(g)
    k = 110
    g.loop([(c.x0, c.yb), (c.x1 - k, c.yb), (c.x1, c.yb + k), (c.x1, c.yt - k),
            (c.x1 - k, c.yt), (c.x0, c.yt)])


def E_(g):
    c = _cap(g, 300)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)])
    g.line([(c.x0, c.ym), (c.x1 - 50, c.ym)], caps=("bt", "sq"))


def F_(g):
    c = _cap(g, 300)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb)])
    g.line([(c.x0, c.ym), (c.x1 - 50, c.ym)], caps=("bt", "sq"))


def G_(g):
    c = _cap(g)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb), (c.x1, c.ym),
            (c.x1 - 150, c.ym)])


def H_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt)])
    g.line([(c.x1, c.yb), (c.x1, c.yt)])
    g.line([(c.x0, c.ym), (c.x1, c.ym)], caps=("bt", "bt"))


def I_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt)])


def J_(g):
    c = _cap(g, 260)
    g.line([(c.x1, c.yt), (c.x1, c.yb), (c.x0, c.yb), (c.x0, g.p.top(230))])


def K_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt)])
    g.line([(c.x1, c.yt), (c.x1, c.yt - A), (c.x0, c.ym)], caps=("sq", "bt"))
    g.line([(c.x0, c.ym), (c.x1, c.yb + A), (c.x1, c.yb)], caps=("bt", "sq"))


def L_(g):
    c = _cap(g, 290)
    g.line([(c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)])


def M_(g):
    c = _cap(g, 200)
    x2 = c.x1 + g.p.S + 200
    g.line([(c.x0, c.yb), (c.x0, c.yt), (x2, c.yt), (x2, c.yb)])
    g.line([(c.x1, c.yt), (c.x1, c.yb)], caps=("bt", "sq"))


def N_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt)])
    g.line([(c.x1, c.yb), (c.x1, c.yt)])
    g.line([(c.x0, c.yt), (c.x1, c.yb)], caps=("bt", "bt"))


def O_(g):
    c = _cap(g)
    g.loop([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt)])


def P_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt), (c.x1, c.yt), (c.x1, c.ym), (c.x0, c.ym)],
           caps=("sq", "bt"))


def Q_(g):
    c = _cap(g)
    g.loop([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt)])
    g.line([(c.x1, c.yb), (c.x1, g.p.bot(-120))], caps=("bt", "sq"))


def R_(g):
    c = _cap(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt), (c.x1, c.yt), (c.x1, c.ym), (c.x0, c.ym)],
           caps=("sq", "bt"))
    g.line([(c.x0 + g.p.S + 120, c.ym), (c.x1, c.yb + A), (c.x1, c.yb)], caps=("bt", "sq"))


def _s(g, c, ym):
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, ym), (c.x1, ym), (c.x1, c.yb), (c.x0, c.yb)])


def S_(g):
    c = _cap(g)
    _s(g, c, c.ym)


def T_(g):
    c = _cap(g, 360)
    g.line([(c.x0, c.yt), (c.x1, c.yt)])
    g.line([(c.xm, c.yt), (c.xm, c.yb)], caps=("bt", "sq"))


def U_(g):
    c = _cap(g)
    g.line([(c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt)])


def _v(g, c):
    e = 30 + 0.3 * g.p.S
    g.line([(c.x0, c.yt), (c.x0, c.yt - A), (c.xm - e, c.yb), (c.xm + e, c.yb),
            (c.x1, c.yt - A), (c.x1, c.yt)])


def V_(g):
    _v(g, _cap(g, 380))


def W_(g):
    c = _cap(g, 200)
    x2 = c.x1 + g.p.S + 200
    g.line([(c.x0, c.yt), (c.x0, c.yb), (x2, c.yb), (x2, c.yt)])
    g.line([(c.x1, c.yb), (c.x1, g.p.top(420))], caps=("bt", "sq"))


def _x(g, c):
    g.line([(c.x0, c.yt), (c.x0, c.yt - A), (c.x1, c.yb + A), (c.x1, c.yb)])
    g.line([(c.x1, c.yt), (c.x1, c.yt - A), (c.x0, c.yb + A), (c.x0, c.yb)])


def X_(g):
    _x(g, _cap(g, 360))


def Y_(g):
    c = _cap(g)
    g.line([(c.x0, c.yt), (c.x0, c.ym), (c.x1, c.ym), (c.x1, c.yt)])
    g.line([(c.xm, c.ym), (c.xm, c.yb)], caps=("bt", "sq"))


def _z(g, c):
    g.line([(c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yt - A), (c.x0, c.yb + A),
            (c.x0, c.yb), (c.x1, c.yb)])


def Z_(g):
    _z(g, _cap(g))


# --- small letters -----------------------------------------------------------
def _asc(g):
    return g.p.top(ASC)


def _desc(g):
    return g.p.bot(DESC)


def a_(g):
    c = _low(g)
    g.line([(c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yb), (c.x0, c.yb), (c.x0, 230),
            (c.x1, 230)], caps=("sq", "bt"))


def b_(g):
    c = _low(g)
    g.line([(c.x0, _asc(g)), (c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt)],
           caps=("sq", "bt"))


def c_(g):
    c = _low(g, 250)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)])


def d_(g):
    c = _low(g)
    g.line([(c.x1, _asc(g)), (c.x1, c.yb), (c.x0, c.yb), (c.x0, c.yt), (c.x1, c.yt)],
           caps=("sq", "bt"))


def e_(g):
    c = _low(g)
    g.line([(c.x0, 230), (c.x1, 230), (c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb),
            (c.x1, c.yb)], caps=("bt", "sq"))


def f_(g):
    p = g.p
    xs = p.h + 90
    g.line([(xs, p.B), (xs, _asc(g)), (xs + 180, _asc(g))])
    g.line([(xs - 90, p.top(XH)), (xs + 150, p.top(XH))])


def g_(g):
    c = _low(g)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)])
    g.line([(c.x1, c.yt), (c.x1, _desc(g)), (c.x0, _desc(g))], caps=("bt", "sq"))


def h_(g):
    c = _low(g)
    g.line([(c.x0, _asc(g)), (c.x0, c.yb)])
    g.line([(c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yb)], caps=("bt", "sq"))


def _dot_above(g, x):
    p = g.p
    g.dot(x, XH + p.g + p.D / 2, p.D)


def i_(g):
    c = _low(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt)])
    _dot_above(g, c.x0)


def j_(g):
    p = g.p
    xc = p.h + 150
    g.line([(xc, p.top(XH)), (xc, _desc(g)), (xc - 150, _desc(g))])
    _dot_above(g, xc)


def k_(g):
    c = _low(g, 240)
    g.line([(c.x0, c.yb), (c.x0, _asc(g))])
    g.line([(c.x1, c.yt), (c.x1, c.yt - 50), (c.x0, 230)], caps=("sq", "bt"))
    g.line([(c.x0, 230), (c.x1, c.yb + 50), (c.x1, c.yb)], caps=("bt", "sq"))


def l_(g):
    c = _low(g)
    g.line([(c.x0, c.yb), (c.x0, _asc(g))])


def m_(g):
    c = _low(g, 170)
    x2 = c.x1 + g.p.S + 170
    g.line([(c.x0, c.yb), (c.x0, c.yt), (x2, c.yt), (x2, c.yb)])
    g.line([(c.x1, c.yt), (c.x1, c.yb)], caps=("bt", "sq"))


def n_(g):
    c = _low(g)
    g.line([(c.x0, c.yb), (c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yb)])


def o_(g):
    c = _low(g)
    g.loop([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt)])


def p_(g):
    c = _low(g)
    g.line([(c.x0, _desc(g)), (c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yb), (c.x0, c.yb)],
           caps=("sq", "bt"))


def q_(g):
    c = _low(g)
    g.line([(c.x1, _desc(g)), (c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)],
           caps=("sq", "bt"))


def r_(g):
    c = _low(g, 190)
    g.line([(c.x0, c.yb), (c.x0, c.yt), (c.x1, c.yt)])


def s_(g):
    c = _low(g, 250)
    _s(g, c, 230)


def t_(g):
    p = g.p
    xs = p.h + 90
    g.line([(xs, p.top(620)), (xs, p.B), (xs + 170, p.B)])
    g.line([(xs - 90, p.top(XH)), (xs + 160, p.top(XH))])


def u_(g):
    c = _low(g)
    g.line([(c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt)])


def v_(g):
    _v(g, _low(g, 300))


def w_(g):
    c = _low(g, 170)
    x2 = c.x1 + g.p.S + 170
    g.line([(c.x0, c.yt), (c.x0, c.yb), (x2, c.yb), (x2, c.yt)])
    g.line([(c.x1, c.yb), (c.x1, g.p.top(330))], caps=("bt", "sq"))


def x_(g):
    _x(g, _low(g, 290))


def y_(g):
    c = _low(g)
    g.line([(c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb)], caps=("sq", "bt"))
    g.line([(c.x1, c.yt), (c.x1, _desc(g)), (c.x0, _desc(g))])


def z_(g):
    _z(g, _low(g))


LETTERS = {}
for _i, _ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    LETTERS[0x41 + _i] = globals()[_ch + "_"]
for _i, _ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
    LETTERS[0x61 + _i] = globals()[_ch + "_"]


# --- digits (tabular) ----------------------------------------------------------
def _dig(g):
    return _cap(g, 230)


def n0(g):
    c = _dig(g)
    g.loop([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt)])
    g.line([(c.x0, c.yb), (c.x1, c.yt)], caps=("bt", "bt"))


def n1(g):
    c = _dig(g)
    g.line([(c.xm - 120, c.yt), (c.xm, c.yt), (c.xm, c.yb)])


def n2(g):
    c = _dig(g)
    g.line([(c.x0, c.yt), (c.x1, c.yt), (c.x1, c.ym), (c.x0, c.ym), (c.x0, c.yb), (c.x1, c.yb)])


def n3(g):
    c = _dig(g)
    g.line([(c.x0, c.yt), (c.x1, c.yt), (c.x1, c.yb), (c.x0, c.yb)])
    g.line([(c.x0 + 50, c.ym), (c.x1, c.ym)], caps=("sq", "bt"))


def n4(g):
    c = _dig(g)
    g.line([(c.x0, c.yt), (c.x0, c.ym), (c.x1, c.ym)], caps=("sq", "bt"))
    g.line([(c.x1, c.yt), (c.x1, c.yb)])


def n5(g):
    c = _dig(g)
    _s(g, c, 370)


def n6(g):
    c = _dig(g)
    g.line([(c.x1, c.yt), (c.x0, c.yt), (c.x0, c.yb), (c.x1, c.yb), (c.x1, c.ym), (c.x0, c.ym)],
           caps=("sq", "bt"))


def n7(g):
    c = _dig(g)
    g.line([(c.x0, c.yt), (c.x1, c.yt), (c.x1, c.ym + 60), (c.xm, c.yb + 60), (c.xm, c.yb)])


def n8(g):
    c = _dig(g)
    g.loop([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt)])
    g.line([(c.x0, c.ym), (c.x1, c.ym)], caps=("bt", "bt"))


def n9(g):
    c = _dig(g)
    g.line([(c.x0, c.yb), (c.x1, c.yb), (c.x1, c.yt), (c.x0, c.yt), (c.x0, c.ym), (c.x1, c.ym)],
           caps=("sq", "bt"))


DIGITS = [n0, n1, n2, n3, n4, n5, n6, n7, n8, n9]


# --- punctuation -------------------------------------------------------------
def comma(g):
    p = g.p
    D = p.D
    g.dot(D / 2, D / 2, D)
    g.box(0, -120, p.t, 0)


def semicolon(g):
    comma(g)
    D = g.p.D
    g.dot(D / 2, 300 + D / 2, D)


def question(g):
    p = g.p
    D = p.D
    xm = D / 2
    x1 = xm + p.S + 70
    x0 = xm - p.S - 110
    yt = p.top(CAP)
    g.line([(x0, yt - 100), (x0, yt), (x1, yt), (x1, 300), (xm, 300), (xm, D + 90)],
           caps=("sq", "bt"))
    g.dot(xm, D / 2, D)


def quote(g):
    g.box(0, 460, g.p.t + 12, CAP)


def dquote(g):
    w = g.p.t + 12
    g.box(0, 460, w, CAP)
    g.box(w + 70, 460, 2 * w + 70, CAP)


def plus(g):
    g.line([(0, 290), (320, 290)])
    g.line([(160, 130), (160, 450)])


def equals(g):
    g.line([(0, 210), (320, 210)])
    g.line([(0, 380), (320, 380)])


def underscore(g):
    g.line([(0, g.p.bot(-150)), (420, g.p.bot(-150))])


def percent(g):
    p = g.p
    D = p.D
    g.line([(0, p.B), (p.S + 300, p.top(CAP))])
    g.dot(D / 2 - 20, CAP - D / 2, D)
    g.dot(p.S + 320 - D / 2, D / 2, D)


PUNCT = {0x002C: comma, 0x003B: semicolon, 0x003F: question, 0x0027: quote,
         0x0022: dquote, 0x002B: plus, 0x003D: equals, 0x005F: underscore, 0x0025: percent}
