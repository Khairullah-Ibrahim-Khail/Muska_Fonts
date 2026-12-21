"""Muska Inline (موسکا کرښې): a display family drawn in parallel lines.

Every stroke is three thin parallel lines, like a ribbon or a neon tube, and
every corner is rounded so the lines flow round it. The letters stand on the
square Kufi structure of Muska Kufi (where each letter turns, joins and
drops), opened out with rounded corners: one grid, two very different
voices. Dots are small framed squares; hamza, ring, madda and harakat are
single lines.

For headings, posters, logos and short words, at large sizes.
"""
from .. import curves as cv
from .. import outline as ol
from ..curves import Path
from . import kufi
from . import muska as base

FAMILY = "Muska Inline"
PASHTO = "موسکا کرښې"
MEANING = "lines"
DESCRIPTION = "Display: every stroke drawn as three parallel lines, round corners"
# value = width of the whole ribbon. The strokes of each letter are merged
# into one shape, so the weights cannot share points for a variable font:
# every weight is drawn and built as its own static font.
STATIC = True
MASTERS = [(300, "Light", 110), (400, "Regular", 130), (500, "Medium", 136),
           (600, "SemiBold", 143), (700, "Bold", 150)]
INSTANCES = [(w, st) for w, st, _ in MASTERS]

KERN_TARGET = lambda p: 1.3 * p.sb
KERN_REACH = 1.0
LINES = 3


class Params(kufi.Params):
    def __init__(self, S):
        super().__init__(S)
        self.tl = 0.45 * S - 35.5     # one line: 14 (Light), 23 (Regular), 32 (Bold)
        self.sb = 0.3 * S + 50
        self.r = 0.8 * S              # corner radius of the ribbon's centre line
        self.corner_clear = self.r + self.h + 4   # a stem standing on a box clears its round corner
        # dots inside a bowl (ج چ) may shrink further: the round corners take room
        self.inner_scales = (1.0, 0.94, 0.88, 0.82, 0.77, 0.72, 0.66, 0.6, 0.55, 0.5)


def _offsets(p, width):
    """(left, right) offsets of each line of a ribbon `width` wide."""
    tl = p.tl
    if width < 0.9 * p.S:              # thin strokes (hamza, ring, harakat): one line
        w = min(width, 1.35 * tl)
        return [(w / 2, -w / 2)]
    gap = (width - LINES * tl) / (LINES - 1)
    out = []
    for i in range(LINES):
        left = width / 2 - i * (tl + gap)
        out.append((left, left - tl))
    return out


