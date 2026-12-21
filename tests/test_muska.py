"""Tests for every original family of the Muska collection.

Run after building:  .venv/Scripts/python build.py && .venv/Scripts/python -m pytest -q

What is checked, for every family and every master weight:
  outlines   no contour folds over itself; every weight has the same points
  dots       decorations (dots, rings, hamzas) keep clear of their letter
  joins      joining strokes end exactly on the glyph edge, on the baseline
  shaping    every letter gets its isolated / initial / medial / final form
             through HarfBuzz; لا ligatures form
  spacing    every pair of letters, in every joining context: joined letters
             meet without overlapping, others keep a clear gap, and no dot
             touches a neighbour
  marks      harakat sit clear of the letter they belong to
  text       real Pashto sentences shape without missing glyphs
  files      static, variable and web fonts exist, are named, are not clipped,
             and pass the OpenType Sanitizer (OTS)
"""
import functools
from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from muska import checks, glyphset
from muska import pashto as ps
from muska.families import FAMILIES, file_name, is_static

ROOT = Path(__file__).resolve().parents[1]
FAMS = {f.FAMILY: f for f in FAMILIES}
MASTERS = [(f.FAMILY, w, st, v) for f in FAMILIES for (w, st, v) in f.MASTERS]
MASTER_IDS = ["%s-%s" % (f, st) for f, w, st, v in MASTERS]
ZWJ = "\u200d"

MIN_GAP = 40        # units between letters that do not join
MIN_DECO = 30       # units between a dot / ring / hamza and any other ink
MIN_MARK = 25       # units between a haraka and its letter

SENTENCES = [
    "موسکا زموږ د کور ګل دی.",
    "پښتو ښکلې او خوږه ژبه ده.",
    "ښځې، سړي، ماشومان او زاړه ټول په یوه ټاټوبي کې ژوند کوي.",
    "ځوان ښوونکی هره ورځ ښوونځي ته ځي او ماشومانو ته لیک لوست ورزده کوي.",
    "د غره په لمن کې یو وړوکی کلی دی چې څښاک یې د چینې اوبه دي.",
    "ډېر ښه، مننه! ستاسو نوم څه دی؟",
    "۱۲۳۴۵۶۷۸۹۰ کاله، ٪۵۰، «پښتو»",
]


def vf_path(family):
    ps = file_name(FAMS[family])
    return ROOT / "fonts" / ps / "variable" / ("%s[wght].ttf" % ps)


def static_path(family, style):
    ps = file_name(FAMS[family])
    return ROOT / "fonts" / ps / "ttf" / ("%s-%s.ttf" % (ps, style))


def font_path(family, weight):
    """The file that renders `family` at `weight`: the variable font, or for
    a static family the static file of that weight."""
    fam = FAMS[family]
    if is_static(fam):
        style = dict(fam.INSTANCES)[weight]
        return static_path(family, style)
    return vf_path(family)


@functools.lru_cache(maxsize=None)
def glyphs(family, value):
    return {g.name: g for g in glyphset.build(FAMS[family], value)}


@functools.lru_cache(maxsize=None)
def ink(family, value, name, part="all"):
    g = glyphs(family, value)[name]
    cs = [c for c, t in zip(g.contours, g.tags) if part == "all" or t == part]
    return checks.Ink(cs)


@functools.lru_cache(maxsize=None)
def hb_font(family, weight):
    blob = hb.Blob.from_file_path(str(font_path(family, weight)))
    font = hb.Font(hb.Face(blob))
    if not is_static(FAMS[family]):
        font.set_variations({"wght": weight})
    return font


def shape(family, weight, text):
    font = hb_font(family, weight)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {})
    out, x = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((font.glyph_to_string(info.codepoint), x + pos.x_offset, pos.y_offset))
        x += pos.x_advance
    return out          # visual order, left to right


def joins_left(name):
    return name.endswith(".init") or name.endswith(".medi") or name == "uni0640"


