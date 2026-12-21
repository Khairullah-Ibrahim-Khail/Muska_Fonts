"""Build the Muska font families.

    .venv/Scripts/python build.py              # every family
    .venv/Scripts/python build.py Muska        # only these

Output, for each family F:
    fonts/F/variable/F[wght].ttf   one file with every weight
    fonts/F/ttf/F-<Style>.ttf      static weights for desktop apps
    fonts/F/webfonts/*.woff2       compressed copies for websites
"""
import math
import shutil
import sys
from array import array
from pathlib import Path

from fontTools import varLib
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph as TTGlyph
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import instancer

from muska import features, glyphset, kerning
from muska.families import FAMILIES, file_name

VERSION = "1.000"
COPYRIGHT = "Copyright 2026 The Muska Project Authors"
UPM = 1000

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
FONTS = ROOT / "fonts"


def tt_glyph(contours):
    """Contours of (x, y, on_curve) -> a TrueType glyph, every point kept."""
    g = TTGlyph()
    if not contours:
        g.numberOfContours = 0
        return g
    coords, flags, ends = [], array("B"), []
    for c in contours:
        for x, y, on in c:
            coords.append((x, y))
            flags.append(1 if on else 0)
        ends.append(len(coords) - 1)
    g.numberOfContours = len(contours)
    g.coordinates = GlyphCoordinates(coords)
    g.flags = flags
    g.endPtsOfContours = ends
    g.program = ttProgram.Program()
    g.program.fromBytecode(b"")
    return g


def vertical_metrics(glyph_sets):
    ys = [q[1] for gs in glyph_sets for g in gs for c in g.contours for q in c]
    asc = int(math.ceil(max(ys) / 10.0)) * 10 + 20
    desc = int(math.ceil(-min(ys) / 10.0)) * 10 + 20
    return asc, desc


def make_master(family, ps, glyphs, fea, weight, style, asc, desc):
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder([g.name for g in glyphs])
    fb.setupCharacterMap({u: g.name for g in glyphs for u in g.unicodes})
    fb.setupGlyf({g.name: tt_glyph(g.contours) for g in glyphs})
    fb.setupHorizontalMetrics({
        g.name: (g.advance, min((q[0] for c in g.contours for q in c), default=0)) for g in glyphs})
    fb.setupHorizontalHeader(ascent=asc, descent=-desc, lineGap=0)
    fb.setupNameTable({
        "copyright": COPYRIGHT,
        "familyName": family,
        "styleName": style,
        "uniqueFontIdentifier": "%s;%s-%s" % (VERSION, ps, style),
        "fullName": "%s %s" % (family, style),
        "psName": "%s-%s" % (ps, style),
        "version": "Version %s" % VERSION,
    })
    fb.setupOS2(
        version=4, usWeightClass=weight, achVendID="NONE", fsType=0,
        sTypoAscender=asc, sTypoDescender=-desc, sTypoLineGap=0,
        usWinAscent=asc, usWinDescent=desc, sxHeight=400, sCapHeight=730,
        fsSelection=0x80 | 0x40,               # USE_TYPO_METRICS | REGULAR
        ulCodePageRange1=(1 << 0) | (1 << 6),  # Latin 1, Arabic
    )
    fb.setupPost()
    fb.addOpenTypeFeatures(fea)
    font = fb.font
    font["OS/2"].recalcUnicodeRanges(font)
    return font


def set_static_names(font, family, ps, style, weight):
    """Regular and Bold share the family name; other weights get their own."""
    ribbi = style in ("Regular", "Bold")
    name = font["name"]
    for nid in (1, 2, 3, 4, 6, 16, 17, 25):
        name.removeNames(nameID=nid)
    entries = {
        1: family if ribbi else "%s %s" % (family, style),
        2: style if ribbi else "Regular",
        3: "%s;%s-%s" % (VERSION, ps, style),
        4: "%s %s" % (family, style),
        6: "%s-%s" % (ps, style),
    }
    if not ribbi:
        entries[16], entries[17] = family, style
    for nid, text in entries.items():
        name.setName(text, nid, 3, 1, 0x409)
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    sel = os2.fsSelection & ~(0x01 | 0x20 | 0x40)  # clear ITALIC, BOLD, REGULAR
    sel |= 0x20 if style == "Bold" else 0x40
    os2.fsSelection = sel | 0x80                   # keep USE_TYPO_METRICS
    font["head"].macStyle = 0x01 if style == "Bold" else 0x00


