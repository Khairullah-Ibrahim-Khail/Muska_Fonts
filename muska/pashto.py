"""The Pashto alphabet: which skeleton ("rasm") and which dots, rings and
hamzas make each letter, in each joining form. Shared by every family.

Decorations are (kind, where):
  kind  1, 2, 3   dots ("2v": two dots one above the other)
        "ring"    the Pashto ring of ټ ډ ړ ګ ڼ
        "hamza", "madda"
  where "above", "below", "inner" (inside the bowl of ج چ) or "kaf" (the
        ring of ګ: above the kaf's sloping top stroke, near its upper end)
"""

FORMS = {"D": ("isol", "init", "medi", "fina"), "R": ("isol", "fina"), "U": ("isol",)}


class Letter:
    """One Unicode letter: its skeleton per form and its decorations.

    rasm: skeleton name, or {form: name}
    deco: list of (kind, where), or {form: list}
    """

    def __init__(self, cp, joining, rasm, deco=(), extra_cps=()):
        self.cp = cp
        self.joining = joining
        self.rasm = rasm
        self.deco = deco
        self.extra_cps = tuple(extra_cps)

    def forms(self):
        return FORMS[self.joining]

    def rasm_for(self, f):
        return self.rasm[f] if isinstance(self.rasm, dict) else self.rasm

    def deco_for(self, f):
        d = self.deco.get(f, ()) if isinstance(self.deco, dict) else self.deco
        return list(d)


BEH_YEH = {"isol": "yeh", "fina": "yeh", "init": "beh", "medi": "beh"}
BEH_NOON = {"isol": "noon", "fina": "noon", "init": "beh", "medi": "beh"}
FEH_QAF = {"isol": "qaf", "fina": "qaf", "init": "feh", "medi": "feh"}
JEEM_DOTS = lambda n: {"init": [(n, "below")], "medi": [(n, "below")],
                       "isol": [(n, "inner")], "fina": [(n, "inner")]}

# The Pashto alphabet, plus the Arabic letters Pashto text also uses.
LETTERS = [
    Letter(0x0627, "R", "alef"),                                # ا
    Letter(0x0622, "R", "alef", [("madda", "above")]),          # آ
    Letter(0x0623, "R", "alef", [("hamza", "above")]),          # أ
    Letter(0x0625, "R", "alef", [("hamza", "below")]),          # إ
    Letter(0x0628, "D", "beh", [(1, "below")]),                 # ب
    Letter(0x067E, "D", "beh", [(3, "below")]),                 # پ
    Letter(0x062A, "D", "beh", [(2, "above")]),                 # ت
    Letter(0x067C, "D", "beh", [(2, "above"), ("ring", "below")]),  # ټ
    Letter(0x062B, "D", "beh", [(3, "above")]),                 # ث
    Letter(0x062C, "D", "jeem", JEEM_DOTS(1)),                  # ج
    Letter(0x0681, "D", "jeem", [("hamza", "above")]),          # ځ
    Letter(0x0686, "D", "jeem", JEEM_DOTS(3)),                  # چ
    Letter(0x0685, "D", "jeem", [(3, "above")]),                # څ
    Letter(0x062D, "D", "jeem"),                                # ح
    Letter(0x062E, "D", "jeem", [(1, "above")]),                # خ
    Letter(0x062F, "R", "dal"),                                 # د
    Letter(0x0689, "R", "dal", [("ring", "below")]),            # ډ
    Letter(0x0630, "R", "dal", [(1, "above")]),                 # ذ
    Letter(0x0631, "R", "reh"),                                 # ر
    Letter(0x0693, "R", "reh", [("ring", "below")]),            # ړ
    Letter(0x0632, "R", "reh", [(1, "above")]),                 # ز
    Letter(0x0696, "R", "reh", [(1, "above"), (1, "below")]),   # ږ
    Letter(0x0698, "R", "reh", [(3, "above")]),                 # ژ
    Letter(0x0633, "D", "seen"),                                # س
    Letter(0x0634, "D", "seen", [(3, "above")]),                # ش
    Letter(0x069A, "D", "seen", [(1, "above"), (1, "below")]),  # ښ
    Letter(0x0635, "D", "sad"),                                 # ص
    Letter(0x0636, "D", "sad", [(1, "above")]),                 # ض
    Letter(0x0637, "D", "tah"),                                 # ط
    Letter(0x0638, "D", "tah", [(1, "above")]),                 # ظ
    Letter(0x0639, "D", "ain"),                                 # ع
    Letter(0x063A, "D", "ain", [(1, "above")]),                 # غ
    Letter(0x0641, "D", "feh", [(1, "above")]),                 # ف
    Letter(0x0642, "D", FEH_QAF, [(2, "above")]),               # ق
    Letter(0x06A9, "D", "kaf", extra_cps=[0x0643]),             # ک (and ك)
    Letter(0x06AB, "D", "kaf", [("ring", "kaf")]),              # ګ
    Letter(0x06AF, "D", "gaf"),                                 # گ
    Letter(0x0644, "D", "lam"),                                 # ل
    Letter(0x0645, "D", "meem"),                                # م
    Letter(0x0646, "D", BEH_NOON, [(1, "above")]),              # ن
    Letter(0x06BC, "D", BEH_NOON, [(1, "above"), ("ring", "below")]),  # ڼ
    Letter(0x0648, "R", "waw"),                                 # و
    Letter(0x0624, "R", "waw", [("hamza", "above")]),           # ؤ
    Letter(0x0647, "D", "heh"),                                 # ه
    Letter(0x0629, "R", "heh", [(2, "above")]),                 # ة
    Letter(0x064A, "D", BEH_YEH, [(2, "below")]),               # ي
    Letter(0x06CC, "D", BEH_YEH, {"init": [(2, "below")], "medi": [(2, "below")]}),  # ی
    Letter(0x0649, "D", BEH_YEH),                               # ى
    Letter(0x06D0, "D", BEH_YEH, [("2v", "below")]),            # ې
    Letter(0x06CD, "R", "yehtail"),                             # ۍ
    Letter(0x0626, "D", BEH_YEH, [("hamza", "above")]),         # ئ
    Letter(0x0621, "U", "hamza"),                               # ء
]

