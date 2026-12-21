# Muska: review log

How Muska was checked, what was found and what was changed. The checks
come in two kinds:

- **Automated** (`pytest`). These run on every build: outline folds, master
  compatibility, dot and mark clearance, every letter pair in all four
  joining positions, real sentences, shaping with HarfBuzz, names, clipping.
- **Visual**. Every letter group was drawn large (`tools/review_sheets.py`) in
  Light, Regular and Bold, next to a system font for structure, and then
  checked again inside words and at reading size.

## Findings and fixes

| Where | Found | Fix |
|---|---|---|
| ن ڼ | The dot sat deep inside the bowl, so the letter read like an eye or like ں | The dot now sits between the horns, at the height of the left horn |
| ط ظ | A stray stub at the bottom left of the isolated form | Removed |
| ط ظ | The stem went down into the loop's counter | The stem now stands on the loop |
| ط ظ | In Bold the counter closed up to a slit | The loop is taller in heavier weights |
| ط ظ ص ض | A small gap where the joining stroke met the loop's curved end | Joins now start under the loop's flat bottom |
| ـعـ ـع | Medial and final ع was an oval, almost the same as ـمـ | ع is now a flat-topped funnel: a different shape from the round ـمـ |
| all | The side bearings were wide (155 units between letters after ر د و, against 420 for a word space) | Side bearings are tighter |
| ر ز ژ ږ ړ و ؤ | The next letter started far from the visible top of the letter, so words looked broken in two | Kerning measured from the outlines (`muska/kerning.py`): the next letter moves over the tail until its ink comes 1.3 side bearings away. A letter whose dots or bowl sit low on its right (ب ن ی) barely moves. |
| kerning | The first version moved the wrong letter: in right-to-left text, shortening the first glyph pulls in the letter before it. The sentence test caught this (ـمو overlapped). | The value is now on the second glyph's advance |
| ګ | The ring under the initial form ran into a ر tail before it | The ring moved under the middle of the base stroke |
| ګ | The owner found the ring under the letter wrong: Pashto puts it above | The ring sits above the sloping top stroke, the usual gap clear of it |
| ک ګ گ | An upright with a short flag on top read like ل; ګ's ring floated above the flag | A hat and a leaning body meet in a "<"; the body turns into the baseline through a true circular arc; ګ's ring sits inside the "<", under the hat |
| ټ ډ ړ ڼ ګ | In Bold the ring's open centre was 26 units: it read as a dot | Lighter ring stroke round an 85-unit open centre in every weight |
| ه (final) | A plain round o on the joining stroke | A teardrop, drawn as one pen stroke from the join round a circular head and back into the join |
| joins | A faint light seam between joined letters at large sizes | Joining strokes run 20 units past the edge, under the neighbour's |
| م (medial) | The loop sat on top of the joining stroke | It hangs under the baseline, the join running along its top |
| و | The loop floated above the baseline | It rests on the baseline; the join runs into its foot |
| « » | In Bold the two chevrons came 7 units apart (found by the punctuation gap test) | They keep about 60 units apart in every weight |

## Checked and kept

- The joining forms of ب پ ت ټ ث ن ی ې ۍ ئ, ج ح خ چ ځ څ, د ډ ذ, ر ز ژ ږ ړ, و ؤ,
  س ش ښ ص ض, ف ق, ک ګ گ, ل, م, ه ة, لا, ء, آ أ إ.
- ۍ differs from ی by its tail stroke, in both the isolated and the final form.
- Pashto digits ۴ ۵ ۶ are the Persian forms, apart from the Arabic ٤ ٥ ٦.
- ، ؛ ؟ are the mirrored Arabic forms; « » ( ) mirror in right-to-left text.

## Known limits

- The descender is deep (680), because of the two stacked dots of ې.
- There is no hinting. The outlines are clean TrueType, and modern renderers
  do well without hinting.
- Latin letters are not part of Muska. Latin text falls back to the system
  font.
