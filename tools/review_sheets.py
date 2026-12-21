"""Make the visual review sheets of one family: every letter, every joining
form, in each master weight, large, with a reference font beside it.

    .venv/Scripts/python tools/review_sheets.py Muska

Writes build/review/<Family>/<group>.html. Each row is one letter; its
isolated, initial, medial and final forms are shown in every weight, then
the same forms in the system font (Segoe UI) as a reference, then the forms
joined to ب on both sides, so joins and spacing can be judged.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from muska.families import FAMILIES, file_name  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ZWJ = "&zwj;"
GROUPS = {
    "1-teeth": "ا ب پ ت ټ ث ن ڼ ی ي ې ۍ ئ",
    "2-jeem-ain": "ج ځ چ څ ح خ ع غ",
    "3-dal-reh-waw": "د ډ ذ ر ړ ز ژ ږ و ؤ",
    "4-seen-sad-tah": "س ش ښ ص ض ط ظ",
    "5-feh-kaf-lam-meem-heh": "ف ق ک ګ گ ل م ه ة لا ء آ أ إ",
}
RIGHT_JOINING = set("اآأإدډذرړزژږوؤۍة") | {"لا"}


def forms(ch):
    if ch == "ء":
        return [ch]
    if ch in RIGHT_JOINING:
        return [ch, ZWJ + ch]
    return [ch, ch + ZWJ, ZWJ + ch + ZWJ, ZWJ + ch]


def sheet(fam, letters):
    weights = [w for w, _, _ in fam.MASTERS]
    ps = file_name(fam)
    url = (ROOT / "fonts" / ps / "variable" / ("%s[wght].ttf" % ps)).as_uri()
    rows = []
    for ch in letters.split():
        cells = []
        for w in weights:
            cells.append("<td class=f style='font-weight:%d'>%s</td>" % (w, " ".join(forms(ch))))
        cells.append("<td class=ref>%s</td>" % " ".join(forms(ch)))
        cells.append("<td class=f style='font-weight:400'>ب%sب %s</td>" % (ch, ch * 3))
        rows.append("<tr>%s</tr>" % "".join(cells))
    head = "".join("<th>%d</th>" % w for w in weights) + "<th>Segoe UI</th><th>in words (400)</th>"
    return """<!doctype html><meta charset=utf-8>
<style>@font-face{font-family:F;src:url('%s');font-weight:100 900}
body{margin:6px;background:#fff;direction:rtl}
table{border-collapse:collapse} td,th{border:1px solid #ddd;padding:0 10px}
th{font:12px sans-serif;color:#666}
.f{font-family:F;font-size:76px;line-height:1.8;white-space:nowrap}
.ref{font-family:'Segoe UI';font-size:40px;color:#b33;white-space:nowrap}
</style><table><tr>%s</tr>%s</table>""" % (url, head, "".join(rows))


def main(family):
    fam = next(f for f in FAMILIES if family in (f.FAMILY, file_name(f)))
    out = ROOT / "build" / "review" / file_name(fam)
    out.mkdir(parents=True, exist_ok=True)
    for name, letters in GROUPS.items():
        (out / (name + ".html")).write_text(sheet(fam, letters), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "Muska")