class G(kufi.G):
    """Draws every stroke as parallel lines with rounded corners.

    Full-width strokes are not drawn one by one: the letter is first merged
    into one solid shape, then drawn as a line along that shape's outline
    plus a line down the middle of every stroke. Where one stroke meets
    another (a tooth on the baseline, a stem on a bowl) the outline flows
    round the junction and the middle lines meet in a clean T or L, instead
    of three lines crossing three lines. At a joining edge the outline is
    left open, so joined letters run on into each other.
    """

    def stroke(self, path, w=None):
        p = self.p
        width = w if w is not None else p.S
        if width < 0.9 * p.S:            # hamza, ring, harakat: one line
            for a, b in _offsets(p, width):
                self._add(cv.band(cv.rounded(path, 0.6 * width), a, b))
            return
        super().stroke(path, width)

    def ring(self, path, w=None):
        p = self.p
        width = w if w is not None else p.S
        if width < 0.9 * p.S:
            for a, b in _offsets(p, width):
                self._add(cv.ring_band(cv.rounded(path, 0.6 * width), a, b))
            return
        super().ring(path, width)

    def dot(self, cx, cy, size=None):
        """A framed square: an outline square with a small square inside.
        Frame, gap and inner square keep their proportions in small dots
        (inside a bowl), so a dot never fills in to a square with a pinhole."""
        p = self.p
        D = size or p.D
        w = min(1.2 * p.tl, D / 5)
        r = (D - w) / 2
        P = Path(cx, cy - r).H(cx + r).V(cy + r).H(cx - r).V(cy - r).H(cx)
        self._add(cv.ring(P, w))
        self._add([cv.soft_square(cx, cy, max(10.0, D - 4 * w), 0.0)])

    def _draw(self, items):
        p = self.p
        tl = p.tl
        solids, cores, opens = [], [], []
        all_ends = self._ends(items)
        # a corner where another stroke joins is really a T: keep it sharp
        sharp = [e[4] for ends in all_ends for e in ends if e[1] == "meet" and e[4] is not None]
        for (_, closed, path, width), ends in zip(items, all_ends):
            if closed:
                P = cv.rounded(path, p.r, sharp=sharp)
                solids.append(ol.skia(cv.ring(P, width)))
                cores.append(ol.skia(cv.ring_band(P, tl / 2, -tl / 2)))
                continue
            solid, core = kufi._copy(path), kufi._copy(path)
            for at_start, kind, E, d, X, half in ends:
                if kind == "join":
                    # run the solid on past the edge, then cut it back there:
                    # the outline stays open where the next letter joins
                    far = (E[0] + d[0] * 3 * width, E[1])
                    solids.append(ol.skia(cv.stroke(Path(*E).L(*far), width)))
                    x0, x1 = sorted((E[0], far[0] + d[0] * width))
                    opens.append(ol.skia([[(x0, E[1] - width, 1), (x0, E[1] + width, 1),
                                           (x1, E[1] + width, 1), (x1, E[1] - width, 1)]]))
                elif kind == "meet" and X is not None:
                    kufi._set_end(solid, at_start, X, d, half)
                    kufi._set_end(core, at_start, X, d, tl / 2)
            solids.append(ol.skia(cv.stroke(cv.rounded(solid, p.r, sharp=sharp), width)))
            cores.append(ol.skia(cv.band(cv.rounded(core, p.r, sharp=sharp), tl / 2, -tl / 2)))
        shape = ol.union(solids)
        lines = ol.edge_band(shape, tl)
        # the middle line keeps the ribbon's gap from the outline line
        # everywhere, also at free ends and round tight corners
        keep = ol.erode(shape, (p.S - tl) / 2 - 2)
        middle = ol.intersect(ol.union(cores), keep)
        ink = ol.union([lines, middle])
        if opens:
            ink = ol.subtract(ink, ol.union(opens))
        return ol.contours(ink)


def draw_letter(p, letter, f):
    g = G(p)
    deco = letter.deco_for(f)
    name = letter.rasm_for(f)
    fn = kufi.r_tray if (name == "beh" and f in ("isol", "fina")) else kufi.RASM[name]
    fn(g, f, base.need_of(p, deco))
    for kind, where in deco:
        kufi.decorate(g, kind, where)
    return g


def draw_lamalef(p, deco, f):
    g = G(p)
    kufi.r_lamalef(g, f)
    for kind, where in deco:
        kufi.decorate(g, kind, where)
    return g


def d5_persian(p):
    """۵: a rounded box with a dip in the middle of its top, like a heart
    upside down. (Kufi's ۵ has a tab through the top bar: in lines, that
    tab turns into a small cross.)"""
    g = G(p)
    S, h, H = p.S, p.h, kufi.DIGIT
    W = 260 + 0.7 * S
    top = 0.62 * H - h
    a = 0.3 * S + 25                  # half width of the dip
    dip = 0.45 * S + 10               # its depth
    xm = W / 2
    P = (Path(xm, h).H(W).V(top).H(xm + a).V(top - dip).H(xm - a)
         .V(top).H(0).V(h).H(xm))
    g.ring(P)
    return g


def extra_glyphs(p):
    """Kufi's digits, punctuation and harakat, drawn in lines."""
    saved, saved5 = kufi.G, kufi.PERSIAN_DIGITS[5]
    kufi.G = G                        # the Kufi drawing functions use this class
    kufi.PERSIAN_DIGITS[5] = d5_persian
    try:
        return kufi.extra_glyphs(p)
    finally:
        kufi.G = saved
        kufi.PERSIAN_DIGITS[5] = saved5
