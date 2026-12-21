"""Write index.html: the showcase of every family in the collection.

    .venv/Scripts/python tools/showcase.py

Each family module gives FAMILY, PASHTO, MEANING, DESCRIPTION and INSTANCES.
The page loads the fonts from fonts/<Family>/variable (or, for a family built
as separate static weights, fonts/<Family>/ttf), so it works straight from the
folder and on GitHub Pages.
"""
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from muska import pashto  # noqa: E402
from muska.families import FAMILIES, file_name, font_faces, is_static  # noqa: E402

ZWJ = "\u200d"
NON_JOIN_LEFT = set("اآأإدډذرړزژږوۀؤۍ")

ALPHABET = "ا ب پ ت ټ ث ج ځ چ څ ح خ د ډ ذ ر ړ ز ژ ږ س ش ښ ص ض ط ظ ع غ ف ق ک ګ ل م ن ڼ و ه ی ې ۍ ي ئ".split()

PANGRAM = "موسکا زموږ د کور ګل دی."
TEXT = ("پښتو ښکلې او خوږه ژبه ده. ماشومان سهار وختي ښوونځي ته ځي، "
        "کتابونه لولي او نوي شیان زده کوي. ښځې، سړي، زاړه او ځوانان ټول په "
        "یوه ټاټوبي کې ګډ ژوند کوي.")
WORDS = "ښوونځی · ډوډۍ · ګړندی · څښتن · ژوندون · ټاټوبی · لمر · سپوږمۍ"
# every letter of the Pashto alphabet (and آ) in four plain sentences
ALL_LETTERS = (
    "د ژمي په سړه شپه ښځې او ماشومان د تود اور تر څنګ ناست وو او چای یې څښه. "
    "ځوان ښوونکي ډېر صبر وکړ او ټولګي ته یې په لوړ غږ د جرګې کیسه وکړه. "
    "ظاهر خان ضعیف خو زړور او ثابت قدم سړی دی؛ تل حق وایي او له طمع ځان ساتي. "
    "ذکیې ډوډۍ پخه کړه او ویې ویل: «راشئ، په آسمان کې د سپوږمۍ رڼا وګورئ!»")
assert not [c for c in ALPHABET + ["آ"] if c not in ALL_LETTERS], "a letter is missing"
DIGITS = "۰۱۲۳۴۵۶۷۸۹ — ٠١٢٣٤٥٦٧٨٩ — ۱۴۰۵/۱۰/۰۱ — ٪۲۵"


def forms(ch):
    if ch in NON_JOIN_LEFT:
        return [ch, ZWJ + ch]
    return [ch, ch + ZWJ, ZWJ + ch + ZWJ, ZWJ + ch]


def family_section(fam, i):
    F = fam.FAMILY
    P = file_name(fam)
    weights = [w for w, _ in fam.INSTANCES]
    lo, hi = min(weights), max(weights)
    weight_rows = "".join(
        f"<div class=wrow><span class=wl>{html.escape(name)} {w}</span>"
        f"<span class=ws style='font-weight:{w}'>{PANGRAM}</span></div>"
        for w, name in fam.INSTANCES)
    letter_cells = "".join(
        "<div class=lc>" + "".join(f"<span>{t}</span>" for t in forms(ch)) + "</div>"
        for ch in ALPHABET)
    files = "".join(
        f"<a href='fonts/{P}/ttf/{P}-{name}.ttf'>{name}.ttf</a>" for _, name in fam.INSTANCES)
    variable = "" if is_static(fam) else f"\n     <a href='fonts/{P}/variable/{P}[wght].ttf'>variable</a>"
    step = 100 if is_static(fam) else 1   # static weights: the slider snaps to them
    return f"""
<section class=fam id='{P}' style="--f:'{F}'">
  <header>
    <div class=num>{i:02d}</div>
    <div><h2>{F}</h2><p class=meta>{html.escape(fam.DESCRIPTION)}</p></div>
    <div class=pname>{fam.PASHTO}</div>
  </header>
  <div class=hero>{PANGRAM}</div>
  <div class=tester>
    <label>Weight <input type=range min={lo} max={hi} step={step} value=400 data-target=t{i}></label>
    <label>Size <input type=range min=20 max=160 value=64 data-size=t{i}></label>
    <div id=t{i} class=tt contenteditable=true spellcheck=false>{TEXT}</div>
  </div>
  <h3>Weights</h3>{weight_rows}
  <h3>Letters in every joining form</h3><div class=letters>{letter_cells}</div>
  <h3>Words</h3><div class=words>{WORDS}</div>
  <h3>Every Pashto letter</h3><div class=words>{ALL_LETTERS}</div>
  <h3>Digits and punctuation</h3><div class=digits>{DIGITS}</div><div class=digits>، ؛ ؟ ! ۔ « » ‹ › “ ” ‘ ’ ( ) - – — …</div><div class=digits>«ښه» ښه – ښه — ښه… ښه، ښه؛ ښه؟</div>
  <h3>Harakat</h3><div class=digits>بَ بِ بُ بّ بْ بً بٍ بٌ — مُسکا — پَښتو</div>
  <p class=files>Download: {files}{variable}</p>
</section>"""


