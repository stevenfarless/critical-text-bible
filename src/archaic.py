"""Build The Psalms in Thee and Thou text from the public-domain BSB Psalms.

The converter changes only approved second-person pronouns and their matching
verbs in body text.  USFM markers, footnotes, headings, superscriptions, and
all other words stay as they are.

Data files live in ``archaic/psalms``:

* ``decisions.tsv`` -- one row for every capitalised second-person pronoun in
  the Psalm body.  It records the addressee, grammatical role, and action.
* ``verb-edits.tsv`` -- reviewed extra verb edits (coordinated or relative
  verbs that the primary rule does not reach).
* ``conversion-log.tsv`` -- generated log of every conversion and REVIEW row.

Run ``python3 src/archaic.py scan`` to list candidates and write the default
decision table.  Run ``python3 src/archaic.py convert`` to write the converted
USFM and the log.
"""
from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_PSA = ROOT / "usfm" / "PSA.usfm"
ARCHAIC_DIR = ROOT / "archaic" / "psalms"
DECISIONS_PATH = ARCHAIC_DIR / "decisions.tsv"
VERB_EDITS_PATH = ARCHAIC_DIR / "verb-edits.tsv"
OUTPUT_PSA = ARCHAIC_DIR / "PSA-archaic.usfm"
LOG_PATH = ARCHAIC_DIR / "conversion-log.tsv"

BODY_MARKERS = {"q1", "q2", "q", "qr", "lf"}
PRONOUNS = {"You", "Your", "Yours", "Yourself"}
DECISION_COLUMNS = ["id", "ref", "token", "role", "addressee", "action", "reason"]
LOG_COLUMNS = ["id", "ref", "action", "kind", "from", "to", "rule"]
VERB_EDIT_COLUMNS = ["ref", "word_index", "from", "to", "reason"]

# Verses where a human (or human group) is addressed.  Capitalised pronouns in
# these verses keep the modern BSB forms.  Verses with mixed addresses are not
# listed; none of the capitalised pronouns in them are human.
HUMAN_VERSES = {
    (14, 6),     # You sinners
    (22, 23),    # You who fear the LORD
    (45, 2),     # the king
    (45, 5),     # the king
    (45, 16),    # the king
    (50, 19), (50, 20), (50, 21),  # God speaks to the wicked
    (52, 2), (52, 3), (52, 4),     # the mighty man
    (69, 32),    # You who seek God
    (81, 7),     # Israel
    (82, 6),     # human rulers
    (91, 5), (91, 8), (91, 13),    # the one who trusts God
    (115, 11),   # You who fear the LORD
    (128, 3),    # the husband
}

# Debated or uncertain addressee.  Keep modern and flag REVIEW.
REVIEW_VERSES = {
    (45, 6), (45, 7),  # royal addressee; divine or human identity uncertain
    (87, 7),           # personified Zion or God; addressee uncertain
}

REVIEW_REASONS = {
    (45, 6): "royal addressee; divine or human identity uncertain (REVIEW; kept modern)",
    (45, 7): "royal addressee; divine or human identity uncertain (REVIEW; kept modern)",
    (87, 7): "addressee uncertain (Zion or God); kept modern (REVIEW)",
}

# Checked primary-predicate overrides where the base tense is not past.
PREDICATE_OVERRIDES = {
    ("44:7", "put"): ("puttest", "present put (parallel with save)"),
}

# Direct address to the Lord's Anointed (Christ).
CHRIST_VERSES = {
    (2, 7), (2, 8), (2, 9),
    (110, 1), (110, 2), (110, 3), (110, 4), (110, 5),
}

# Checked role overrides for tokens the simple look-ahead rule cannot settle.
ROLE_OVERRIDES = {
    "PSA 51:4#2": "object",   # "Against You, You only, have I sinned"
    "PSA 25:3#1": "object",    # "none who wait for You will be put to shame"
    "PSA 83:18#1": "subject",  # "that You alone, / are the Most High" (cross-line)
    "PSA 90:11#3": "subject",  # "the fear You are due" (fear is a noun)
    "PSA 109:21#1": "subject", # "But You, O GOD, the Lord, deal kindly"
    "PSA 132:8#2": "subject",  # "You and the ark of Your strength"
}

