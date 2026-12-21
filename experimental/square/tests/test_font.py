"""Checks on the built fonts. Run after build.py:

    .venv/Scripts/python -m pytest -q
"""
from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = ["Muska", "Spogmai", "Almas", "Rana", "Ghar", "Storay"]
VFS = [ROOT / "fonts" / f / "variable" / ("%s[wght].ttf" % f) for f in FAMILIES]
STATICS = [p for f in FAMILIES for p in sorted((ROOT / "fonts" / f / "ttf").glob("*.ttf"))]
ZWJ = "\u200d"
fam = pytest.mark.parametrize("VF", VFS, ids=FAMILIES)

# The 44 letters of the Pashto alphabet
PASHTO = "ا ب پ ت ټ ث ج ځ چ څ ح خ د ډ ذ ر ړ ز ږ ژ س ش ښ ص ض ط ظ ع غ ف ق ک ګ ل م ن ڼ و ه ي ې ی ۍ ئ".split()
# Unicode joining type R (join only to the letter before)
RIGHT_JOINING = set("ا آ أ إ د ډ ذ ر ړ ز ږ ژ و ؤ ۍ ة".split())


def shape(path, text, wght=None):
    face = hb.Face(hb.Blob.from_file_path(str(path)))
    font = hb.Font(face)
    if wght is not None:
        font.set_variations({"wght": wght})
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {})
    names = [font.glyph_to_string(i.codepoint) for i in buf.glyph_infos]
    # HarfBuzz shows ZWJ/ZWNJ as an invisible zero-width space glyph: drop it
    keep = [k for k, (n, p) in enumerate(zip(names, buf.glyph_positions))
            if not (n == "space" and p.x_advance == 0)]
    return [names[k] for k in keep], [buf.glyph_positions[k] for k in keep]


@pytest.mark.parametrize("family", FAMILIES)
def test_fonts_exist(family):
    assert (ROOT / "fonts" / family / "variable" / ("%s[wght].ttf" % family)).exists()
    stems = sorted(p.stem for p in (ROOT / "fonts" / family / "ttf").glob("*.ttf"))
    assert stems == sorted(family + "-" + s for s in ("Light", "Regular", "Medium", "SemiBold", "Bold"))
    assert len(list((ROOT / "fonts" / family / "webfonts").glob("*.woff2"))) == 6


@fam
def test_alphabet_and_digits_are_covered(VF):
    cmap = TTFont(VF).getBestCmap()
    wanted = [ord(c) for c in PASHTO] + list(range(0x06F0, 0x06FA)) + list(range(0x0660, 0x066A))
    wanted += [ord(c) for c in "، ؛ ؟ ٪ « » . ! ( ) ـ".split()] + [0x064E, 0x0650, 0x064F, 0x0652, 0x0651]
    wanted += list(range(0x41, 0x5B)) + list(range(0x61, 0x7B)) + list(range(0x30, 0x3A))
    missing = [hex(u) for u in wanted if u not in cmap]
    assert not missing


@fam
@pytest.mark.parametrize("letter", PASHTO)
def test_joining_forms(VF, letter):
    base = "uni%04X" % ord(letter)
    cases = {"isol": letter, "fina": ZWJ + letter}
    if letter not in RIGHT_JOINING:
        cases.update({"init": letter + ZWJ, "medi": ZWJ + letter + ZWJ})
    for form, text in cases.items():
        names, _ = shape(VF, text)
        expected = base if form == "isol" else base + "." + form
        assert names == [expected], (form, names)


@fam
def test_right_joining_letters_break_the_word(VF):
    # ۍ joins only to the letter before it, never to the next one
    names, _ = shape(VF, "ۍب")
    assert names == ["uni0628", "uni06CD"]  # glyphs come out in visual order


@fam
def test_lam_alef_ligatures(VF):
    assert shape(VF, "لا")[0] == ["uni06440627"]
    assert shape(VF, "بلا")[0] == ["uni06440627.fina", "uni0628.init"]
    assert shape(VF, "لأ")[0] == ["uni06440623"]
    # a vowel mark between lam and alef must not stop the ligature
    names, _ = shape(VF, "لَا")
    assert "uni06440627" in names and "uni0644.init" not in names