def build_static(fam, ps, out, work, glyph_sets, asc, desc):
    """A family whose weights are drawn one by one: no variable font."""
    shutil.rmtree(out / "variable")
    family = fam.FAMILY
    for (weight, style, value), glyphs in zip(fam.MASTERS, glyph_sets):
        k = kerning.measure(glyphs, fam.KERN_TARGET(fam.Params(value)), fam.KERN_REACH)
        fea = features.build_fea(glyphs, {pair: v for pair, v in k.items() if v})
        (work / ("%s-%s.fea" % (ps, style))).write_text(fea, encoding="utf-8")
        font = make_master(family, ps, glyphs, fea, weight, style, asc, desc)
        set_static_names(font, family, ps, style, weight)
        removeOverlaps(font)              # dots and marks: one clean outline each
        path = out / "ttf" / ("%s-%s.ttf" % (ps, style))
        font.save(path)
        font = TTFont(path)
        font.flavor = "woff2"
        font.save(out / "webfonts" / (path.stem + ".woff2"))
    print("%-14s ascender %d, descender %d, %d glyphs (static)" % (family, asc, desc, len(glyph_sets[0])))


def build_family(fam):
    family = fam.FAMILY
    ps = file_name(fam)                # no spaces: files and PostScript names
    masters, instances = fam.MASTERS, fam.INSTANCES
    out = FONTS / ps
    if out.exists():
        shutil.rmtree(out)
    for sub in ("variable", "ttf", "webfonts"):
        (out / sub).mkdir(parents=True)
    work = BUILD / ps
    work.mkdir(parents=True, exist_ok=True)

    glyph_sets = [glyphset.build(fam, value) for _, _, value in masters]
    asc, desc = vertical_metrics(glyph_sets)
    if getattr(fam, "STATIC", False):
        return build_static(fam, ps, out, work, glyph_sets, asc, desc)

    # varLib only logs a glyph whose masters do not match and builds the font
    # without its variation: that glyph would keep one weight everywhere.
    # Stop the build instead.
    shapes = [{g.name: [[pt[2] for pt in c] for c in g.contours] for g in gs} for gs in glyph_sets]
    bad = sorted(n for n in shapes[0] if any(s.get(n) != shapes[0][n] for s in shapes[1:]))
    if bad:
        raise SystemExit("%s: masters do not match point for point: %s" % (family, " ".join(bad)))

    doc = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.tag, axis.name = "wght", "Weight"
    axis.minimum, axis.maximum = masters[0][0], masters[-1][0]
    axis.default = 400 if any(w == 400 for w, _, _ in masters) else masters[0][0]
    doc.addAxis(axis)
    # kerning: measured per master; every master lists the same pairs
    kerns = [kerning.measure(glyphs, fam.KERN_TARGET(fam.Params(value)), fam.KERN_REACH)
             for (_, _, value), glyphs in zip(masters, glyph_sets)]
    used = sorted({pair for k in kerns for pair, v in k.items() if v})
    for (weight, style, _), glyphs, k in zip(masters, glyph_sets, kerns):
        fea = features.build_fea(glyphs, {pair: k[pair] for pair in used})
        (work / ("%s-%s.fea" % (ps, style))).write_text(fea, encoding="utf-8")
        path = work / ("%s-%s-master.ttf" % (ps, style))
        make_master(family, ps, glyphs, fea, weight, style, asc, desc).save(path)
        src = SourceDescriptor()
        src.path, src.location = str(path), {"Weight": weight}
        src.familyName, src.styleName = family, style
        doc.addSource(src)
    for weight, style in instances:
        inst = InstanceDescriptor()
        inst.location = {"Weight": weight}
        inst.familyName, inst.styleName = family, style
        inst.postScriptFontName = "%s-%s" % (ps, style)
        doc.addInstance(inst)

    vf, _, _ = varLib.build(doc)
    values = []
    for weight, style in instances:
        v = dict(value=weight, name=style)
        if style == "Regular":
            v["flags"] = 0x2
            if any(w == 700 for w, _ in instances):
                v["linkedValue"] = 700
        values.append(v)
    buildStatTable(vf, [dict(tag="wght", name="Weight", values=values)], elidedFallbackName="Regular")
    vf["name"].setName(ps, 25, 3, 1, 0x409)
    glyf = vf["glyf"]
    for gname in vf.getGlyphOrder():  # strokes overlap on purpose: tell renderers
        g = glyf[gname]
        if g.numberOfContours > 0:
            g.flags[0] |= flagOverlapSimple
    vf_path = out / "variable" / ("%s[wght].ttf" % ps)
    vf.save(vf_path)

    outputs = [vf_path]
    for weight, style in instances:
        f = instancer.instantiateVariableFont(
            TTFont(vf_path), {"wght": weight}, overlap=instancer.OverlapMode.REMOVE)
        set_static_names(f, family, ps, style, weight)
        path = out / "ttf" / ("%s-%s.ttf" % (ps, style))
        f.save(path)
        outputs.append(path)
    for path in outputs:
        f = TTFont(path)
        f.flavor = "woff2"
        f.save(out / "webfonts" / (path.stem + ".woff2"))
    print("%-14s ascender %d, descender %d, %d glyphs" % (family, asc, desc, len(glyph_sets[0])))


def main(names):
    if BUILD.exists():
        shutil.rmtree(BUILD)
    for fam in FAMILIES:
        if not names or fam.FAMILY in names or file_name(fam) in names:
            build_family(fam)


if __name__ == "__main__":
    main(sys.argv[1:])