# Subject "You" tokens whose predicate is an imperative or lies on the next
# line.  The pronoun converts, but no local predicate is touched here.
NO_LOCAL_VERB_IDS = {
    "PSA 22:19#1",  # "But You, O LORD, be not far off"
    "PSA 41:10#1",  # "But You, O LORD, be gracious to me"
    "PSA 83:18#1",  # predicate "are" is on the next line; see verb-edits.tsv
    "PSA 109:21#1", # "But You, O GOD, the Lord, deal kindly"
    "PSA 132:8#2",  # "Arise, O LORD ... You and the ark"
}

# Prepositions that always take an object.  "for" and "as" are excluded
# because they can introduce a clause with a subject ("For You are ...").
STRICT_PREPS = {
    "to", "in", "on", "upon", "before", "with", "from", "against", "of",
    "like", "after", "through", "around", "without", "within", "among",
    "under", "over", "beside", "by", "into", "unto", "behind", "beyond",
    "toward", "towards", "at", "besides",
}

# Lexical verbs that take "You" as their object when they come right before it.
OBJECT_VERBS = {
    "give", "offer", "bring", "fear", "seek", "intend", "praise", "exalt",
    "bless", "hate", "remember", "saw", "love", "asked", "know",
    "forgotten", "seen", "glorify", "awaits", "taunt", "mocked", "mocks",
    "remembered", "acknowledge", "reach", "thank", "praising", "surrounds",
    "sought", "serve", "worship", "obey", "follow", "choose", "reject",
    "insult", "insults", "beseech",
    "forsake", "trust", "need", "desire", "want", "call", "cry", "answer",
    "test", "try", "refine", "visit", "redeem", "atone", "teach", "tell",
    "declare", "proclaim", "speak", "say", "ask", "require", "provoke",
    "anger", "grieve", "offend", "repay", "reward", "judge", "condemn",
    "destroy", "crush", "break", "shatter", "strike", "kill", "consume",
    "devour", "scatter", "gather", "plant", "build", "establish", "ordain",
    "anoint", "crown", "clothe", "fill", "satisfy", "feed", "grant",
    "bestow", "set", "lay", "put", "appoint", "search", "examine",
    "understand", "discern", "perceive", "held", "hold", "uphold", "keep",
    "guard", "protect", "save", "help", "deliver", "rescue", "sent",
    "send", "gave", "give", "show", "showed", "lead", "led", "guide",
}

# Base or past verb forms that can follow a subject "You" (used only as a
# look-ahead signal when the preceding word does not settle the role).
KNOWN_PREDICATES = frozenset("""
are have has had do does did will shall can could would should may might must
ought be art shelter stand hide forget fill forsaken look gain sleeping march
withdraw broken draw revive work reject come comfort execute know see show
save tell make give take bring lead guide keep hold set place lay put answer
test try refine visit redeem atone teach declare proclaim speak say ask require
provoke anger grieve offend repay reward judge condemn destroy crush break
shatter strike kill consume devour scatter gather plant build establish ordain
anoint crown clothe satisfy feed grant bestow search examine understand discern
perceive guard protect help deliver rescue send give thank praise exalt bless
hate love fear seek remember forget glorify taunt mock acknowledge reach
surround serve worship obey follow choose resort trust need desire want call
cry lift raise exalt humble lower bring cast throw hurl dash tread trample walk
ride go come enter leave depart return guide direct instruct counsel warn
admonish rebuke correct discipline chasten purify cleanse wash wipe blot erase
remove receive accept welcome embrace grasp seize catch pluck pull carry bear
sustain uphold support strengthen confirm fulfill accomplish perform create
form fashion shape mold find found fix decree command order elect name
commission announce publish reveal prepare arrange reign rule judge defend
avenge pursue capture release free ransom heal restore renew revive refresh
strengthen encourage strengthen protect shield cover clothe wrap adorn equip
armed armedst gave give made make said lay laid paid pay came come went go saw
knew know grew grow drew draw flew fly blew blow threw throw took take shook
shake stood stand understood understand brought bring thought think bought buy
caught catch taught teach sought seek sent send spent spend lent lend bent bend
meant mean felt feel kept keep slept sleep wept weep swept sweep crept creep
left leave lost lose told tell sold sell held hold beheld behold withheld
withhold fed feed led lead broke break spoke speak woke wake stole steal chose
choose froze freeze rose rise arose arise rode ride wrote write fell fall ran
run sang sing sank sink drank drink began begin swam swim rang ring sprang
spring shrank shrink clung cling hung hang swung swing stung sting stuck stick
struck strike bore bear wore wear swore swear tore tear shone shine drove
drive strove strive wove weave hid hide bit bite ate eat fought fight fled
flee answered assigned atone attend awaken belong bestow bless broaden care
cause cheer cherish choose clear conceal cover create crown crush deliver
desire destroy discard discipline display divide dry dwell embolden enrich
establish exalt extend favor forgive form found free grant guide harm heal
hear hem hold humble judge keep knit laugh lay lead let light listen make march
open peel place prepare preserve promise pronounce protect provide pull purchase
put rebuke redeem refresh regard reject rejoice remain remember renew rescue
restore return rule say scatter scoff search see sell send shield show sit smash
soak soften spare speak still strike surround sweep swear take teach thank think
turn understand uphold uproot welcome go withstand work write lead know
""".split())