def main():
    faces = "".join(font_faces(f, f.FAMILY, "fonts") for f in FAMILIES)
    nav = "".join(f"<a href='#{file_name(f)}' style=\"font-family:'{f.FAMILY}'\">{f.PASHTO}<small>{f.FAMILY}</small></a>"
                  for f in FAMILIES)
    sections = "".join(family_section(f, i + 1) for i, f in enumerate(FAMILIES))
    first = FAMILIES[0].FAMILY
    page = f"""<!doctype html>
<html lang=ps dir=rtl><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Muska Fonts — موسکا</title>
<style>
{faces}
:root{{--ink:#1b1b1f;--paper:#f6f3ee;--muted:#76706a;--line:#ddd6cc;--accent:#b4442c}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 system-ui,'Segoe UI',sans-serif}}
.top{{padding:64px 6vw 40px;border-bottom:1px solid var(--line)}}
.top h1{{font-family:'{first}';font-size:clamp(72px,12vw,180px);font-weight:700;margin:0;line-height:1.3}}
.top p{{direction:ltr;text-align:right;color:var(--muted);max-width:60ch;margin:8px 0 0 auto}}
nav{{display:flex;flex-wrap:wrap;gap:12px;margin-top:28px}}
nav a{{text-decoration:none;color:var(--ink);border:1px solid var(--line);padding:6px 18px 2px;font-size:32px;background:#fff}}
nav a small{{display:block;font:12px system-ui;color:var(--muted);direction:ltr}}
.fam{{padding:48px 6vw;border-bottom:1px solid var(--line)}}
.fam header{{display:flex;gap:24px;align-items:center;direction:ltr}}
.num{{font:600 14px system-ui;color:var(--accent)}}
.fam h2{{margin:0;font:600 28px system-ui}}
.meta{{margin:0;color:var(--muted)}}
.pname{{margin-left:auto;font-family:var(--f);font-size:56px;font-weight:700}}
.hero{{font-family:var(--f);font-size:clamp(48px,8vw,120px);line-height:1.6;margin:12px 0}}
h3{{font:600 13px system-ui;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);direction:ltr;text-align:left;margin:32px 0 8px}}
.wrow{{display:flex;align-items:baseline;gap:24px;border-top:1px solid var(--line)}}
.wl{{direction:ltr;font:13px system-ui;color:var(--muted);width:110px;flex:none}}
.ws{{font-family:var(--f);font-size:44px;line-height:1.8}}
.tester{{background:#fff;border:1px solid var(--line);padding:16px}}
.tester label{{direction:ltr;font:13px system-ui;color:var(--muted);margin-left:24px;display:inline-flex;gap:8px;align-items:center}}
.tt{{font-family:var(--f);font-size:64px;line-height:1.8;outline:none;margin-top:8px}}
.letters{{display:flex;flex-wrap:wrap;gap:6px}}
.lc{{display:flex;gap:10px;background:#fff;border:1px solid var(--line);padding:0 10px;font-family:var(--f);font-size:46px;line-height:1.8}}
.words,.digits{{font-family:var(--f);font-size:40px;line-height:1.9}}
.files{{direction:ltr;text-align:left;font-size:14px;margin-top:28px}}
.files a{{color:var(--accent);margin-right:14px}}
footer{{padding:32px 6vw;color:var(--muted);direction:ltr;font-size:14px}}
</style>
<div class=top>
  <h1>موسکا</h1>
  <p>Muska Fonts: an original collection of Pashto typefaces. Every letter is drawn from zero.
     {len(FAMILIES)} famil{'y' if len(FAMILIES) == 1 else 'ies'}, each with its own skeleton and pen.</p>
  <nav>{nav}</nav>
</div>
{sections}
<footer>Muska Fonts · type in any tester above to try your own text.</footer>
<script>
document.querySelectorAll('input[data-target]').forEach(r=>r.oninput=()=>document.getElementById(r.dataset.target).style.fontWeight=r.value);
document.querySelectorAll('input[data-size]').forEach(r=>r.oninput=()=>document.getElementById(r.dataset.size).style.fontSize=r.value+'px');
</script>
</html>
"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print("index.html:", len(FAMILIES), "families")


if __name__ == "__main__":
    main()
