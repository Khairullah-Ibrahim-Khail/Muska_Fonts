# Changelog

## Unreleased

### Added
- **Rana** (رڼا), the high-contrast family: heavy horizontals, fine
  verticals, curves that swell and thin as they turn, pointed free ends and
  diamond dots. Nine weights from Thin to Black in one variable font, plus
  static TTF and WOFF2. It grows out of the square Rana prototype and keeps
  its idea (thick horizontals, thin verticals, lozenge dots) on curved Naskh
  skeletons. Review log: `docs/review/rana.md`.
- `muska/pen.py`: the contrast pen. A stroke's width follows its direction,
  corners are joined where the two offset edges meet, and free ends taper.
- Rana's Pashto letters are designed for Pashto: the ring of ټ ډ ړ ڼ ګ hangs
  from the letter's stroke, with an open counter in every weight; ۍ ends in a
  raised flag pointing outwards.
- `CHANGELOG.md`.
- Muska, Muska Kufi, Muska Inline and Rana:
  - Pashto (PAS), Persian/Dari (FAR) and Arabic (ARA) language systems, each
    with every feature of the default, so text tagged with its language
    shapes exactly like untagged text.
  - Arabic presentation forms (U+FB50–FDFF, U+FE70–FEFF): the 153 code points
    whose letter and form these fonts draw now show that form, so old text
    stored in presentation forms no longer shows empty boxes. (Unicode has
    no presentation forms for ټ ځ څ ډ ړ ږ ښ ګ ڼ ۍ: those always come from
    normal shaping.)
  - General punctuation in each family's own pen: en dash, em dash, ‘ ’ “ ”
    (the Arabic comma shape, turned round for the closing quotes), …, ‹ ›,
    the Arabic full stop ۔, and hyphen U+2010 / non-breaking hyphen U+2011
    (drawn like the hyphen-minus).
- Tests: language systems; presentation forms; the new punctuation; the
  pieces of every punctuation mark keep 30 units apart; every glyph keeps the
  same number of open counters in every weight; every point of a variable
  family stays the same place of the letter from the lightest master to the
  heaviest.

### Fixed
- Rana: a straight stroke with a free end was sampled only at its two ends,
  so its taper could not ease out. A free horizontal (the hyphen) was drawn
  at 20 % width all along, and a free vertical (alef) at 80 %. The pen now
  adds six points over each straight end, in every weight, and the stroke
  narrows only near its tip.
- Rana Black: the dot of ! and ؟ came 4 units from the stem. The stem now
  stops 75 units above the dot in every weight.
- Rana Black and Muska Bold: the two chevrons of « » came 16 and 7 units
  apart. They now keep about 60 units apart in every weight.
- Rana Black: ۴'s notch reached the stem and split its counter in two. The
  notch now stops 50 units short of the stem in every weight.
- Rana Regular ۶ and Black ۴: at a sharp inner corner a curve point lay
  within a unit of the straight edge, and rounding to font units pushed it
  across: the stored outline folded. Every glyph now goes through a check
  after its final rounding, which collapses such a tiny loop onto its
  crossing point (it changed only these two contours).
- Muska Kufi: damma ُ and dammatan ٌ filled in from Regular upwards (the
  loop had a fixed size, and the foot sat at a fixed depth under it, so in
  heavy weights they merged into one block). The loop's counter is now 60 ×
  70 units in every weight, the foot keeps 40 units under it, and the two
  dammas of ٌ keep 50 units apart.
- Build: varLib only logs a glyph whose masters do not match and builds the
  font without that glyph's variation. The build now stops instead.

### Changed
- The six prototypes in `experimental/square/` (Muska, Spogmai, Almas, Rana,
  Ghar, Storay) are now installed as "Muska Prototype", "Spogmai Prototype"
  and so on (PostScript names "MuskaPrototype-Regular" and so on), so they
  never clash with the finished families of the same name. Their folders,
  file names and outlines are unchanged.

## 2026-12-21

- Muska, Muska Kufi and Muska Inline: first published versions, with tests,
  review logs and the showcase page (`index.html`).
