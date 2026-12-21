# Baseline audit and plan

Audit date: 2026-12-21, at commit `f04ef19`. Every number below was measured
from the files (`tools/inventory.py` writes [inventory.md](inventory.md)) or
by running the build and the tests. Nothing is assumed.

## 1. What exists

### Families

| Family | State | Weights | Variable font | Glyphs | Characters |
|---|---|---|---|---|---|
| Muska | finished | Light–Bold (5) | wght 300–700 | 238 | 110 |
| Muska Kufi | finished | Light–Bold (5) | wght 300–700 | 238 | 110 |
| Muska Inline | finished | Light–Bold (5) | none: static only (its strokes are merged per weight) | 238 | 110 |
| Rana | finished | Thin–Black (9) | wght 100–900 | 238 | 110 |
| Muska, Spogmai, Almas, Rana, Ghar, Storay Prototype | prototypes in `experimental/square/` | Light–Bold (5) | wght 300–700 | 308 | 180 |

The six prototypes share one square skeleton and differ only in corners,
dots and contrast. Their fonts are named "<Name> Prototype", so they never
clash with the finished families.

### Coverage (finished families)

- All 46 letters of the Pashto alphabet, plus أ إ ؤ ة ك گ ى, in every
  joining form; لا ligatures; ء.
- Pashto ۰–۹ and Arabic ٠–٩ digits; ، ؛ ؟ ٪ ٫ ٬ and 11 ASCII punctuation
  marks; « »; tatweel; ZWNJ, ZWJ, LRM, RLM.
- Harakat: fatha, kasra, damma, the three tanween, shadda, sukun, superscript
  alef, hamza above and below, madda.
- No Latin letters or digits at all (the prototypes have A–Z, a–z, 0–9).
- None of the General Punctuation block (– — ‘ ’ “ ” … ‹ ›).
- None of the Arabic Presentation Forms (FE70–FEFF): old text stored in
  those characters shows empty boxes.

### OpenType

- GSUB: `init medi fina rlig`. GPOS: `kern mark mkmk` (the prototypes have
  no `kern`).
- Language systems: only `DFLT` and `arab` default. No Pashto (`PAS`),
  Persian (`FAR`) or Arabic (`ARA`) system, and no `latn`.
- Kerning: only after ر ز ژ ږ ړ و, measured from the outlines.
- Not present: `ccmp`, `calt`, `liga`, `curs`, kashida alternates.

### Metadata

- Version 1.000 (prototypes 0.200); copyright "The Muska Project Authors"
  (placeholder, the owner has not chosen a holder name yet).
- No license or license URL in the fonts; no license file in the
  repository; vendor ID `NONE`; no designer or manufacturer names.
- Naming tests pass: Regular/Bold style linking, typographic family names,
  STAT table.

### Rendering

- No hinting (TrueType instructions) in any font.
- Every font file passes the OpenType Sanitizer (the check browsers run).
- Nothing is clipped by the Windows ascent and descent (tested).
- Not yet tested in Word, LibreOffice, Firefox or on macOS.

### Build and tests

- `build.py` builds every finished family; `experimental/square/build.py`
  builds the prototypes.
- Main tests: 127 pass, 1 skipped on purpose (Muska Inline has no variable
  font to check). They cover: folded outlines, master compatibility, dot and
  mark clearance, joining edges, every joining form with HarfBuzz, لا, letter
  pairs and real sentences keeping clear, mark positioning, missing glyphs,
  file names and naming, clipping, OTS.
- Prototype tests: 408 pass.

### Specimens

- `index.html`: every finished family with a type tester (size and weight
  sliders), the weights, every letter in every form, words, digits and
  harakat, and download links.
- `tools/review_sheets.py`: review sheets for the visual check.
- `experimental/square/specimen/`: the prototypes' pages.

## 2. Weak points found

| Area | Finding |
|---|---|
| Design | Muska, Rana and the prototypes share Naskh-based or square skeletons; FONT_FAMILY.md asks for genuinely different constructions for every family |
| Pashto | The ring of ټ ډ ړ ڼ ګ in Muska, Kufi and Inline is a small free circle that looks like a dot at text sizes; their ۍ tail hangs downwards instead of rising outwards. Rana already has the corrected forms |
| Latin | None in the finished families: English falls back to another font |
| Shaping | No PAS/FAR/ARA language systems; no presentation-form mapping; no General Punctuation |
| Code | `muska/families/rana.py` started as a copy of `muska.py`, so the two skeleton sets repeat each other |
| Metadata | No license; placeholder copyright; no vendor ID |
| Rendering | No hinting; small-size rendering not yet reviewed in all target apps |
| Docs | No installation guide, OpenType or coverage documentation, license or contribution guide |

## 3. Plan

The work goes family by family and step by step. Every step ends with the
full test suite, a visual review in every master weight, a review log, the
CHANGELOG, and a commit with the owner as the only author.

1. **Shaping and coverage, for all finished families:** Pashto, Persian and
   Arabic language systems; presentation forms mapped to the existing glyphs;
   dashes, quotes and ellipsis; tests for each.
2. **Muska Naz:** a new Nastaliq-inspired family with its own skeleton
   (flowing baseline, slanted joins, sweeping tails), designed and reviewed
   letter by letter, with its Pashto letters right from the start.
3. **Latin for every family:** each family gets its own Latin (A–Z, a–z,
   0–9, punctuation, then Latin-1 and Latin Extended-A), drawn with that
   family's own pen and proportions.
4. **Spogmai, Almas, Ghar and Storay:** each rebuilt from its prototype into a
   finished family with its own skeleton, following FONT_FAMILY.md (soft
   rounded, faceted, stencil, pixel). The prototypes stay as they are.
5. **Pashto letters in Muska, Kufi and Inline:** the hanging ring and the
   raised ۍ flag, as in Rana, in each family's own style.
6. **Specimen website:** family comparison page (same text in every family),
   alphabet, numeral and punctuation sheets, colour and line-height controls,
   glyph detail view.
7. **Rendering:** hinting, and checks at 12–48 px in the target applications.
8. **Release:** license (the owner chooses), installation, build, OpenType
   and coverage documentation, contribution guide, technical report.
