"""Assemble every glyph of one weight of one family."""
from fontTools.misc.roundTools import otRound

from . import design as d
from . import extras as x
from . import geometry as geo
from . import latin


class Glyph:
    def __init__(self, name, contours, advance, unicodes=(), kind="base",
                 anchors=None, form=None):
        self.name = name
        # contours: lists of (x, y, on_curve)
        self.contours = [[(otRound(q[0]), otRound(q[1]), bool(q[2])) for q in c] for c in contours]
        self.advance = otRound(advance)
        self.unicodes = list(unicodes)
        self.kind = kind            # "base" or "mark"
        self.anchors = {k: (otRound(ax), otRound(ay)) for k, (ax, ay) in (anchors or {}).items()}
        self.form = form


class Builder:
    def __init__(self, style, value):
        self.style = style
        style.k = value                       # used by the pixel family
        self.p = d.Params(style.geometry_S(value))

    def place(self, g, name, unicodes=(), form=None, fixed=None):
        """Render, put the glyph in its advance box, compute mark anchors."""
        p, style = self.p, self.style
        contours = style.render(g)
        bb = geo.bbox(contours)
        if fixed is not None:          # (left, right) given by the caller
            left, right = fixed
        else:
            left = g.edge_l if g.edge_l is not None else bb[0] - p.sb
            right = g.edge_r if g.edge_r is not None else bb[2] + p.sb
        contours = geo.translate(contours, -left)
        if g.mark_x is not None:
            mx = g.mark_x
        elif g.above is not None:
            mx = g.above[0]
        else:
            mx = (bb[0] + bb[2]) / 2
        anchors = {"top": (mx - left, bb[3] + p.gm), "bottom": (mx - left, bb[1] - p.gm)}
        contours, adv, anchors = style.post(
            contours, right - left, anchors, g.edge_l is not None, g.edge_r is not None, p)
        return Glyph(name, contours, adv, unicodes, "base", anchors, form)

    def mark(self, g, name, cp, top):
        """Centre a mark on x = 0 and sit it on (top) or hang it from (bottom) y = 0."""
        p, style = self.p, self.style
        contours = style.render(g)
        bb = geo.bbox(contours)
        contours = geo.translate(contours, -(bb[0] + bb[2]) / 2, -bb[1] if top else -bb[3])
        height = bb[3] - bb[1]
        stack = {"stack": (0, height + p.g) if top else (0, -height - p.g)}
        contours, _, stack = style.post(contours, 0, stack, False, False, p)
        return Glyph(name, contours, 0, [cp], "mark", stack)


def build(style, value):
    """All glyphs of one master, in final glyph order."""
    b = Builder(style, value)
    p = b.p
    out = []

    nd = d.G(p)
    nd.loop([(p.h, p.h), (500 - p.h, p.h), (500 - p.h, 700 - p.h), (p.h, 700 - p.h)])
    out.append(b.place(nd, ".notdef", fixed=(-p.sb, 500 + p.sb)))

    space = b.style.post([], 230 + 0.3 * p.S, {}, False, False, p)[1]
    out.append(Glyph("space", [], space, [0x0020, 0x00A0]))
    for cp in (0x200C, 0x200D, 0x200E, 0x200F):
        out.append(Glyph("uni%04X" % cp, [], 0, [cp]))

    tat = d.G(p)
    tat.edge_l, tat.edge_r = 0, 220
    tat.line([(220, p.B), (0, p.B)], caps=("bt", "bt"))
    out.append(b.place(tat, "uni0640", [0x0640]))

    for L in d.LETTERS:
        for f in L.forms():
            g = d.draw_letter(p, L, f)
            cps = ([L.cp] + list(L.extra_cps)) if f == "isol" else []
            out.append(b.place(g, d.glyph_name(L.cp, f), cps, f))

    for alef_cp, deco in d.LAM_ALEF:
        for f in ("isol", "fina"):
            g = d.draw_lamalef(p, alef_cp, deco, f)
            out.append(b.place(g, d.lamalef_name(alef_cp, f), [], f))

    # digits are tabular: every digit of a set has the same width
    for first, fns in ((0x06F0, x.PERSIAN_DIGITS), (0x0660, x.ARABIC_DIGITS),
                       (0x0030, latin.DIGITS)):
        drawn = [x.draw(p, fn) for fn in fns]
        boxes = [geo.bbox(b.style.render(g)) for g in drawn]
        width = max(bx[2] - bx[0] for bx in boxes)
        for i, (g, bx) in enumerate(zip(drawn, boxes)):
            pad = (width - (bx[2] - bx[0])) / 2
            left = bx[0] - pad - p.sb
            out.append(b.place(g, "uni%04X" % (first + i), [first + i],
                               fixed=(left, left + width + 2 * p.sb)))

    for cp, fn in list(x.PUNCT.items()) + list(latin.PUNCT.items()) + list(latin.LETTERS.items()):
        out.append(b.place(x.draw(p, fn), "uni%04X" % cp, [cp]))

    for cp, fn in x.TOP_MARKS.items():
        out.append(b.mark(x.draw(p, fn), "uni%04X" % cp, cp, top=True))
    for cp, fn in x.BOTTOM_MARKS.items():
        out.append(b.mark(x.draw(p, fn), "uni%04X" % cp, cp, top=False))

    names = [g.name for g in out]
    assert len(names) == len(set(names)), "duplicate glyph names"
    return out
