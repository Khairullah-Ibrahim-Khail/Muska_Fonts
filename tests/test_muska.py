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
  languages  Pashto, Persian and Arabic language systems shape like the default
  coverage   presentation forms map to their form; dashes, quotes, ellipsis,
             single guillemets and ۔ are drawn, their pieces kept apart
  files      static, variable and web fonts exist, are named, are not clipped,
             and pass the OpenType Sanitizer (OTS)
"""
import functools
from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from muska import checks, glyphset
from muska import curves as cv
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


def _fractions(contour):
    """Where each point sits along its contour, as a fraction of the way round."""
    acc = [0.0]
    for a, b in zip(contour, contour[1:] + contour[:1]):
        acc.append(acc[-1] + ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5)
    total = acc[-1] or 1.0
    return [s / total for s in acc[:-1]]


@pytest.mark.parametrize("family", list(FAMS))
def test_master_points_correspond(family):
    """Matching point counts are not enough: point i must be the same place
    of the letter in every master, or weights in between come out scrambled.
    A point keeps about the same position round its contour from the
    lightest to the heaviest master (a point that moved to the other end of
    a stroke would be some 0.4 of the way round away; good glyphs stay
    under 0.2, since heavier strokes only stretch the ends)."""
    if is_static(FAMS[family]):
        pytest.skip("static family: every weight is drawn on its own")
    (_, _, lo), (_, _, hi) = FAMS[family].MASTERS[0], FAMS[family].MASTERS[-1]
    a, b = glyphs(family, lo), glyphs(family, hi)
    bad = []
    for name in a:
        for i, (ca, cb) in enumerate(zip(a[name].contours, b[name].contours)):
            drift = max(min(abs(fa - fb) % 1, 1 - abs(fa - fb) % 1)
                        for fa, fb in zip(_fractions(ca), _fractions(cb)))
            if drift > 0.3:
                bad.append((name, i, round(drift, 2)))
    assert not bad, bad[:20]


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
    """On a joining side the baseline stroke (y 0..S) runs exactly
    cv.OVERLAP past the edge, so neighbours overlap and no seam shows; no
    other ink goes past the edge."""
    S = FAMS[family].Params(value).S
    ov = cv.OVERLAP
    problems = []
    for g in glyphs(family, value).values():
        body = [p for c, t in zip(g.contours, g.tags) if t == "body" for p in c]
        if not body:
            continue
        for side, x_edge, out, wanted in (("left", 0, -1, joins_left(g.name)),
                                          ("right", g.advance, 1, joins_right(g.name))):
            x_end = x_edge + out * ov
            past = [p for p in body if (p[0] - x_edge) * out > 1]
            if not wanted:
                if past:
                    problems.append((g.name, side, "ink past a non-joining edge"))
                continue
            ys = [p[1] for p in body if abs(p[0] - x_end) <= 1]
            if not ys or min(ys) > 1 or max(ys) < S - 1:
                problems.append((g.name, side, "stroke end y", (min(ys), max(ys)) if ys else None))
            far = [p for p in past if (p[0] - x_end) * out > 1]
            if far:
                problems.append((g.name, side, "ink beyond the overlap", far[0][:2]))
            tall = [p for p in past if p[1] < -1 or p[1] > S + 1]
            if tall:
                problems.append((g.name, side, "not a baseline stroke past the edge", tall[0][:2]))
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


def join_overlap_outside_band(left, right, shift, S):
    """Ink shared by two joined letters (the right one at the origin, the
    left one moved by shift), apart from the band where their joining
    strokes overlap on purpose: x within cv.OVERLAP of the joint (the right
    letter's left edge, x = 0) and y from 0 to S."""
    import pathops
    a = checks.to_path(left, *shift)
    b = checks.to_path(right)
    both = pathops.op(a, b, pathops.PathOp.INTERSECTION, fix_winding=True,
                      keep_starting_points=False)
    band = pathops.Path()
    pen = band.getPen()
    ov = cv.OVERLAP + 0.5
    pen.moveTo((-ov, -0.5)); pen.lineTo((ov, -0.5)); pen.lineTo((ov, S + 0.5))
    pen.lineTo((-ov, S + 0.5)); pen.closePath()
    rest = pathops.op(both, band, pathops.PathOp.DIFFERENCE, fix_winding=True,
                      keep_starting_points=False)
    return abs(rest.area)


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
                    # the joining strokes overlap by design (cv.OVERLAP each way,
                    # on the baseline at the joint): leave that band out
                    S = FAMS[family].Params(value).S
                    area = join_overlap_outside_band(lb, rb, shift, S)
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
# Languages, presentation forms and punctuation

LANGS = {"ps": "PAS ", "fa": "FAR ", "ar": "ARA "}


@pytest.mark.parametrize("family", list(FAMS))
def test_pashto_persian_arabic_language_systems(family):
    """Each language system lists exactly the features the default one does,
    and text tagged Pashto, Persian or Arabic shapes the same as untagged."""
    f = TTFont(font_path(family, 400))
    for table in ("GSUB", "GPOS"):
        scripts = {r.ScriptTag: r.Script for r in f[table].table.ScriptList.ScriptRecord}
        arab = scripts["arab"]
        langs = {r.LangSysTag: r.LangSys for r in arab.LangSysRecord}
        assert set(langs) == set(LANGS.values()), (table, sorted(langs))
        for tag, ls in langs.items():
            assert ls.FeatureIndex == arab.DefaultLangSys.FeatureIndex, (table, tag)
    font = hb_font(family, 400)
    for text in SENTENCES:
        plain = shape(family, 400, text)
        for lang in LANGS:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            buf.language = lang
            hb.shape(font, buf, {})
            got = [font.glyph_to_string(i.codepoint) for i in buf.glyph_infos]
            assert got == [n for n, _, _ in plain], (lang, text)


PRESENTATION = list(range(0xFB50, 0xFE00)) + list(range(0xFE70, 0xFF00))


@pytest.mark.parametrize("family", list(FAMS))
def test_presentation_forms_show_their_form(family):
    """Text stored as presentation-form characters shows the matching form."""
    wanted = {cp: name for name, cps in ps.presentation_forms().items() for cp in cps}
    assert len(wanted) > 140
    folder = ROOT / "fonts" / file_name(FAMS[family])
    for path in sorted(folder.glob("*/*.ttf")):
        cmap = TTFont(path).getBestCmap()
        got = {cp: n for cp, n in cmap.items() if cp in PRESENTATION}
        assert got == wanted, (path.name, set(got.items()) ^ set(wanted.items()))


NEW_PUNCT = [0x2010, 0x2011, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D,
             0x2026, 0x2039, 0x203A, 0x06D4]


@pytest.mark.parametrize("family", list(FAMS))
def test_general_punctuation_is_drawn(family):
    folder = ROOT / "fonts" / file_name(FAMS[family])
    for path in sorted(folder.glob("*/*.ttf")):
        f = TTFont(path)
        cmap = f.getBestCmap()
        missing = [hex(cp) for cp in NEW_PUNCT if cp not in cmap]
        assert not missing, (path.name, missing)
        assert cmap[0x2010] == cmap[0x2011] == cmap[0x002D]


def raster(contours, scale=0.5):
    """The glyph's ink as a pixel mask, `scale` pixels per unit (overlaps
    merged first, so the even-odd fill is exact)."""
    import numpy as np
    from PIL import Image, ImageDraw
    path = checks.to_path(contours)
    path.simplify(fix_winding=True)
    clean = _path_contours(path)
    if not clean:
        return np.zeros((1, 1), bool)
    xs = [x for c in clean for x, _ in c]
    ys = [y for c in clean for _, y in c]
    x0, y0 = min(xs) - 20, min(ys) - 20
    w = int((max(xs) - x0 + 20) * scale) + 1
    h = int((max(ys) - y0 + 20) * scale) + 1
    mask = np.zeros((h, w), bool)
    for c in clean:
        one = Image.new("1", (w, h), 0)
        ImageDraw.Draw(one).polygon([((x - x0) * scale, (y - y0) * scale) for x, y in c], fill=1)
        mask ^= np.array(one, bool)          # even-odd: holes cut out
    return mask


def pieces(contours, scale=0.5):
    """How many separate pieces of ink a glyph has, and the smallest gap
    between two of them, in units (measured on a raster, `scale` px/unit).
    Each piece is filled in first, so the lines of one Inline dot or ribbon
    count as one piece: only separate marks are compared."""
    from scipy import ndimage
    import numpy as np
    mask = ndimage.binary_fill_holes(raster(contours, scale))
    labels, n = ndimage.label(mask, structure=np.ones((3, 3)))
    gap = float("inf")
    for i in range(1, n + 1):
        dist = ndimage.distance_transform_edt(labels != i)
        others = (labels > 0) & (labels != i)
        if others.any():
            gap = min(gap, float(dist[others].min()) / scale)
    return n, gap


def counters(contours, scale=0.5, min_area=150):
    """Number of open counters (holes in the ink) of at least min_area
    square units: a counter that has nearly closed does not count."""
    from scipy import ndimage
    mask = raster(contours, scale)
    holes = ndimage.binary_fill_holes(mask) & ~mask
    labels, n = ndimage.label(holes)
    sizes = ndimage.sum(holes, labels, range(1, n + 1)) / (scale * scale)
    return int((sizes >= min_area).sum())


@pytest.mark.parametrize("family", list(FAMS))
def test_counters_stay_open_in_every_weight(family):
    """A loop (ه, و, ص, a damma, a ring) keeps its counter open in every
    weight: every glyph has the same number of counters in every master.
    A counter that fills in as the strokes get heavier shows up here."""
    fam = FAMS[family]
    sets = [glyphs(family, v) for _, _, v in fam.MASTERS]
    bad = []
    for name in sets[0]:
        n = [counters(s[name].contours) if s[name].contours else 0 for s in sets]
        if len(set(n)) > 1:
            bad.append((name, n))
    assert not bad, bad[:30]


def _path_contours(path):
    out, cur = [], []
    for verb, pts in path:
        if verb.name == "MOVE":
            cur = [pts[0]]
        elif verb.name in ("LINE", "QUAD", "CUBIC", "CONIC"):
            cur.extend(pts)
        elif verb.name == "CLOSE":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


@pytest.mark.parametrize("family,weight,style,value", MASTERS, ids=MASTER_IDS)
def test_punctuation_pieces_keep_apart(family, weight, style, value):
    """Dots, commas and chevrons in one punctuation glyph never touch or
    crowd each other: every two pieces of ink stay MIN_DECO units apart."""
    gs = glyphs(family, value)
    problems = []
    for cp in NEW_PUNCT + [0x003A, 0x061B, 0x060C, 0x00AB, 0x00BB, 0x0021, 0x061F, 0x066A, 0x0025]:
        name = "uni%04X" % cp
        if name not in gs:              # aliases share the hyphen's glyph
            continue
        n, gap = pieces(gs[name].contours)
        if gap < MIN_DECO:
            problems.append((name, n, round(gap, 1)))
    assert not problems, problems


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
