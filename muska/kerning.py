"""Kerning measured from the outlines.

One situation needs it in every family: the letter after ر ز ژ ږ ړ و ؤ.
Their tails run down and to the left, under the baseline, so with plain side
bearings the next letter starts far from their visible top and the word looks
broken in two. For each pair the next letter moves over the tail until its ink
comes `target` units from the tail's ink, and never further than `reach` of
the tail's width. A letter with dots or a bowl low on its right side (ب ن ی)
meets the tail early and barely moves; a letter that is clear under the
baseline (ا د ک) moves the whole way.

The values are measured separately for every master, so every weight gets its
own, and the pair test in tests/ checks the shaped result.
"""
import numpy as np
from scipy.spatial import cKDTree

from . import checks
from . import pashto as d

TAIL_RASM = ("reh", "waw")
STEP = 8


def _points(glyph):
    pts = [pt for c in glyph.contours for pt in checks.outline_points(c)]
    return np.array(pts, dtype=float).reshape(-1, 2)


def tail_names():
    out = []
    for L in d.LETTERS:
        for f in L.forms():
            if f in ("isol", "fina") and L.rasm_for(f) in TAIL_RASM:
                out.append(d.glyph_name(L.cp, f))
    return out


def follower_names():
    """Glyphs that can start the next joining group: isolated and initial
    forms, and the isolated لا ligatures."""
    out = []
    for L in d.LETTERS:
        for f in L.forms():
            if f in ("isol", "init"):
                out.append(d.glyph_name(L.cp, f))
    out += [d.lamalef_name(cp, "isol") for cp, _ in d.LAM_ALEF]
    return out


def measure(glyphs, target, reach):
    """{(tail, follower): k} for one master: how far (font units, >= 0) the
    follower may move toward the tail."""
    by = {g.name: g for g in glyphs}
    tails = [n for n in tail_names() if n in by]
    followers = [n for n in follower_names() if n in by]
    trees = {n: cKDTree(_points(by[n])) for n in followers}
    out = {}
    for t in tails:
        T = by[t]
        pts = _points(T)
        # how far the tail reaches left of the body above the baseline
        body = pts[pts[:, 1] > 0]
        tail_reach = (body[:, 0].min() - pts[:, 0].min()) if len(body) else 0
        limit = max(0.0, reach * tail_reach)
        for n in followers:
            N = by[n]
            best = 0
            k = STEP
            while k <= limit:
                # visual order, left to right: follower at 0, then the tail
                shifted = pts + np.array([N.advance - k, 0.0])
                dist, _ = trees[n].query(shifted, k=1)
                if dist.min() < target:
                    break
                best = k
                k += STEP
            out[(t, n)] = best
    return out
