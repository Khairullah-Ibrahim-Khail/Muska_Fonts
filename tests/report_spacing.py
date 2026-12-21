"""Summarise spacing problems by glyph pair and kind (a design aid).

    .venv/Scripts/python tests/report_spacing.py [Family]
"""
import collections
import sys

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")
from tests.test_muska import FAMS, pair_texts, spacing_problems  # noqa: E402

family = sys.argv[1] if len(sys.argv) > 1 else "Muska"
for weight, style, value in FAMS[family].MASTERS:
    probs = spacing_problems(family, weight, value, pair_texts())
    by_kind = collections.Counter(p[3] for p in probs)
    print("==", style, len(probs), dict(by_kind))
    pairs = collections.defaultdict(list)
    for text, a, b, kind, v in probs:
        pairs[(kind, a.split(".")[0] + "." + (a.split(".")[1] if "." in a else "isol"),
               b.split(".")[0] + "." + (b.split(".")[1] if "." in b else "isol"))].append(v)
    # group by the first glyph's skeleton family
    agg = collections.Counter()
    worst = {}
    for (kind, a, b), vs in pairs.items():
        agg[(kind, a)] += 1
        worst[(kind, a)] = min(worst.get((kind, a), 1e9), min(vs)) if kind != "joined bodies overlap" else max(worst.get((kind, a), 0), max(vs))
    for (kind, a), n in sorted(agg.items(), key=lambda kv: -kv[1])[:40]:
        print("   %-24s %-16s partners=%3d worst=%s" % (kind, a, n, worst[(kind, a)]))