INVERT_AUX = {
    "do", "does", "did", "have", "has", "had", "will", "would", "can",
    "could", "may", "might", "shall", "should", "are", "is", "were", "am",
}

ADV_SKIP = {
    "alone", "indeed", "surely", "truly", "even", "also", "now",
    "forever", "once", "again", "therefore", "no", "longer", "only", "ever",
    "never", "always", "not", "faithfully", "so", "thus", "greatly", "richly",
    "graciously", "freely", "kindly", "willingly",
}

NONVERB_STARTERS = {
    "among", "in", "with", "for", "on", "upon", "against", "before", "after",
    "as", "like", "from", "to", "of", "by", "through", "into", "unto", "over",
    "under", "at", "without", "within", "beside", "because", "since", "when",
    "while", "if", "though", "until", "till", "and", "but", "or", "so", "then",
    "yet", "i", "we", "they", "he", "she", "it", "you", "those", "these", "this",
    "that", "who", "which", "what", "my", "our", "their", "his", "her", "its",
    "your", "a", "an", "the", "all", "both", "each", "every", "no", "none",
    "many", "much", "more", "most", "one",
}

AUX_MAP = {
    "are": "art", "is": "art", "am": "art", "were": "wast", "was": "wast",
    "have": "hast", "has": "hast", "had": "hadst", "do": "dost",
    "does": "dost", "did": "didst", "shall": "shalt", "can": "canst",
    "could": "couldst", "would": "wouldst", "should": "shouldst",
    "may": "mayest", "might": "mightest", "must": "must", "ought": "oughtest",
}
AUX_SET = set(AUX_MAP) | {"will", "be"}

# Base forms that end in -ed and must not be taken for past tense.
BASE_ED_EXCEPTIONS = {
    "feed", "need", "heed", "bleed", "proceed", "exceed", "succeed", "speed",
    "seed", "breed", "freed", "embed", "credit", "edit", "visit",
}

# Past forms that look the same as the base form.  Use "didst + base".
AMBIG_PAST = {
    "set", "put", "let", "cut", "shut", "hurt", "spread", "cost", "burst",
    "rid", "read", "hit", "split", "thrust", "shed", "cast", "knit", "bet",
    "quit", "slit", "upset", "sweat", "wed",
}

