"""Measure what the font files actually contain, and write it as Markdown.

    .venv/Scripts/python tools/inventory.py > docs/audit/inventory.md

For every family (finished families in fonts/, prototypes in
experimental/square/fonts/): files, names, weights, axes and instances,
glyph count, the characters it covers (by Unicode block, and the Pashto
alphabet one by one), OpenType features and language systems, and vertical
metrics. Everything is read from the font files, nothing is assumed.
"""
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SETS = [("Finished families", ROOT / "fonts"), ("Prototypes", ROOT / "experimental" / "square" / "fonts")]

PASHTO = "ا آ ب پ ت ټ ث ج ځ چ څ ح خ د ډ ذ ر ړ ز ږ ژ س ش ښ ص ض ط ظ ع غ ف ق ک ګ ل م ن ڼ و ه ی ي ې ۍ ئ ء".split()
EXTRA = "أ إ ؤ ة ك گ ى".split()
BLOCKS = OrderedDict([
    ("Basic Latin letters A-Z a-z", [*range(0x41, 0x5B), *range(0x61, 0x7B)]),
    ("Basic Latin digits 0-9", list(range(0x30, 0x3A))),
    ("Basic Latin punctuation and symbols", [c for c in range(0x20, 0x7F)
                                            if not chr(c).isalnum()]),
    ("Latin-1 Supplement (A0-FF)", list(range(0xA0, 0x100))),
    ("Latin Extended-A (100-17F)", list(range(0x100, 0x180))),
    ("General Punctuation (2010-205E)", list(range(0x2010, 0x205F))),
    ("Arabic block (600-6FF), assigned", [c for c in range(0x600, 0x700)
                                          if unicodedata.category(chr(c)) != "Cn"]),
    ("Arabic Presentation Forms-B (FE70-FEFF)", list(range(0xFE70, 0xFEFF))),
])


def features(font):
    """{table: (sorted features, sorted 'script/lang' systems)}"""
    out = {}
    for tag in ("GSUB", "GPOS"):
        if tag not in font:
            continue
        t = font[tag].table
        feats = sorted({fr.FeatureTag for fr in t.FeatureList.FeatureRecord})
        systems = []
        for sr in t.ScriptList.ScriptRecord:
            systems.append("%s/dflt" % sr.ScriptTag)
            for lr in sr.Script.LangSysRecord:
                systems.append("%s/%s" % (sr.ScriptTag, lr.LangSysTag.strip()))
        out[tag] = (feats, sorted(set(systems)))
    return out


def describe(folder):
    ttfs = sorted((folder / "ttf").glob("*.ttf"))
    vfs = sorted((folder / "variable").glob("*.ttf")) if (folder / "variable").exists() else []
    woffs = sorted((folder / "webfonts").glob("*.woff2")) if (folder / "webfonts").exists() else []
    ref = TTFont(vfs[0] if vfs else ttfs[len(ttfs) // 2])
    name = ref["name"]
    cmap = ref.getBestCmap()
    lines = ["### %s" % (name.getDebugName(16) or name.getDebugName(1)), ""]
    lines.append("| | |")
    lines.append("|---|---|")
    lines.append("| Folder | `%s` |" % folder.relative_to(ROOT).as_posix())
    lines.append("| Files | %d static TTF, %d variable TTF, %d WOFF2 |" % (len(ttfs), len(vfs), len(woffs)))
    statics = []
    for p in ttfs:
        f = TTFont(p)
        statics.append("%s (%d)" % (f["name"].getDebugName(17) or f["name"].getDebugName(2),
                                     f["OS/2"].usWeightClass))
    lines.append("| Static weights | %s |" % ", ".join(statics))
    if vfs:
        ax = ref["fvar"].axes
        lines.append("| Axes | %s |" % ", ".join("%s %g-%g (default %g)" % (a.axisTag, a.minValue, a.maxValue, a.defaultValue) for a in ax))
        inst = [name.getDebugName(i.subfamilyNameID) for i in ref["fvar"].instances]
        lines.append("| Named instances | %s |" % ", ".join(inst))
    else:
        lines.append("| Axes | none (static only) |")
    lines.append("| Names | family \"%s\", PostScript \"%s\", %s |" % (
        name.getDebugName(16) or name.getDebugName(1), name.getDebugName(6), name.getDebugName(5)))
    lines.append("| Copyright | %s |" % name.getDebugName(0))
    lines.append("| License in font | %s |" % (name.getDebugName(13) or "none"))
    lines.append("| Glyphs | %d |" % len(ref.getGlyphOrder()))
    lines.append("| Mapped characters | %d |" % len(cmap))
    os2, hh = ref["OS/2"], ref["hhea"]
    lines.append("| Vertical metrics | hhea %d / %d, win %d / %d, UPM %d |" % (
        hh.ascent, hh.descent, os2.usWinAscent, os2.usWinDescent, ref["head"].unitsPerEm))
    for tag, (feats, systems) in features(ref).items():
        lines.append("| %s features | %s |" % (tag, " ".join(feats)))
        lines.append("| %s language systems | %s |" % (tag, " ".join(systems)))
    lines.append("")
    lines.append("| Unicode range | covered |")
    lines.append("|---|---|")
    for block, cps in BLOCKS.items():
        have = sum(1 for c in cps if c in cmap)
        lines.append("| %s | %d / %d |" % (block, have, len(cps)))
    miss = [c for c in PASHTO + EXTRA if ord(c) not in cmap]
    lines.append("| Pashto alphabet (%d letters) + %s | %s |" % (
        len(PASHTO), " ".join(EXTRA), "all present" if not miss else "missing " + " ".join(miss)))
    lines.append("")
    return lines


def main():
    out = ["# Font inventory", "",
           "Generated by `tools/inventory.py` from the font files themselves.", ""]
    for title, base in SETS:
        out += ["## " + title, ""]
        for folder in sorted(p for p in base.iterdir() if p.is_dir()):
            out += describe(folder)
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
