# Rana: review log

Rana (رڼا) means light. A high-contrast family from Thin to Black. It grows
out of the square Rana prototype (thick horizontals, thin verticals, lozenge
dots, kept in `experimental/square/`), now drawn on curved Naskh skeletons. The
letters keep the Naskh structure of Muska, so they read as ordinary text, but
they are drawn with a contrast pen (`muska/pen.py`):

- the width of a stroke follows its direction: horizontal strokes (the
  baseline, bowls, tails) are full, vertical strokes (alef, teeth, the sides
  of loops) are fine, and every curve swells and thins as it turns
- free stroke ends narrow to a pointed tip; a vertical end narrows only a
  little, so alef and the teeth never become needles
- an end on a joining edge stays full width, so letters join with no step
- dots are diamonds

Nine weights: Thin, ExtraLight, Light, Regular, Medium, SemiBold, Bold,
ExtraBold, Black, all in one variable font. The masters are Thin, Regular and
Black.

## The Pashto letters

| Letters | Design |
|---|---|
| ټ ډ ړ ڼ | The ring hangs from the underside of the letter's stroke, as Pashto is written: its top stroke sits on the stroke's lower edge, so ring and letter are one shape. It is drawn with the same pen, larger than a dot, and its counter is 100–115 units in every weight, so it never fills in to a dot. Where the stroke underneath is short (initial ټ ڼ), the ring moves to where the whole ring fits under the stroke. ړ's ring hangs from the bend of its tail |
| ک ګ گ | Drawn as printed Pashto writes them: a straight slanted hat and a body stroke meet in a sharp "<" at the upper left; the body leans down to the right and turns into the baseline through a true circular arc. ګ's ring sits inside the "<", tucked under the hat (compared at large size with Tahoma, IBM Plex Sans Arabic and Noto Naskh, which all build ک and ګ this way) |
| ۍ | ی whose left upturn rises higher and ends in a short flag pointing up and outwards, as in printed Pashto. The flag stands well above the baseline, so it is never read as a join |
| ښ ږ ې ي ئ ځ څ | Checked one by one in all three masters and in real words (ښځې, ږیره, څښتن, ځوان, ډوډۍ, سړی, ګڼه, منګی, ټولګی) |

## Review findings and fixes

| Found | Fix |
|---|---|
| With a plain contrast pen, alef and the teeth turned into hairlines and their pointed tops into needles | Vertical strokes are 0.38 of the full width plus 12 units, and a vertical end keeps 80 % of its width at the tip |
| Black: the loops of ف ق و م ه ص and medial ع filled in | Loops are drawn with 80 % of the full width, ف ق و loops are taller, ص is taller, and medial ع is a larger funnel. Apart from the rings, the smallest letter counter in Black is now 112 units (medial ه) |
| ح ج چ خ: Muska's flat head became a heavy bar that read like a "Z" | A shallow arched head from a fine left end to a pointed beak |
| Medial ح: in Black the beak reached 69 units past the joining edge | A sharp turn ends in a shorter point, and the join starts further right |
| Thin: ص's tooth closed off a tiny hole against the loop's fine side | The tooth stands on its own left of the loop, as in Naskh |
| Thin: the dots of پ ت ث came 18 units apart (limit 20) | Wider gap between dots |
| ۍ: the tail hung down from the bowl and in Black read like ـیه | Redrawn as the raised flag described above |
| Straight strokes with a free end: the taper could not ease out along a line (sampled only at its two ends), so the hyphen was 20 % wide all along and alef 80 %. Found when the new dashes came out hairline thin | The pen adds six points over each straight end, in every weight, so the width eases from the tip to full width. The points are added whether or not that end tapers: an earlier version added them only at tapering ends, so ف ص ض and the final لا forms had different points in different weights, and the font library silently kept their Regular outline in every weight (ف heavy in Thin, light in Black). Caught by comparing the built font with the previous one; the build now stops on mismatched masters, and a test checks that each point stays the same place of the letter in every weight |
| Black: the dot of ! and ؟ came 4 units from the stem | The stem stops 75 units above the dot in every weight |
| Black: the chevrons of « » came 16 units apart | About 60 units apart in every weight |
| Black: ۴'s notch reached the stem and split its counter | The notch stops 50 units short of the stem, allowing for the pen's sharp-turn point |
| Regular ۶, Black ۴: the stored outline folded at a sharp inner corner (a curve point within a unit of the straight edge crossed it once rounded to font units) | After its final rounding every glyph is checked, and such a tiny loop collapses onto its crossing point (only these two contours changed) |


Second review (the owner's report, then every letter at large sizes):

| Found | Fix |
|---|---|
| ګ: the ring hung under the base; Pashto puts it above the top stroke | Moved above the top stroke (all families) |
| و: the loop floated above the baseline and the join ran up its side | The loop rests on the baseline, the join runs into its foot, the tail leaves its right side |
| م: in the middle of a word the loop sat on the join | Medial م hangs under the baseline; initial م stays on it, as in every reference font; the final tail curves down |
| ه: squarish loops, a tick inside the isolated form, a boxy medial form, and an initial form that read like Ø | Round loops in all forms: an o; a wide dome split by a curved stroke; an arch over the join and a bowl under it |
| Every loop: four small points (top, bottom, sides) at large sizes | The joint between two quarter curves is stored off-curve, so the spline is smooth; the pen's width changes smoothly through the vertical |
| ف ق ص ط: a step at the loop's foot, where it meets the heavier joining stroke | Loops on the baseline are as heavy as the join there and meet it flush |
| ف: a pointed spur under the loop | The base starts inside the loop |
| ط: the stem ran 10 units into the counter | Stroke ends meeting a loop are measured with its drawn width |

Third review (the owner's report: ګ, final ه, and the joins between letters):

| Found | Fix |
|---|---|
| ک ګ گ: an upright with a short flag on top read like ل, and ګ's ring floated above the flag | Redrawn as a hat and a leaning body meeting in a "<"; the ring sits inside it, under the hat, 42 to 53 units from all the ink (placed by measuring the clearance, nearest to its nominal place) |
| The first redraw: a tight cubic turn left a small hook on the inside where the body meets the baseline | A straight lean, then a true circular arc of radius 0.6 S + 70, wider than half the stroke, so the inside never folds |
| Final ه: a plain round o on the joining stroke; the owner found its ending wrong | A teardrop: a straight side climbs from the join to a round head made of true circular arcs. The first version, closed as a loop with a sharp point, had a baseline 3 units thinner than the join under the head (measured); it is now one open pen stroke whose two ends land in the joining stroke, and the baseline measures exactly 0 to S all along in every weight |
| A faint light seam where two joined letters meet (the owner: "not touched like real") | Joining strokes run 20 units past the edge, under the neighbour's joining stroke; join ends are still recognised as joins, so they stay square (the first try tapered them and pinched the join) |

All Rana tests pass, in Thin, Regular and Black.