IRREG_PAST = {
    "was": "wast", "were": "wast", "had": "hadst", "did": "didst",
    "made": "madest", "said": "saidst", "laid": "laidst", "paid": "paidst",
    "gave": "gavest", "came": "camest", "went": "wentest", "saw": "sawest",
    "knew": "knewest", "grew": "grewest", "drew": "drewest",
    "flew": "flewest", "blew": "blewest", "threw": "threwest",
    "took": "tookest", "shook": "shookest", "forsook": "forsookest",
    "stood": "stoodest", "understood": "understoodest",
    "withstood": "withstoodest", "brought": "broughtest",
    "thought": "thoughtest", "bought": "boughtest", "caught": "caughtest",
    "taught": "taughtest", "sought": "soughtest", "wrought": "wroughtest",
    "sent": "sentest", "spent": "spentest", "lent": "lentest",
    "bent": "bentest", "meant": "meantest", "felt": "feltest",
    "kept": "keptest", "slept": "sleptest", "wept": "weptest",
    "swept": "sweptest", "crept": "creptest", "left": "leftest",
    "lost": "lostest", "told": "toldest", "sold": "soldest",
    "held": "heldest", "beheld": "beheldest", "withheld": "withheldest",
    "fed": "feddest", "led": "leddest", "shed": "sheddest",
    "broke": "brokest", "spoke": "spokest", "woke": "wokest",
    "stole": "stolest", "chose": "chosest", "froze": "frozest",
    "rose": "rosest", "arose": "arosest", "rode": "rodest",
    "wrote": "wrotest", "fell": "fellest", "ran": "rannest",
    "sang": "sangest", "sank": "sankest", "drank": "drankest",
    "began": "begannest", "swam": "swammest", "rang": "rangest",
    "sprang": "sprangest", "shrank": "shrankest", "clung": "clungest",
    "hung": "hungest", "swung": "swungest", "stung": "stungest",
    "stuck": "stuckest", "struck": "struckest", "dug": "diggedst",
    "bore": "borest", "wore": "worest", "swore": "sworest",
    "tore": "torest", "shone": "shonest", "drove": "drovest",
    "strove": "strovest", "wove": "wovest", "hid": "hiddest",
    "bit": "bittest", "ate": "atest", "done": "didst",
    "fell": "fellest", "slew": "slewest", "fought": "foughtest",
    "fed": "feddest", "fled": "fleddest",
}

BASE_IRREG = {
    "be": "art", "have": "hast", "do": "dost", "go": "goest", "say": "sayest",
    "see": "seest", "flee": "fleest", "owe": "owest", "die": "diest",
    "lie": "liest", "tie": "tiest",
}

DOUBLE_EXCEPTIONS = {
    "begin", "forget", "commit", "permit", "prefer", "occur", "refer",
    "control", "compel", "excel", "expel", "propel", "rebel", "repel", "dispel",
    "instill", "fulfill", "appall", "install", "equip", "submit", "admit",
    "omit", "emit", "transmit", "rebut", "regret", "beget", "beset", "upset",
    "recur", "concur", "incur", "abhor", "acquit", "allot", "kidnap", "worship",
    "format", "combat", "input", "output", "benefit", "profit", "target",
}

FOOTNOTE = re.compile(r"\\f(?:\s|\+).*?\\f\*")
MARKER = re.compile(r"\\(?:v\s+\d+|[a-z0-9]+\*?)")
WORD = re.compile(r"[A-Za-z]+(?:[’'][A-Za-z]+)*")
PUNCT = set(".,;:!?“”‘’\"'()—–")
SENTENCE_END = set(".;:!?")


@dataclass
class Candidate:
    id: str
    chapter: int
    verse: int
    ordinal: int
    token: str
    line_index: int
    item_index: int
    role: str
    addressee: str = "God"
    action: str = "convert"
    reason: str = "address to God"

    @property
    def ref(self) -> str:
        return f"{self.chapter}:{self.verse}"


@dataclass
class Line:
    line_no: int
    raw: str
    marker: str
    chapter: int
    verse: int
    items: list


def mask_line(raw: str) -> str:
    """Blank footnote spans and USFM markers, keeping string positions."""
    chars = list(raw)
    for m in FOOTNOTE.finditer(raw):
        for k in range(m.start(), m.end()):
            chars[k] = " "
    masked = "".join(chars)
    chars = list(masked)
    for m in MARKER.finditer(masked):
        for k in range(m.start(), m.end()):
            chars[k] = " "
    return "".join(chars)


def items_for_line(raw: str) -> list:
    masked = mask_line(raw)
    items = []
    i = 0
    while i < len(masked):
        ch = masked[i]
        if ch.isalpha():
            m = WORD.match(masked, i)
            if m:
                items.append({
                    "kind": "word", "text": m.group(0),
                    "start": m.start(), "end": m.end(),
                })
                i = m.end()
                continue
        elif ch in PUNCT:
            items.append({"kind": "punct", "text": ch})
        i += 1
    return items


def _adjacent_prev_word(items: list, i: int) -> str | None:
    """Return the word directly before item i, with no punctuation between."""
    if i > 0 and items[i - 1]["kind"] == "word":
        return items[i - 1]["text"]
    return None


