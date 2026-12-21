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
- Rana's Pashto letters are designed for Pashto: the ring of ټ ډ ړ ڼ hangs
  from the letter's stroke, with an open counter in every weight (ګ's ring
  sits above, see Fixed); ۍ ends in a raised flag pointing outwards.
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
- Showcase: four sentences that together use every letter of the Pashto
  alphabet (and آ), shown in every family.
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
- All families: the ring of ګ hung under the letter. Muska Kufi and Muska
  Inline now set it above their kaf's sloping top stroke. Muska and Rana go
  further, see the next entry.
- Muska and Rana: ک ګ گ were a straight upright with a short flag on top,
  which read like ل, and ګ's ring floated above the flag. They are redrawn
  as printed Pashto writes them: a straight slanted top stroke (the hat) and
  a body stroke meet in a sharp corner at the upper left, a "<" open to the
  right; the body leans down to the right and turns into the baseline
  through a true circular arc. ګ's ring sits inside the "<", tucked under
  the hat: of the places near its nominal one, the nearest that keeps 42 to
  53 units from all the ink. گ has a second hat, parallel to the first.
- Muska: the Pashto ring (ټ ډ ړ ڼ ګ) closed up in Bold: its open centre was
  26 units wide, so it read as a dot. The ring is now drawn a little lighter,
  round an open centre of 85 units in every weight.
- Muska and Rana: final ه was a plain round o sitting on the joining stroke.
  It is now a teardrop, drawn as one pen stroke: from the joining stroke a
  straight side climbs up to the left and meets a round head as its tangent;
  the head turns over its top and down its left side, and the stroke runs
  back along the baseline into the join. The head is made of true circular
  arcs, so it has no flat sides at large sizes.
- All families: where two joined letters met, a faint light seam showed at
  large sizes: each letter's joining stroke stopped exactly at its edge, and
  the screen smooths each letter on its own, so the two half-covered pixel
  columns at the edge stayed pale. Joining strokes now run 20 units past the
  edge, under the neighbour's joining stroke (the usual remedy in Arabic-script
  fonts); the join test now checks that overlap exactly.
- All families: round shapes had four small points (top, bottom and both
  sides of every loop). Each curve is drawn in quarters, and the point where
  two quarters meet was stored on-curve, so the TrueType spline kinked there.
  Such a joint is now stored off-curve and the spline runs smoothly through
  it. (A joint between a straight line and a curve keeps its on-curve point,
  so straight lines stay exactly straight.)
- Muska and Rana: in the middle of a word, the loop of م sat on top of the
  joining stroke. It now hangs under the baseline, the join running along
  its top, as in Naskh.
- Muska and Rana: the loop of و floated above the baseline. It now rests on
  the baseline, the join runs into its foot and the tail leaves its right side.
- Rana: ه had squarish loops and an extra tick inside the isolated form. All
  four forms are redrawn with round loops: isolated a round o; final a
  teardrop (see above); initial a wide dome split by a curved stroke; medial an arch over the
  joining stroke and a smaller bowl under it. The final م's tail curves
  down instead of falling straight.
- Rana: the pen's width turned sharply where a curve ran exactly vertical,
  so round counters got a small point at each side. The width now changes
  smoothly through the vertical.
- Rana: a loop standing on the baseline (ف ق ص ط و م ه) was 20 % lighter
  than the joining stroke it meets, leaving a step at its foot. These loops
  are now as heavy as the joining stroke there and meet it flush.
- Rana: the base of isolated ف started at the corner of its loop's box,
  outside the loop, and ended in a small pointed spur under the loop. It now
  starts inside the loop.
- Rana: a stroke ending in a loop (the stem of ط) ran a few units into the
  counter: the reach was measured with the loop's nominal width instead of
  its drawn width.

### Changed
- The six prototypes in `experimental/square/` (Muska, Spogmai, Almas, Rana,
  Ghar, Storay) are now installed as "Muska Prototype", "Spogmai Prototype"
  and so on (PostScript names "MuskaPrototype-Regular" and so on), so they
  never clash with the finished families of the same name. Their folders,
  file names and outlines are unchanged.

## 2026-12-21

- Muska, Muska Kufi and Muska Inline: first published versions, with tests,
  review logs and the showcase page (`index.html`).