# lam + alef ligatures: (alef code point, decoration on the alef)
LAM_ALEF = [
    (0x0627, []),
    (0x0622, [("madda", "above")]),
    (0x0623, [("hamza", "above")]),
    (0x0625, [("hamza", "below")]),
]


def glyph_name(cp, form="isol"):
    base = "uni%04X" % cp
    return base if form == "isol" else "%s.%s" % (base, form)


def lamalef_name(alef_cp, form):
    base = "uni0644%04X" % alef_cp
    return base if form == "isol" else base + ".fina"


# ---------------------------------------------------------------------------
# Presentation forms
#
# Old documents and some software store Arabic text as presentation-form
# characters (U+FB50-FDFF, U+FE70-FEFF): one code point per joining form.
# Each one whose letter and form this collection draws is mapped to that
# form's glyph, so such text shows the right shapes instead of empty boxes.

FORM_TAGS = {"<isolated>": "isol", "<initial>": "init", "<medial>": "medi", "<final>": "fina"}


def presentation_forms():
    """{glyph name: [presentation-form code points]} for the letters drawn here."""
    import unicodedata
    letter_of = {}
    for L in LETTERS:
        for cp in (L.cp,) + L.extra_cps:
            letter_of[cp] = L
    lamalef = {alef for alef, _ in LAM_ALEF}
    out = {}
    for cp in list(range(0xFB50, 0xFE00)) + list(range(0xFE70, 0xFF00)):
        parts = unicodedata.decomposition(chr(cp)).split()
        if len(parts) < 2 or parts[0] not in FORM_TAGS:
            continue
        form = FORM_TAGS[parts[0]]
        cps = [int(x, 16) for x in parts[1:]]
        name = None
        if len(cps) == 1 and cps[0] in letter_of and form in letter_of[cps[0]].forms():
            name = glyph_name(letter_of[cps[0]].cp, form)
        elif len(cps) == 2 and cps[0] == 0x0644 and cps[1] in lamalef and form in ("isol", "fina"):
            name = lamalef_name(cps[1], form)
        if name:
            out.setdefault(name, []).append(cp)
    return out
