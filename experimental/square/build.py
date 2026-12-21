"""Build all six font families.

    .venv/Scripts/python build.py              # every family
    .venv/Scripts/python build.py Muska Rana  # only these

These are prototypes, kept for reference. Their fonts are named
"<F> Prototype" (PostScript "<F>Prototype-<Style>"), so they never clash with
the finished families of the same name; their folders and file names are
unchanged.

Output, for each family F:
    fonts/F/variable/F[wght].ttf   one file with every weight from 300 to 700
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
from fontTools.varLib import instancer

from src import features, glyphset, styles

VERSION = "0.200"
COPYRIGHT = "Copyright 2026 The Muska Project Authors"
UPM = 1000
INSTANCES = [(300, "Light"), (400, "Regular"), (500, "Medium"), (600, "SemiBold"), (700, "Bold")]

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


def names_of(family):
    """Installed names of a prototype: (family name, PostScript base)."""
    return family + " Prototype", family + "Prototype"


def make_master(family, glyphs, fea, weight, style, asc, desc):
    family, ps = names_of(family)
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
        usWinAscent=asc, usWinDescent=desc, sxHeight=460, sCapHeight=640,
        fsSelection=0x80 | 0x40,               # USE_TYPO_METRICS | REGULAR
        ulCodePageRange1=(1 << 0) | (1 << 6),  # Latin 1, Arabic
    )
    fb.setupPost()
    fb.addOpenTypeFeatures(fea)
    font = fb.font
    font["OS/2"].recalcUnicodeRanges(font)
    return font


def set_static_names(font, family, style, weight):
    """Regular and Bold share the family name; other weights get their own."""
    family, ps = names_of(family)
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


def build_family(style_cls):
    st = style_cls()
    family = st.family
    out = FONTS / family
    if out.exists():
        shutil.rmtree(out)
    for sub in ("variable", "ttf", "webfonts"):
        (out / sub).mkdir(parents=True)
    work = BUILD / family
    work.mkdir(parents=True, exist_ok=True)

    glyph_sets = [glyphset.build(st, value) for _, _, value in st.masters]
    asc, desc = vertical_metrics(glyph_sets)

    doc = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.tag, axis.name = "wght", "Weight"
    axis.minimum, axis.default, axis.maximum = 300, 400, 700
    doc.addAxis(axis)
    for (weight, style, _), glyphs in zip(st.masters, glyph_sets):
        fea = features.build_fea(glyphs)
        (work / ("%s-%s.fea" % (family, style))).write_text(fea, encoding="utf-8")
        path = work / ("%s-%s-master.ttf" % (family, style))
        make_master(family, glyphs, fea, weight, style, asc, desc).save(path)
        src = SourceDescriptor()
        src.path, src.location = str(path), {"Weight": weight}
        src.familyName, src.styleName = names_of(family)[0], style
        doc.addSource(src)
    for weight, style in INSTANCES:
        inst = InstanceDescriptor()
        inst.location = {"Weight": weight}
        inst.familyName, inst.styleName = names_of(family)[0], style
        inst.postScriptFontName = "%s-%s" % (names_of(family)[1], style)
        doc.addInstance(inst)

    vf, _, _ = varLib.build(doc)
    buildStatTable(vf, [dict(tag="wght", name="Weight", values=[
        dict(value=300, name="Light"),
        dict(value=400, name="Regular", flags=0x2, linkedValue=700),
        dict(value=500, name="Medium"),
        dict(value=600, name="SemiBold"),
        dict(value=700, name="Bold"),
    ])], elidedFallbackName="Regular")
    vf["name"].setName(names_of(family)[1], 25, 3, 1, 0x409)
    glyf = vf["glyf"]
    for gname in vf.getGlyphOrder():  # strokes overlap on purpose: tell renderers
        g = glyf[gname]
        if g.numberOfContours > 0:
            g.flags[0] |= flagOverlapSimple
    vf_path = out / "variable" / ("%s[wght].ttf" % family)
    vf.save(vf_path)

    outputs = [vf_path]
    for weight, style in INSTANCES:
        f = instancer.instantiateVariableFont(
            TTFont(vf_path), {"wght": weight}, overlap=instancer.OverlapMode.REMOVE)
        set_static_names(f, family, style, weight)
        path = out / "ttf" / ("%s-%s.ttf" % (family, style))
        f.save(path)
        outputs.append(path)
    for path in outputs:
        f = TTFont(path)
        f.flavor = "woff2"
        f.save(out / "webfonts" / (path.stem + ".woff2"))
    print("%-8s ascender %d, descender %d, %d glyphs" % (family, asc, desc, len(glyph_sets[0])))


def main(names):
    if BUILD.exists():
        shutil.rmtree(BUILD)
    for cls in styles.FAMILIES:
        if not names or cls.family in names:
            build_family(cls)


if __name__ == "__main__":
    main(sys.argv[1:])