def joins_right(name):
    return name.endswith(".medi") or name.endswith(".fina") or name == "uni0640"


# ---------------------------------------------------------------------------
# Outlines

@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_no_folded_contours(family, weight, style, value):
    bad = checks.folded_glyphs(glyphs(family, value).values())
    assert not bad, "folded contours: %s" % bad[:20]


@pytest.mark.parametrize("family", list(FAMS))
def test_masters_are_compatible(family):
    if is_static(FAMS[family]):
        pytest.skip("static family: every weight is drawn on its own")
    sets = [glyphs(family, v) for _, _, v in FAMS[family].MASTERS]
    names = [list(s) for s in sets]
    assert all(n == names[0] for n in names)
    for name in names[0]:
        shapes = [[(len(c), tuple(p[2] for p in c)) for c in s[name].contours] for s in sets]
        assert all(sh == shapes[0] for sh in shapes), name


# ---------------------------------------------------------------------------
# Dots inside a letter

@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_decorations_clear_of_their_letter(family, weight, style, value):
    problems = []
    for g in glyphs(family, value).values():
        if g.kind != "base" or "deco" not in g.tags or "body" not in g.tags:
            continue
        body = [c for c, t in zip(g.contours, g.tags) if t == "body"]
        decos = [c for c, t in zip(g.contours, g.tags) if t == "deco"]
        bi = checks.Ink(body)
        for i, d in enumerate(decos):
            di = checks.Ink([d])
            dist = di.distance(bi, MIN_DECO + 1)
            if dist < MIN_DECO or checks.overlap_area([d], body) > 0:
                problems.append((g.name, "deco %d to body" % i, round(dist, 1)))
            for j in range(i + 1, len(decos)):
                d2 = checks.Ink([decos[j]]).distance(di, 21)
                if d2 < 20 and checks.overlap_area([d], [decos[j]]) == 0:
                    problems.append((g.name, "deco %d to deco %d" % (i, j), round(d2, 1)))
    assert not problems, problems[:30]


# ---------------------------------------------------------------------------
# Joining edges

@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_joining_strokes_meet_the_edges(family, weight, style, value):
    S = FAMS[family].Params(value).S
    problems = []
    for g in glyphs(family, value).values():
        body = [p for c, t in zip(g.contours, g.tags) if t == "body" for p in c]
        if not body:
            continue
        for side, x_edge, wanted in (("left", 0, joins_left(g.name)),
                                     ("right", g.advance, joins_right(g.name))):
            if not wanted:
                continue
            ys = [p[1] for p in body if abs(p[0] - x_edge) <= 1]
            if not ys or min(ys) > 1 or max(ys) < S - 1:
                problems.append((g.name, side, "edge stroke y", (min(ys), max(ys)) if ys else None))
            xs = [p[0] for p in body]
            if side == "left" and min(xs) < -1:
                problems.append((g.name, side, "ink beyond the edge", min(xs)))
            if side == "right" and max(xs) > g.advance + 1:
                problems.append((g.name, side, "ink beyond the edge", max(xs) - g.advance))
    assert not problems, problems[:30]


# ---------------------------------------------------------------------------
# Shaping

def expected(letter, form):
    forms = letter.forms()
    if form in forms:
        return ps.glyph_name(letter.cp, form)
    # a right-joining letter cannot join forward: init -> isol, medi -> fina
    return ps.glyph_name(letter.cp, {"init": "isol", "medi": "fina"}.get(form, "isol"))


CONTEXTS = {"isol": "%s", "init": "%s" + ZWJ, "medi": ZWJ + "%s" + ZWJ, "fina": ZWJ + "%s"}


@pytest.mark.parametrize("family", list(FAMS))
@pytest.mark.parametrize("form", list(CONTEXTS))
def test_every_letter_gets_its_joining_form(family, form):
    wrong = []
    for L in ps.LETTERS:
        if L.joining == "U" and form != "isol":
            continue
        got = [n for n, _, _ in shape(family, 400, CONTEXTS[form] % chr(L.cp))
               if n not in ("uni200D", "space")]
        if got != [expected(L, form)]:
            wrong.append((chr(L.cp), got, expected(L, form)))
    assert not wrong, wrong


