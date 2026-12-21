# Muska Fonts — موسکا

An original collection of Pashto typefaces, named after Muska (موسکا).
Every letter is drawn from zero by code. No outline here is copied or traced
from an existing font.

## Families

| Family | Pashto | Style | State |
|---|---|---|---|
| **Muska** | موسکا | Modern Naskh structure, one stroke width, softly squared curves | reviewed ([log](docs/review/muska.md)) |
| **Muska Kufi** | موسکا کوفي | Square Kufi on a strict grid: right angles, flat ends, square dots | reviewed ([log](docs/review/kufi.md)) |
| **Muska Inline** | موسکا کرښې | Display: every stroke drawn as three parallel lines, round corners, framed square dots | reviewed ([log](docs/review/inline.md)) |
| **Rana** | رڼا | High contrast, Thin to Black: heavy horizontals, fine verticals, pointed ends, diamond dots, rings that hang from the stroke | reviewed ([log](docs/review/rana.md)) |

More families will be added one at a time. Each one has its own skeleton and
its own pen, and each one goes through the same tests and visual review.

Every family has:

- all 44 Pashto letters in every joining form, plus آ أ إ ة ك گ ى ؤ ء
- the لا ligature, the harakat (zwar, zer, pesh, jazm, shadd, tanween) with
  stacking, and Pashto punctuation: ، ؛ ؟ ۔ « » ‹ › ‘ ’ “ ” … – — and more
- Pashto ۰–۹ and Arabic ٠–٩ digits (tabular)
- Pashto, Persian (Dari) and Arabic language tags, all with full shaping
- the Arabic presentation-form characters of these letters, so text stored
  in them (common in older documents) shows the right shapes
- weights from Light to Bold (Rana: nine weights, Thin to Black), one
  variable font, and WOFF2 web fonts
  (Muska Inline merges the strokes of each letter into one shape, so its five
  weights are built as separate static fonts, with no variable font)

## Files

```
fonts/<Family>/ttf/        install these on Windows, macOS or Linux
fonts/<Family>/variable/   one file with every weight
fonts/<Family>/webfonts/   WOFF2 for websites
index.html                 showcase: every family, every weight, a type tester
experimental/square/       the first six square prototypes (kept for reference;
                           installed names end in "Prototype")
```

## Build and test

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python build.py            # every family
.venv/Scripts/python build.py MuskaKufi  # one family (name without spaces)
.venv/Scripts/python -m pytest -q        # the whole test suite
```

The tests check:

- no outline folds over itself
- all masters are compatible (for the variable fonts)
- dots and marks keep clear of their letter
- every letter pair (in all four joining positions) keeps clear of its
  neighbours
- joining strokes meet the edges
- every letter shapes into its right form with HarfBuzz
- real Pashto sentences render with no missing glyphs
- nothing is clipped on Windows
- every font file passes the OpenType Sanitizer (OTS), the check browsers run
  on every font on Windows, macOS, Linux and Android

## Code

```
muska/curves.py      the stroke engine (centre-line paths -> outlines)
muska/pen.py         the contrast pen of Rana (width follows direction)
muska/pashto.py      the shared Pashto letter table (forms, dots, marks)
muska/glyphset.py    builds every glyph of a family at one weight
muska/features.py    OpenType joining, ligature and mark rules
muska/checks.py      outline geometry checks used by the tests
muska/outline.py     merging outlines (union, outline band), for Muska Inline
muska/kerning.py     spacing measured from the outlines
muska/families/      one module per family: its letter shapes
tools/               review sheets for the visual check
```
