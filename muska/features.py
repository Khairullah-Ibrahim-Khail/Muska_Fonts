"""Write the OpenType feature code (AFDKO .fea syntax) for one weight.

- init / medi / fina pick the joining form; the shaping engine decides which
  form each letter needs from Unicode joining data.
- rlig builds the لا ligatures.
- kern lets a letter sit over the tail of ر ز ژ ږ ړ و (see kerning.py).
- mark / mkmk place harakat on letters and on each other.
"""
from . import pashto as d


def build_fea(glyphs, kern=None):
    """kern: {(first, second): k} pulls `second` k units toward `first`."""
    marks_top = [g for g in glyphs if g.kind == "mark" and g.anchors["stack"][1] > 0]
    marks_bot = [g for g in glyphs if g.kind == "mark" and g.anchors["stack"][1] < 0]
    bases = [g for g in glyphs if g.kind == "base" and "top" in g.anchors]

    # Pashto, Persian (Dari) and Arabic get every feature, like the default
    out = ["languagesystem DFLT dflt;", "languagesystem arab dflt;",
           "languagesystem arab PAS;", "languagesystem arab FAR;", "languagesystem arab ARA;", ""]

    # GDEF classes, so shaping skips marks when joining and forming ligatures
    base_names = [g.name for g in glyphs if g.kind == "base" and g.name != ".notdef"]
    mark_names = [g.name for g in glyphs if g.kind == "mark"]
    out.append("@BASE = [%s];" % " ".join(base_names))
    out.append("@MARK = [%s];" % " ".join(mark_names))
    out.append("table GDEF { GlyphClassDef @BASE, , @MARK, ; } GDEF;")
    out.append("")

    for form in ("fina", "medi", "init"):
        subs = []
        for L in d.LETTERS:
            if form in L.forms():
                subs.append("    sub %s by %s;" % (d.glyph_name(L.cp), d.glyph_name(L.cp, form)))
        out.append("feature %s {" % form)
        out.append("  lookup %s_forms {" % form)
        out.extend(subs)
        out.append("  } %s_forms;" % form)
        out.append("} %s;" % form)
        out.append("")

    lam = 0x0644
    out.append("feature rlig {")
    out.append("  lookup lam_alef {")
    out.append("    lookupflag IgnoreMarks;")
    for alef_cp, _ in d.LAM_ALEF:
        alef = d.glyph_name(alef_cp, "fina")
        out.append("    sub %s %s by %s;" % (d.glyph_name(lam, "init"), alef,
                                              d.lamalef_name(alef_cp, "isol")))
        out.append("    sub %s %s by %s;" % (d.glyph_name(lam, "medi"), alef,
                                              d.lamalef_name(alef_cp, "fina")))
    out.append("  } lam_alef;")
    out.append("} rlig;")
    out.append("")

    out.append("markClass [%s] <anchor 0 0> @TOP;" % " ".join(g.name for g in marks_top))
    out.append("markClass [%s] <anchor 0 0> @BOTTOM;" % " ".join(g.name for g in marks_bot))
    out.append("")
    if kern:
        out.append("feature kern {")
        out.append("  lookup tails {")
        out.append("    lookupflag IgnoreMarks;")
        for (a, b), k in sorted(kern.items()):
            # right to left: shortening the SECOND glyph's advance pulls the
            # first one (on its right) toward it; nothing else moves
            out.append("    pos %s <0 0 0 0> %s <0 0 %d 0>;" % (a, b, -round(k)))
        out.append("  } tails;")
        out.append("} kern;")
        out.append("")

    out.append("feature mark {")
    out.append("  lookup mark_top {")
    for g in bases:
        ax, ay = g.anchors["top"]
        out.append("    pos base %s <anchor %d %d> mark @TOP;" % (g.name, ax, ay))
    out.append("  } mark_top;")
    out.append("  lookup mark_bottom {")
    for g in bases:
        ax, ay = g.anchors["bottom"]
        out.append("    pos base %s <anchor %d %d> mark @BOTTOM;" % (g.name, ax, ay))
    out.append("  } mark_bottom;")
    out.append("} mark;")
    out.append("")
    out.append("feature mkmk {")
    out.append("  lookup mkmk_top {")
    for g in marks_top:
        ax, ay = g.anchors["stack"]
        out.append("    pos mark %s <anchor %d %d> mark @TOP;" % (g.name, ax, ay))
    out.append("  } mkmk_top;")
    out.append("  lookup mkmk_bottom {")
    for g in marks_bot:
        ax, ay = g.anchors["stack"]
        out.append("    pos mark %s <anchor %d %d> mark @BOTTOM;" % (g.name, ax, ay))
    out.append("  } mkmk_bottom;")
    out.append("} mkmk;")
    return "\n".join(out) + "\n"