@pytest.mark.parametrize("family", list(FAMS))
def test_lam_alef_ligatures(family):
    for alef_cp, _ in ps.LAM_ALEF:
        a = chr(alef_cp)
        assert [n for n, _, _ in shape(family, 400, "ل" + a)] == [ps.lamalef_name(alef_cp, "isol")]
        got = [n for n, _, _ in shape(family, 400, "ب" + "ل" + a)]
        assert got == [ps.lamalef_name(alef_cp, "fina"), "uni0628.init"]


# ---------------------------------------------------------------------------
# Spacing: every pair of letters in every joining context

PAIR_LETTERS = [chr(L.cp) for L in ps.LETTERS] + ["لا"]


def pair_texts():
    for a in PAIR_LETTERS:
        for b in PAIR_LETTERS:
            for ctx in ("%s%s", ZWJ + "%s%s", "%s%s" + ZWJ, ZWJ + "%s%s" + ZWJ):
                yield ctx % (a, b)


def spacing_problems(family, weight, value, texts):
    problems = []
    seen = set()
    for text in texts:
        run = [(n, x, y) for n, x, y in shape(family, weight, text) if n not in ("uni200D", "space")]
        for i in range(len(run)):
            for k in (1, 2):
                if i + k >= len(run):
                    continue
                (lname, lx, ly), (rname, rx, ry) = run[i], run[i + k]   # left, right on the page
                key = (lname, rname, rx - lx, k)
                if key in seen:
                    continue
                seen.add(key)
                shift = (lx - rx, ly - ry)   # left glyph relative to the right one
                joined = k == 1 and joins_right(lname) and joins_left(rname)
                if joined:
                    L, R = glyphs(family, value)[lname], glyphs(family, value)[rname]
                    lb = [c for c, t in zip(L.contours, L.tags) if t == "body"]
                    rb = [c for c, t in zip(R.contours, R.tags) if t == "body"]
                    area = checks.overlap_area(lb, rb, shift, (0, 0))
                    if area > 2:
                        problems.append((text, lname, rname, "joined bodies overlap", round(area)))
                    for a_name, b_name, sgn in ((lname, rname, 1), (rname, lname, -1)):
                        dk = ink(family, value, a_name, "deco")
                        if dk.tree is None:
                            continue
                        sh = shift if sgn == 1 else (-shift[0], -shift[1])
                        d = _dist(dk, ink(family, value, b_name), sh, MIN_DECO + 1)
                        if d < MIN_DECO:
                            problems.append((text, a_name, b_name, "dot near neighbour", round(d, 1)))
                else:
                    d = _dist(ink(family, value, lname), ink(family, value, rname), shift, MIN_GAP + 1)
                    if d < MIN_GAP:
                        problems.append((text, lname, rname, "too close", round(d, 1)))
    return problems


def _dist(a, b, shift, limit):
    """Distance between ink a moved by shift and ink b."""
    import numpy as np
    if a.tree is None or b.tree is None:
        return float("inf")
    ax0, ay0, ax1, ay1 = a.box
    bx0, by0, bx1, by1 = b.box
    ax0, ax1, ay0, ay1 = ax0 + shift[0], ax1 + shift[0], ay0 + shift[1], ay1 + shift[1]
    gx = max(ax0 - bx1, bx0 - ax1, 0)
    gy = max(ay0 - by1, by0 - ay1, 0)
    if (gx * gx + gy * gy) ** 0.5 > limit:
        return float("inf")
    d, _ = b.tree.query(a.pts + np.array(shift), k=1, distance_upper_bound=limit)
    return float(d.min())


@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_letter_pairs_keep_clear(family, weight, style, value):
    problems = spacing_problems(family, weight, value, pair_texts())
    assert not problems, "%d problems, first ones: %s" % (len(problems), problems[:25])


