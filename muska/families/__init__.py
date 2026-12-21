"""Every family of the collection, in showcase order."""
from . import muska, kufi, inline, rana

FAMILIES = [muska, kufi, inline, rana]


def file_name(fam):
    """The family name without spaces: for file names and PostScript names."""
    return fam.FAMILY.replace(" ", "")


def is_static(fam):
    """A family built as separate static weights, with no variable font."""
    return getattr(fam, "STATIC", False)


def font_faces(fam, css_name, base):
    """CSS @font-face rules for every weight of a family. `base` is the URL
    of the fonts/ folder (no trailing slash)."""
    ps = file_name(fam)
    if is_static(fam):
        return "".join(
            "@font-face{font-family:'%s';src:url('%s/%s/ttf/%s-%s.ttf');font-weight:%d}\n"
            % (css_name, base, ps, ps, st, w) for w, st in fam.INSTANCES)
    lo = min(w for w, _ in fam.INSTANCES)
    hi = max(w for w, _ in fam.INSTANCES)
    return ("@font-face{font-family:'%s';src:url('%s/%s/variable/%s[wght].ttf');font-weight:%d %d}\n"
            % (css_name, base, ps, ps, lo, hi))