def classify_you(items: list, i: int) -> str:
    """Return ``subject`` or ``object`` for a capitalised ``You`` token."""
    p = _adjacent_prev_word(items, i)
    if p is not None:
        pl = p.lower()
        if pl in INVERT_AUX:
            return "subject"
        if pl in STRICT_PREPS or pl in OBJECT_VERBS:
            return "object"
    j = i + 1
    while j < len(items):
        it = items[j]
        if it["kind"] == "punct":
            if it["text"] in SENTENCE_END:
                return "object"
            j += 1
            continue
        w = it["text"]
        lw = w.lower()
        if w == "O":
            # Skip a vocative phrase such as "O LORD" or "O LORD God of Hosts".
            j += 1
            while j < len(items):
                if items[j]["kind"] == "word":
                    j += 1
                elif items[j]["text"] == ",":
                    j += 1
                    break
                elif items[j]["text"] in SENTENCE_END:
                    return "object"
                else:
                    break
            continue
        if lw == "who":
            return "subject"
        if lw == "only":
            nxt = j + 1
            if nxt < len(items) and items[nxt]["kind"] == "punct" and items[nxt]["text"] == ",":
                return "object"
            j += 1
            continue
        if lw in ADV_SKIP:
            j += 1
            continue
        if w == "Yourself":
            j += 1
            continue
        if lw in NONVERB_STARTERS:
            return "object"
        if lw in KNOWN_PREDICATES or lw in AUX_SET:
            return "subject"
        if lw in BASE_ED_EXCEPTIONS or lw in IRREG_PAST or lw in AMBIG_PAST:
            return "subject"
        if lw.endswith("ed") and len(lw) > 2:
            return "subject"
        # Unknown word after You: likely a noun or a third-person verb with
        # another subject (for example "for You resounds").
        return "object"
    return "object"


def scan_source(path: Path = SOURCE_PSA) -> tuple[list, list]:
    text = path.read_text(encoding="utf-8")
    lines: list[Line] = []
    candidates: list[Candidate] = []
    chapter = 0
    verse = 0
    per_verse = 0
    for line_no, raw in enumerate(text.splitlines(), start=1):
        chm = re.match(r"\\c\s+(\d+)\b", raw)
        if chm:
            chapter = int(chm.group(1))
            verse = 0
            per_verse = 0
        vm = re.search(r"\\v\s+(\d+)\b", raw)
        if vm:
            verse = int(vm.group(1))
            per_verse = 0
        mm = re.match(r"\\([a-z0-9]+)(?:\s(.*))?$", raw)
        if not mm:
            continue
        marker = mm.group(1)
        if marker not in BODY_MARKERS:
            continue
        if verse == 0:
            raise ValueError(f"{path.name}:{line_no}: body line before first verse")
        items = items_for_line(raw)
        line_index = len(lines)
        lines.append(Line(line_no, raw, marker, chapter, verse, items))
        for ii, it in enumerate(items):
            if it["kind"] != "word" or it["text"] not in PRONOUNS:
                continue
            per_verse += 1
            token = it["text"]
            if token == "You":
                role = classify_you(items, ii)
            elif token == "Your":
                role = "possessive"
            elif token == "Yours":
                role = "possessive"
            else:
                role = "reflexive"
            cid = f"PSA {chapter}:{verse}#{per_verse}"
            candidates.append(
                Candidate(cid, chapter, verse, per_verse, token,
                          line_index, ii, role)
            )
    for c in candidates:
        key = (c.chapter, c.verse)
        if c.id in ROLE_OVERRIDES:
            c.role = ROLE_OVERRIDES[c.id]
        if key in HUMAN_VERSES:
            c.addressee, c.action, c.reason = "human", "keep", "human addressee"
        elif key in REVIEW_VERSES:
            c.addressee, c.action = "uncertain", "review"
            c.reason = REVIEW_REASONS.get(key, "addressee uncertain (REVIEW; kept modern)")
        elif key in CHRIST_VERSES:
            c.addressee, c.action, c.reason = "Christ", "convert", "address to Christ"
        else:
            c.addressee, c.action, c.reason = "God", "convert", "address to God"
    return lines, candidates


def write_decisions(path: Path = DECISIONS_PATH) -> list[Candidate]:
    _, candidates = scan_source()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
        writer.writerow(DECISION_COLUMNS)
        for c in candidates:
            writer.writerow([c.id, c.ref, c.token, c.role, c.addressee,
                             c.action, c.reason])
    return candidates


