# Muska Inline: review log

A display family. Every stroke is three thin parallel lines, like a ribbon
or a neon tube, and every corner is rounded so the lines flow round it. The
letters stand on the skeletons of Muska Kufi: one grid, two very different
voices. Dots are small framed squares; hamza, ring, madda and harakat are
single lines.

## How a letter is drawn

The strokes of a letter are first merged into one solid shape. The ink is
then a line along that shape's outline plus a line down the middle of every
stroke. So where one stroke meets another (a tooth on the baseline, a stem
on a box) the outline flows round the junction and the middle lines meet in
a clean T or L. At a joining edge the outline stays open, so joined letters
run on into each other with no seam.

Because each weight is merged on its own, the weights cannot share points:
Inline is built as five static fonts (Light, Regular, Medium, SemiBold,
Bold) and has no variable font.

## Review findings and fixes

| Found | Fix |
|---|---|
| Drawing each stroke as its own three lines made a grid of crossing lines wherever two strokes met (every tooth, every box join) | Strokes are merged first, then drawn as outline + middle line (above) |
| A join starting at the rounded corner of a stroke (final ب horn, the ط and ص boxes) left a dent in the outline | Corners where another stroke joins stay sharp: they are T-junctions |
| ط: the stem landed on the box's round corner and made a small jog | The stem stands clear of the corner's curve |
| ۵: Kufi's tab through the top bar turned into a small cross in lines | Inline's ۵ is a rounded box with a dip in its top |
| Final چ in Bold: the dots in the bowl filled in to black squares with pinholes and came 25 units from the bowl (limit 30) | A dot's frame, gap and inner square keep their proportions at every size, and dots in a bowl may shrink a little further |

The same check found a real flaw in Muska Kufi: in د ډ ذ and in isolated
and initial س ش ښ, where one stroke ended at the corner of another, the flat
ends left a small square notch in the outer corner. Kufi now runs a stroke
that meets another at a right angle on to that stroke's far edge. See
[kufi.md](kufi.md).
