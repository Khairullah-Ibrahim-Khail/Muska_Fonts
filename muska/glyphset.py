"""Assemble every glyph of one weight of one family."""
from fontTools.misc.roundTools import otRound

from . import curves as cv
from . import pashto as ps


def _unfold(contour):
    """Rounding to whole units can push a point that lies within a unit of
    an edge (at a sharp inner corner) across it, so the stored outline folds.
    Collapse such a tiny loop onto its crossing point, in final coordinates.
    A contour without a crossing is returned unchanged; the number of points
    never changes."""
    from .checks import self_crossings
    for _ in range(4):
        if not self_crossings(contour):
            return contour
        contour = [(otRound(x), otRound(y), on) for x, y, on in cv.untangle(contour, closed=True)]
    return contour


class Glyph:
    def __init__(self, name, contours, advance, unicodes=(), kind="base", anchors=None, tags=None):
        self.name = name
        self.tags = list(tags) if tags is not None else ["body"] * len(contours)
        self.contours = [_unfold([(otRound(q[0]), otRound(q[1]), bool(q[2])) for q in c]) for c in contours]
        self.advance = otRound(advance)
        self.unicodes = list(unicodes)
        self.kind = kind            # "base" or "mark"
        self.anchors = {k: (otRound(ax), otRound(ay)) for k, (ax, ay) in (anchors or {}).items()}


class Builder:
    def __init__(self, fam, value):
        self.fam = fam
        self.p = fam.Params(value)

    def place(self, g, name, unicodes=(), fixed=None):
        """Put a drawn glyph in its advance box and work out mark anchors."""
        p = self.p
        bb = cv.bbox(g.contours)
        if fixed is not None:
            left, right = fixed
        else:
            left = g.edge_l if g.edge_l is not None else bb[0] - p.sb
            right = g.edge_r if g.edge_r is not None else bb[2] + p.sb
        contours = cv.translate(g.contours, -left)
        if g.mark_x is not None:
            mx = g.mark_x
        elif g.above is not None:
            mx = g.above[0]
        else:
            mx = (bb[0] + bb[2]) / 2
        anchors = {"top": (mx - left, bb[3] + p.gm), "bottom": (mx - left, bb[1] - p.gm)}
        return Glyph(name, contours, right - left, unicodes, "base", anchors, g.tags)

    def mark(self, g, name, cp, top):
        """Centre a mark on x = 0; sit it on (top) or hang it from (bottom) y = 0."""
        p = self.p
        bb = cv.bbox(g.contours)
        contours = cv.translate(g.contours, -(bb[0] + bb[2]) / 2, -bb[1] if top else -bb[3])
        height = bb[3] - bb[1]
        stack = {"stack": (0, height + p.gd) if top else (0, -height - p.gd)}
        return Glyph(name, contours, 0, [cp], "mark", stack, ["deco"] * len(contours))


def build(fam, value):
    """All glyphs of one master, in final glyph order."""
    b = Builder(fam, value)
    p = b.p
    out = []

    nd = fam.G(p)
    nd.ring(cv.Path(p.h, p.h).V(700 - p.h).H(500 - p.h).V(p.h).H(p.h))
    out.append(b.place(nd, ".notdef", fixed=(-p.sb, 500 + p.sb)))

    out.append(Glyph("space", [], 240 + 0.3 * p.S, [0x0020, 0x00A0]))
    for cp in (0x200C, 0x200D, 0x200E, 0x200F):
        out.append(Glyph("uni%04X" % cp, [], 0, [cp]))

    tat = fam.G(p)
    tat.edge_l, tat.edge_r = 0, 240
    tat.base(240 + cv.OVERLAP, -cv.OVERLAP)
    out.append(b.place(tat, "uni0640", [0x0640]))

    for L in ps.LETTERS:
        for f in L.forms():
            g = fam.draw_letter(p, L, f)
            cps = ([L.cp] + list(L.extra_cps)) if f == "isol" else []
            out.append(b.place(g, ps.glyph_name(L.cp, f), cps))

    for alef_cp, deco in ps.LAM_ALEF:
        for f in ("isol", "fina"):
            g = fam.draw_lamalef(p, deco, f)
            out.append(b.place(g, ps.lamalef_name(alef_cp, f)))

    if hasattr(fam, "extra_glyphs"):
        for kind, name, cps, g, extra in fam.extra_glyphs(p):
            if kind == "mark":
                out.append(b.mark(g, name, cps[0], top=extra))
            else:
                out.append(b.place(g, name, cps, fixed=extra))

    # more code points for glyphs already drawn
    extra = ps.presentation_forms()
    for alias_of, cps in ALIASES.items():
        extra.setdefault("uni%04X" % alias_of, []).extend(cps)
    for g in out:
        g.unicodes += [cp for cp in extra.get(g.name, []) if cp not in g.unicodes]

    names = [g.name for g in out]
    assert len(names) == len(set(names)), "duplicate glyph names"
    cps = [cp for g in out for cp in g.unicodes]
    assert len(cps) == len(set(cps)), "a code point is mapped twice"
    return out


# code points drawn exactly like another one: hyphen (U+2010) and
# non-breaking hyphen (U+2011) look like the hyphen-minus
ALIASES = {0x002D: (0x2010, 0x2011)}
