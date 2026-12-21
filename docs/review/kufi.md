# Muska Kufi: review log

Square Kufi on a strict grid. Every stroke is horizontal or vertical, with
right-angle corners, rectangular counters and square dots. Only ح ج ع and ک
keep one 45° stroke, because without it they read as other letters.

## Design decisions for readability

| Letters | Decision |
|---|---|
| ـمـ ـفـ | In square Kufi both are boxes. The medial meem hangs **below** the baseline, and the feh box sits **on** it. |
| ـعـ | A flat-topped triangle on the baseline: a different shape from every box |
| ـهـ | Two boxes, one above and one below the baseline |
| هـ | A box divided in two, apart from the plain boxes of م ف |
| ن / ی (final) | ن is a narrow deep U with its dot between the arms. ی is a wide, shallow bowl. |
| ۍ | ی with a short flag at the end of its bowl |
| د / ر | د sits on the baseline under a top bar. ر drops below the baseline. |

## Test findings and fixes

| Found | Fix |
|---|---|
| Isolated ی head and Persian ۴: in Bold a step was shorter than the stroke, so the outline folded | The steps are now always one stroke plus a clear gap |
| ت ث ټ: in Bold a dot came 29 units from the tray's left horn (the limit is 30) | Wider tray |
| Final چ: in Bold the three dots did not fit the bowl | The final bowl goes deeper in heavier weights |
| Final ژ: its dots reached past the glyph edge into the letter before | The join widens with the size of the dots above |
| Final ع: its upturn sat under the join, where a ګ ring before it hangs | The upturn moved under the triangle |

| د ډ ذ, and isolated and initial س ش ښ: where one stroke ended at the corner of another, the flat ends left a small square notch in the outer corner. Found later, while reviewing Muska Inline | A stroke that meets another at a right angle runs on to that stroke's far edge, so the corner is filled. Slanted meetings (the hamza's tail) are left as drawn |
| ظ: in Bold its dot came 29 units from the stem | The dot keeps a full dot gap from the stem |
| ؟: in Bold its last stroke folded | Shorter last stroke |
| ګ: the square ring hung under the letter; Pashto puts it above | The ring sits above the sloping top stroke (Muska Inline too) |
| ُ ٌ: from Regular upwards the damma's loop filled in and its foot merged with it, so damma read as a solid block and dammatan as one blob. Found by the new test that every glyph keeps its counters in every weight | The loop's counter is 60 × 70 units in every weight, the foot keeps 40 units under the loop, and the two loops of ٌ keep 50 units apart |

All tests pass in Light, Regular and Bold.