@fam
@pytest.mark.parametrize("wght", [300, 400, 700])
def test_marks_sit_above_and_below(VF, wght):
    def offsets(text):
        names, pos = shape(VF, text, wght)  # output is in visual order
        return {n: p.y_offset for n, p in zip(names, pos)}

    assert offsets("بَ")["uni064E"] > 0          # zwar above
    assert offsets("بِ")["uni0650"] < 0          # zer below
    stacked = offsets("بَّ")                     # shadd, then zwar on top of it
    assert stacked["uni064E"] > stacked["uni0651"] > 0


@pytest.mark.parametrize("path", STATICS, ids=lambda p: p.stem)
def test_join_strokes_meet_the_glyph_edges(path):
    """A joining form must reach x=0 (left) or its advance (right) on the
    baseline stroke, or a visible gap appears between letters."""
    font = TTFont(path)
    glyf, hmtx = font["glyf"], font["hmtx"]
    for name in font.getGlyphOrder():
        form = name.rsplit(".", 1)[-1] if "." in name else ""
        if form not in ("init", "medi", "fina"):
            continue
        coords = glyf[name].getCoordinates(glyf)[0]
        adv = hmtx[name][0]
        if path.stem.startswith("Storay"):
            # pixel family: a pixel must sit in the first / last grid cell
            # of the two baseline rows, so the pixel run continues
            cell = 50
            base = [(x, y) for x, y in coords if 0 <= y <= 2 * cell]
            if form in ("init", "medi"):
                assert any(x < cell for x, _ in base), (name, "left join")
            if form in ("medi", "fina"):
                assert any(x > adv - cell for x, _ in base), (name, "right join")
            continue
        if form in ("init", "medi"):
            ys = [y for x, y in coords if x == 0]
            assert 0 in ys and max(ys) >= 40, (name, "left join")
        if form in ("medi", "fina"):
            ys = [y for x, y in coords if x == adv]
            assert 0 in ys and max(ys) >= 40, (name, "right join")


@pytest.mark.parametrize("path", STATICS, ids=lambda p: p.stem)
def test_nothing_is_clipped(path):
    """Windows clips anything outside usWinAscent / usWinDescent."""
    font = TTFont(path)
    os2, glyf = font["OS/2"], font["glyf"]
    for name in font.getGlyphOrder():
        g = glyf[name]
        if g.numberOfContours:
            assert g.yMax <= os2.usWinAscent and -g.yMin <= os2.usWinDescent, name


@fam
def test_sample_text_has_no_missing_glyphs(VF):
    text = "زما ګران هېواد افغانستان دی. ماشومان په ښوونځي کې لوست کوي. ښه راغلاست! ۱۴۰۵ Kabul 2026?"
    names, _ = shape(VF, text)
    assert ".notdef" not in names


@fam
def test_variable_axis_and_instances(VF):
    font = TTFont(VF)
    axis = font["fvar"].axes[0]
    assert (axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) == ("wght", 300, 400, 700)
    names = {font["name"].getDebugName(i.subfamilyNameID) for i in font["fvar"].instances}
    assert names == {"Light", "Regular", "Medium", "SemiBold", "Bold"}


@pytest.mark.parametrize("path", STATICS, ids=lambda p: p.stem)
def test_static_naming(path):
    font = TTFont(path)
    family, style = path.stem.split("-")
    family += " Prototype"            # prototypes are named apart (see build.py)
    name = font["name"]
    assert name.getDebugName(6) == family.replace(" ", "") + "-" + style
    assert font["OS/2"].usWeightClass == {"Light": 300, "Regular": 400, "Medium": 500,
                                          "SemiBold": 600, "Bold": 700}[style]
    if style in ("Regular", "Bold"):
        assert name.getDebugName(1) == family
    else:
        assert name.getDebugName(16) == family and name.getDebugName(17) == style
