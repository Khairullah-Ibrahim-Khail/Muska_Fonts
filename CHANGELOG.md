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

### Changed
- The six prototypes in `experimental/square/` (Muska, Spogmai, Almas, Rana,
  Ghar, Storay) are now installed as "Muska Prototype", "Spogmai Prototype"
  and so on (PostScript names "MuskaPrototype-Regular" and so on), so they
  never clash with the finished families of the same name. Their folders,
  file names and outlines are unchanged.

## 2026-12-21

- Muska, Muska Kufi and Muska Inline: first published versions, with tests,
  review logs and the showcase page (`index.html`).