@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_sentences_keep_clear(family, weight, style, value):
    words = [w for s in SENTENCES for w in s.split()]
    problems = spacing_problems(family, weight, value, words)
    assert not problems, problems[:25]


# ---------------------------------------------------------------------------
# Harakat

@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_marks_sit_clear_of_their_letter(family, weight, style, value):
    gs = glyphs(family, value)
    marks = [g for g in gs.values() if g.kind == "mark"]
    problems = []
    for base in gs.values():
        if base.kind != "base" or "top" not in base.anchors or not base.contours:
            continue
        bi = ink(family, value, base.name)
        for m in marks:
            top = m.anchors["stack"][1] > 0
            ax, ay = base.anchors["top" if top else "bottom"]
            d = _dist(ink(family, value, m.name), bi, (ax, ay), MIN_MARK + 1)
            if d < MIN_MARK:
                problems.append((base.name, m.name, round(d, 1)))
    assert not problems, problems[:30]


@pytest.mark.parametrize("family", list(FAMS))
def test_marks_are_positioned_by_shaping(family):
    for text, top in (("بَ", True), ("بِ", False), ("بُّ", True), ("بٍ", False)):
        run = shape(family, 400, text)
        marks = [r for r in run if r[0] != "uni0628"]
        assert marks and all((y > 0) == top for _, _, y in marks), (text, run)


# ---------------------------------------------------------------------------
# Real text

@pytest.mark.parametrize("family", list(FAMS))
def test_sentences_have_no_missing_glyphs(family):
    for s in SENTENCES:
        names = [n for n, _, _ in shape(family, 400, s)]
        assert ".notdef" not in names, s


# ---------------------------------------------------------------------------
# Files

@pytest.mark.parametrize("family", list(FAMS))
def test_font_files_exist_and_are_named(family):
    fam = FAMS[family]
    assert vf_path(family).exists() != is_static(fam)
    for weight, style in fam.INSTANCES:
        ps = file_name(fam)
        path = ROOT / "fonts" / ps / "ttf" / ("%s-%s.ttf" % (ps, style))
        assert path.exists(), path
        f = TTFont(path)
        name = f["name"]
        assert name.getDebugName(4) == "%s %s" % (family, style)
        assert f["OS/2"].usWeightClass == weight
        assert f["OS/2"].fsType == 0
    n_web = len(list((ROOT / "fonts" / file_name(fam) / "webfonts").glob("*.woff2")))
    assert n_web == len(fam.INSTANCES) + (0 if is_static(fam) else 1)


@pytest.mark.parametrize("family", list(FAMS))
def test_nothing_is_clipped(family):
    folder = ROOT / "fonts" / file_name(FAMS[family])
    for path in sorted(folder.glob("*/*.ttf")):
        f = TTFont(path)
        os2, head = f["OS/2"], f["head"]
        assert head.yMax <= os2.usWinAscent and -head.yMin <= os2.usWinDescent, path.name
        assert f["hhea"].ascent >= head.yMax and -f["hhea"].descent >= -head.yMin, path.name


@pytest.mark.parametrize("family", list(FAMS))
def test_every_file_passes_the_opentype_sanitizer(family):
    """OTS is the validator Chrome and Firefox run on every font, on every
    system: a file it rejects would fail somewhere. Every static, variable
    and web font must pass it."""
    import ots
    folder = ROOT / "fonts" / file_name(FAMS[family])
    files = sorted(folder.glob("*/*.ttf")) + sorted(folder.glob("*/*.woff2"))
    fam = FAMS[family]
    assert len(files) == 2 * (len(fam.INSTANCES) + (0 if is_static(fam) else 1))
    bad = []
    for path in files:
        result = ots.sanitize(str(path), capture_output=True)
        if result.returncode != 0:
            bad.append((path.name, result.stderr.decode(errors="replace")[-300:]))
    assert not bad, bad