def load_decisions(path: Path = DECISIONS_PATH) -> dict[str, dict]:
    rows = {}
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            rows[row["id"]] = row
    return rows


def load_verb_edits(path: Path = VERB_EDITS_PATH) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            rows.append({
                "ref": row["ref"],
                "word_index": int(row["word_index"]),
                "from": row["from"],
                "to": row["to"],
                "reason": row.get("reason", ""),
            })
    return rows


def _match_case(source: str, replacement: str) -> str:
    if source[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _is_vowel(ch: str) -> bool:
    return ch.lower() in "aeiouy"


def present_2sg(word: str) -> str:
    low = word.lower()
    if low in BASE_IRREG:
        return _match_case(word, BASE_IRREG[low])
    if low.endswith("ee"):
        form = low + "st"
    elif low.endswith("e"):
        form = low[:-1] + "est"
    elif low.endswith("y") and len(low) > 1 and low[-2] not in "aeiou":
        form = low[:-1] + "iest"
    elif low.endswith(("s", "x", "z", "ch", "sh", "o")):
        form = low + "est"
    else:
        # Monosyllables ending in a single consonant after one vowel double
        # the final consonant (hem -> hemmest, set -> settest).
        vowels = sum(
            1 for idx, ch in enumerate(low)
            if ch in "aeiou" and (idx == 0 or low[idx - 1] not in "aeiou")
        )
        cvc = (
            vowels == 1 and len(low) >= 3
            and low[-1] not in "aeiouwxy"
            and low[-2] in "aeiou"
            and low[-3] not in "aeiou"
        )
        if cvc or low in DOUBLE_EXCEPTIONS:
            form = low + low[-1] + "est"
        else:
            form = low + "est"
    return _match_case(word, form)


def inflect_primary(word: str, *, inverted: bool = False) -> tuple[str, str]:
    """Return (replacement, rule name) for a predicate after Thou."""
    low = word.lower()
    if low == "be":
        return word, "be (petition/subjunctive) unchanged"
    if low in AUX_MAP or low == "will":
        if low == "will":
            form = "wilt"
            rule = "auxiliary will"
        else:
            form = AUX_MAP[low]
            rule = f"auxiliary {low}"
        return _match_case(word, form), rule
    if low in AMBIG_PAST:
        return _match_case(word, "didst " + low), f"past {low} (didst + base)"
    if low in IRREG_PAST:
        return _match_case(word, IRREG_PAST[low]), f"irregular past {low}"
    if low in BASE_ED_EXCEPTIONS:
        return present_2sg(word), f"present {low}"
    if low.endswith("ed") and len(low) > 2:
        return _match_case(word, low + "st"), f"regular past {low}"
    return present_2sg(word), f"present {low}"


def _find_predicate(items: list, i_you: int) -> int | None:
    j = i_you + 1
    while j < len(items):
        it = items[j]
        if it["kind"] == "punct":
            if it["text"] in SENTENCE_END:
                return None
            j += 1
            continue
        w = it["text"]
        lw = w.lower()
        if w == "O":
            j += 1
            while j < len(items) and items[j]["kind"] == "word":
                j += 1
            continue
        if lw in ADV_SKIP or lw == "who" or w == "Yourself":
            j += 1
            continue
        if lw in NONVERB_STARTERS:
            return None
        return j
    return None


def _next_noun(items: list, i: int) -> str:
    """Next word after a possessive pronoun (for thy/thine)."""
    j = i + 1
    while j < len(items):
        if items[j]["kind"] == "word":
            return items[j]["text"]
        if items[j]["kind"] == "punct" and items[j]["text"] in SENTENCE_END:
            return ""
        j += 1
    return ""


def _possessive_form(source: str, next_word: str) -> str:
    # "thine" before a vowel sound.  All h-words in the Psalms take "thy"
    # (hand, hands, hearts, holy, house, heritage), so only vowel letters
    # trigger "thine".
    if next_word[:1].lower() in "aeiou":
        form = "thine"
    else:
        form = "thy"
    return _match_case(source, form)


def _verse_words(lines: list[Line]) -> dict[str, list[tuple[int, int, dict]]]:
    """Map ref -> ordered (line_index, item_index, item) word records."""
    out: dict[str, list[tuple[int, int, dict]]] = {}
    for li, line in enumerate(lines):
        key = f"{line.chapter}:{line.verse}"
        bucket = out.setdefault(key, [])
        for ii, it in enumerate(line.items):
            if it["kind"] == "word":
                bucket.append((li, ii, it))
    return out


def convert(
    source_path: Path = SOURCE_PSA,
    decisions_path: Path = DECISIONS_PATH,
    verb_edits_path: Path = VERB_EDITS_PATH,
    output_path: Path = OUTPUT_PSA,
    log_path: Path = LOG_PATH,
) -> dict:
    lines, candidates = scan_source(source_path)
    decisions = load_decisions(decisions_path)
    cand_by_id = {c.id: c for c in candidates}
    missing = [c.id for c in candidates if c.id not in decisions]
    unknown = [cid for cid in decisions if cid not in cand_by_id]
    if missing:
        raise ValueError(f"decisions missing ids: {missing[:5]} ({len(missing)} total)")
    if unknown:
        raise ValueError(f"decisions have unknown ids: {unknown[:5]}")
    for c in candidates:
        row = decisions[c.id]
        if row["token"] != c.token:
            raise ValueError(f"{c.id}: decision token {row['token']!r} != {c.token!r}")
        c.role = row["role"]
        c.addressee = row["addressee"]
        c.action = row["action"]
        c.reason = row["reason"]

    verse_words = _verse_words(lines)
    extra = load_verb_edits(verb_edits_path)
    extra_by_key: dict[tuple[str, int], dict] = {}
    for row in extra:
        key = (row["ref"], row["word_index"])
        if key in extra_by_key:
            raise ValueError(f"duplicate verb edit {key}")
        extra_by_key[key] = row
    used_extra: set[tuple[str, int]] = set()

    edits: dict[int, dict[int, tuple[int, int, str, str, str]]] = {}
    log_rows: list[dict] = []

    def add_edit(li: int, item_index: int, start: int, end: int,
                 original: str, replacement: str, cid: str, ref: str,
                 kind: str, rule: str) -> None:
        if original == replacement:
            return
        bucket = edits.setdefault(li, {})
        if item_index in bucket:
            old = bucket[item_index]
            if old[4] != replacement:
                raise ValueError(
                    f"conflicting edits at {ref}: {old[4]!r} vs {replacement!r}"
                )
            return
        bucket[item_index] = (start, end, original, replacement, rule)
        log_rows.append({
            "id": cid, "ref": ref, "action": "convert", "kind": kind,
            "from": original, "to": replacement, "rule": rule,
        })

    for li, line in enumerate(lines):
        line_cands = [c for c in candidates if c.line_index == li]
        for c in line_cands:
            row = decisions[c.id]
            if row["action"] != "convert":
                continue
            it = line.items[c.item_index]
            tok = c.token
            if tok == "You":
                if c.role == "subject":
                    repl = "Thou"
                elif c.role == "object":
                    repl = "Thee"
                else:
                    raise ValueError(f"{c.id}: bad role {c.role!r} for You")
            elif tok == "Your":
                repl = _possessive_form(tok, _next_noun(line.items, c.item_index))
            elif tok == "Yours":
                repl = "Thine"
            elif tok == "Yourself":
                repl = "Thyself"
            else:
                raise ValueError(f"{c.id}: unknown token {tok!r}")
            add_edit(li, c.item_index, it["start"], it["end"], tok, repl,
                     c.id, c.ref, "pronoun", f"{c.role}; {c.reason}")

            if tok != "You" or c.role != "subject":
                continue
            if c.id in NO_LOCAL_VERB_IDS:
                continue
            # An inverted auxiliary belongs to this "You": "Will You ...?"
            k = c.item_index - 1
            if (k >= 0 and line.items[k]["kind"] == "word"
                    and line.items[k]["text"].lower() in INVERT_AUX):
                src = line.items[k]["text"]
                rep, rule = inflect_primary(src, inverted=True)
                add_edit(li, k, line.items[k]["start"], line.items[k]["end"],
                         src, rep, c.id, c.ref, "verb", rule + " (inverted)")
                continue
            j = _find_predicate(line.items, c.item_index)
            if j is None:
                raise ValueError(
                    f"{c.id}: subject You at {c.ref} has no predicate: "
                    f"{line.raw!r}"
                )
            src = line.items[j]["text"]
            override = PREDICATE_OVERRIDES.get((c.ref, src.lower()))
            if override:
                rep, rule = override
            else:
                rep, rule = inflect_primary(src)
            add_edit(li, j, line.items[j]["start"], line.items[j]["end"],
                     src, rep, c.id, c.ref, "verb", rule)

    # Apply reviewed extra verb edits (coordinated or relative verbs).
    for (ref, word_index), row in extra_by_key.items():
        bucket = verse_words.get(ref)
        if bucket is None or not (1 <= word_index <= len(bucket)):
            raise ValueError(f"verb edit {ref} word {word_index}: out of range")
        li, ii, it = bucket[word_index - 1]
        if it["text"] != row["from"]:
            raise ValueError(
                f"verb edit {ref} word {word_index}: expected {row['from']!r}, "
                f"found {it['text']!r}"
            )
        if ii in edits.get(li, {}):
            raise ValueError(f"verb edit {ref} word {word_index} collides with rule edit")
        add_edit(li, ii, it["start"], it["end"], row["from"], row["to"],
                 f"PSA {ref} verb#{word_index}", ref, "verb",
                 row["reason"] or "reviewed verb edit")
        used_extra.add((ref, word_index))
    unused = set(extra_by_key) - used_extra
    if unused:
        raise ValueError(f"unused verb edits: {sorted(unused)[:5]}")

    # REVIEW rows (kept modern) go in the log too.
    for c in candidates:
        if decisions[c.id]["action"] == "review":
            log_rows.append({
                "id": c.id, "ref": c.ref, "action": "review", "kind": "pronoun",
                "from": c.token, "to": c.token, "rule": c.reason,
            })

    # Apply all edits from right to left per line.
    raw_lines = source_path.read_text(encoding="utf-8").splitlines()
    out_lines = list(raw_lines)
    for li, bucket in edits.items():
        file_index = lines[li].line_no - 1
        raw = raw_lines[file_index]
        for ii in sorted(bucket, key=lambda x: bucket[x][0], reverse=True):
            start, end, original, replacement, rule = bucket[ii]
            if raw[start:end] != original:
                raise ValueError(
                    f"line {lines[li].line_no}: expected {original!r} at "
                    f"{start}:{end}, found {raw[start:end]!r}"
                )
            raw = raw[:start] + replacement + raw[end:]
        out_lines[file_index] = raw

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")

    # Log in a stable order: by ref then line order.
    def _log_key(row: dict):
        m = re.match(r"(\d+):(\d+)", row["ref"])
        return (int(m.group(1)), int(m.group(2))) if m else (0, 0)

    log_rows.sort(key=lambda r: (_log_key(r), r["action"] != "convert", r["kind"]))
    with log_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=LOG_COLUMNS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(log_rows)

    # Summary counts.
    converted_pronouns = sum(1 for r in log_rows if r["action"] == "convert" and r["kind"] == "pronoun")
    converted_verbs = sum(1 for r in log_rows if r["action"] == "convert" and r["kind"] == "verb")
    review_count = sum(1 for r in log_rows if r["action"] == "review")
    return {
        "candidates": len(candidates),
        "converted_pronouns": converted_pronouns,
        "converted_verbs": converted_verbs,
        "review": review_count,
        "lines": len(lines),
        "log": log_rows,
    }


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "scan":
        lines, candidates = scan_source()
        kept = [c for c in candidates if c.addressee in ("human", "personified", "self", "uncertain")]
        print(f"body lines: {len(lines)}")
        print(f"capitalised second-person candidates: {len(candidates)}")
        print(f"kept modern / REVIEW: {len(kept)}")
        for c in kept:
            print(f"  {c.id}\t{c.token}\t{c.role}\t{c.addressee}\t{c.action}\t{c.reason}")
        return 0
    if cmd == "write-decisions":
        candidates = write_decisions()
        print(f"wrote {DECISIONS_PATH.relative_to(ROOT)} ({len(candidates)} rows)")
        return 0
    if cmd == "convert":
        stats = convert()
        print(
            f"wrote {OUTPUT_PSA.relative_to(ROOT)}: "
            f"{stats['converted_pronouns']} pronouns, {stats['converted_verbs']} verbs, "
            f"{stats['review']} REVIEW rows"
        )
        return 0
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
