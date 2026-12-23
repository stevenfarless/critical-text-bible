#!/usr/bin/env python3
"""Build the full New Testament proof with linked contents and footnotes.

    python3 build_nt.py

Inputs:  usfm/nt/bsb/*.usfm, fonts/, src/treveris.typ, src/generate.py
Output:  new-testament-proof.pdf (also copied to docs/ for GitHub Pages)
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from generate import EDITION_TITLE, esc, generate_content, typst_str  # noqa: E402
from margin_audit import (  # noqa: E402
    find_verse_label_nudges,
    read_guides,
    verify_margin_labels,
)
from usfm import parse_usfm  # noqa: E402

BSB = ROOT / "usfm" / "nt" / "bsb"
OUT_DIR = ROOT / "build" / "nt"
PDF_DIR = OUT_DIR / "pdf"
TYPST = ROOT / "bin" / "typst"
FONTS = ROOT / "fonts"
OUTPUT = ROOT / "new-testament-proof.pdf"
DOCS = ROOT / "docs"
LINK_BASE = "https://ctb.invalid/"

NT_BOOKS = [
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
    "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
    "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
]

# Verses missing from the BSB verse numbering.  The wording follows the BSB
# footnotes / MSB (Majority) text, set in dark-gray double brackets.
MISSING_SINGLE = {
    ("MAT", 17, 21): r"\wj But this kind does not come out except by prayer and fasting.”\wj*",
    ("MAT", 18, 11): r"\wj For the Son of Man came to save the lost.\wj*",
    ("MAT", 23, 14): r"\wj Woe to you, scribes and Pharisees, you hypocrites! You defraud widows of their houses, and for a show make lengthy prayers. Therefore you will receive greater condemnation.\wj*",
    ("MRK", 7, 16): r"\wj If anyone has ears to hear, let him hear.”\wj*",
    ("MRK", 9, 44): r"\wj where ‘their worm never dies, and the fire is never quenched.’\wj*",
    ("MRK", 9, 46): r"\wj where ‘their worm never dies, and the fire is never quenched.’\wj*",
    ("MRK", 11, 26): r"\wj But if you \add do\add* not forgive, neither \add will\add* your Father in heaven forgive your trespasses.”\wj*",
    ("MRK", 15, 28): r"So the Scripture was fulfilled that says, “And He was numbered with \add the\add* transgressors.”",
    ("LUK", 17, 36): r"Two men will be in the field. One will be taken and the other left.",
    ("LUK", 23, 17): r"Now \add Pilate\add* was obligated to release to \add the people\add* one \add prisoner\add* at \add the\add* feast.",
    ("JHN", 5, 4): r"For from time to time an angel descended into the pool and stirred the water. As soon as it was stirred, the first to enter \add the pool\add* would be healed of his disease.",
    ("ACT", 8, 37): r"And Philip said, “If you believe with all your heart, you may be baptized.” The eunuch replied, “I believe that Jesus Christ is the Son of God.”",
    ("ACT", 15, 34): r"Silas, however, decided to remain there.",
    ("ACT", 24, 7): r"But Lysias the commander came with great force and took him out of our hands.",
    ("ACT", 28, 29): r"When he had said this, the Jews went away, disputing sharply among themselves.",
    ("ROM", 16, 24): r"\add May\add* the grace of our Lord Jesus Christ \add be\add* with you all. Amen.",
}

MISSING_NOTES = {
    ("MAT", 17, 21): r"BYZ and TR include verse 21; the earliest manuscripts do not include it. See \ref Mark 9:29|MRK 9:29\ref*.",
    ("MAT", 18, 11): r"BYZ and TR include verse 11; the earliest manuscripts do not include it. See \ref Luke 19:10|LUK 19:10\ref*.",
    ("MAT", 23, 14): r"BYZ and TR include verse 14; the earliest manuscripts do not include it. See \ref Mark 12:40|MRK 12:40\ref* and \ref Luke 20:47|LUK 20:47\ref*.",
    ("MRK", 7, 16): r"BYZ and TR include verse 16; the earliest manuscripts do not include it.",
    ("MRK", 9, 44): r"BYZ and TR include verse 44; the earliest manuscripts do not include it. See verse 48 and \ref Isaiah 66:24|ISA 66:24\ref*.",
    ("MRK", 9, 46): r"BYZ and TR include verse 46; the earliest manuscripts do not include it. See verse 48 and \ref Isaiah 66:24|ISA 66:24\ref*.",
    ("MRK", 11, 26): r"BYZ and TR include verse 26; the earliest manuscripts do not include it. See \ref Matthew 6:15|MAT 6:15\ref*.",
    ("MRK", 15, 28): r"BYZ and TR include verse 28; the earliest manuscripts do not include it. See \ref Isaiah 53:12|ISA 53:12\ref* and \ref Luke 22:37|LUK 22:37\ref*.",
    ("LUK", 17, 36): r"TR includes verse 36; the earliest manuscripts do not include it. See \ref Matthew 24:40|MAT 24:40\ref*.",
    ("LUK", 23, 17): r"BYZ and TR include verse 17; the earliest manuscripts do not include it. See \ref Matthew 27:15|MAT 27:15\ref* and \ref Mark 15:6|MRK 15:6\ref*.",
    ("JHN", 5, 4): r"NE, BYZ, and TR include verse 4; the earliest manuscripts do not include it.",
    ("ACT", 8, 37): r"TR includes verse 37; the earliest manuscripts do not include it.",
    ("ACT", 15, 34): r"TR includes verse 34; the earliest manuscripts do not include it.",
    ("ACT", 24, 7): r"TR includes verse 7; the earliest manuscripts do not include it.",
    ("ACT", 28, 29): r"BYZ and TR include verse 29; the earliest manuscripts do not include it.",
    ("ROM", 16, 24): r"SBL, BYZ, and TR include verse 24; the earliest manuscripts do not include it.",
}

ROMANS_14_DOXOLOGY = (
    r"Now to Him who is able to strengthen you by my gospel and by the proclamation of Jesus Christ, "
    r"according to \add the\add* revelation of \add the\add* mystery concealed for ages past "
    r"\v 25 but now revealed \add and\add* made known through the writings of the prophets by \add the\add* "
    r"command of the eternal God, in order to lead all nations to the obedience \add that comes from\add* faith — "
    r"\v 26 \add to the\add* only wise God \add be\add* glory forever through Jesus Christ! Amen."
)

FN_RE = re.compile(r"\\f\s+\+?.*?\\f\*", re.S)


def verse_first_words(book: dict) -> dict[tuple[int, int], str]:
    """Return the first word of each verse for label-association checks."""
    words: dict[tuple[int, int], str] = {}
    chapter = 1
    current: tuple[int, int] | None = None

    def walk(tokens) -> None:
        nonlocal current
        for token in tokens:
            kind = token["type"]
            if kind == "verse":
                current = (chapter, token["number"])
                words.setdefault(current, "")
            elif kind == "text":
                if current is not None and not words[current]:
                    m = re.search(r"[^\W_]+", token["text"], re.UNICODE)
                    if m:
                        words[current] = m.group(0).casefold()
            elif kind in ("add", "wj", "span", "bracket"):
                walk(token["inlines"])
            elif kind == "ref":
                walk(token.get("display", []))

    for event in book["events"]:
        if event["type"] == "chapter":
            chapter = event["number"]
            current = None
        elif "inlines" in event:
            walk(event["inlines"])
    return {key: word for key, word in words.items() if word}


def chapter_span(text: str, ch: int) -> tuple[int, int]:
    m = re.search(rf"\\c {ch}\b", text)
    if not m:
        raise ValueError(f"chapter {ch} not found")
    start = m.end()
    nxt = re.search(rf"\\c {ch + 1}\b", text[start:])
    end = start + nxt.start() if nxt else len(text)
    return start, end


def remove_notes(body: str, predicate) -> str:
    return FN_RE.sub(lambda m: "" if predicate(m.group(0)) else m.group(0), body)


def insert_missing(body: str, v: int, ins: str) -> str:
    m = re.search(rf"\\v {v + 1}\b", body)
    if not m:
        raise ValueError(f"next verse {v + 1} not found")
    pos = m.start()
    pre = body[:pos]
    prev_m = re.search(rf"\\v {v - 1}\b", pre)
    tail = pre[prev_m.start():] if prev_m else pre
    sec = tail.rfind("\n\\s1 ")
    if sec != -1:
        idx = (prev_m.start() if prev_m else 0) + sec
        # Insert at the end of the previous section, before the next heading.
        return body[:idx] + " " + ins.strip() + body[idx:]
    # Insert just before the next verse marker, inside its paragraph.
    return body[:pos] + ins + body[pos:]


def transform_book(code: str, text: str) -> str:
    if code == "JHN":
        # Keep the verse 3 variant note; the verse 4 text moves to its own
        # bracketed verse below.
        def trim_jhn(m):
            if "awaiting the moving" in m.group(0):
                return r"\f + \fr 5:3 \ft NE, BYZ, and TR include \fqa awaiting the moving of the waters.\f*"
            return m.group(0)

        text = FN_RE.sub(trim_jhn, text)

    if code == "3JN":
        # Keep "with you face to face" on one page in the final sentence.
        # Non-breaking spaces prevent a page break inside the phrase.
        old_3jn = r"speak \add with you face\add* to \add face\add*."
        new_3jn = (
            "speak \\add with\u00a0you\u00a0face\\add*\u00a0"
            "to\u00a0\\add face\\add*."
        )
        if old_3jn not in text:
            raise ValueError("3 John 1:14 source text did not match")
        text = text.replace(old_3jn, new_3jn, 1)

    if code == "ACT":
        # The BSB note at Acts 24:6 groups the TR additions for verses 6, 7,
        # and 8. Keep the notes for verses 6 and 8; verse 7 is restored in
        # brackets below.
        old_act24 = (
            r"\f + \fr 24:6 \ft TR includes \fqa and we would have judged him according to our law. "
            r"\fv 7\fv*But Lysias the commander came with great force and took him out of our hands, "
            r"\fv 8\fv*ordering his accusers to come before you.\f*"
        )
        new_act24 = (
            r"\f + \fr 24:6 \ft TR includes \fqa and we would have judged him according to our law.\f*"
        )
        if old_act24 not in text:
            raise ValueError("Acts 24:6 source note did not match")
        text = text.replace(old_act24, new_act24, 1)
        act24_end = r"about all our charges \add against\add* him.”"
        if act24_end not in text:
            raise ValueError("Acts 24:8 source text did not match")
        text = text.replace(
            act24_end,
            act24_end
            + r"\f + \fr 24:8 \ft TR includes before this verse: "
            r"\fqa ordering his accusers to come before you.\f*",
            1,
        )

    for (b, ch, v), verse_text in MISSING_SINGLE.items():
        if b != code:
            continue
        start, end = chapter_span(text, ch)
        body = text[start:end]
        body = remove_notes(body, lambda n, v=v: bool(re.search(rf"\\fv {v}\\fv\*", n)))
        note = MISSING_NOTES[(b, ch, v)]
        ins = (
            f"\\v {v} \\brk {verse_text}\\brk*"
            f"\\f + \\fr {ch}:{v} \\ft {note}\\f* "
        )
        body = insert_missing(body, v, ins)
        body = re.sub(r"[ \t]{2,}", " ", body)
        text = text[:start] + body + text[end:]

    if code == "LUK":
        # Luke 22:43–44: bracket the two verses and replace the short BSB
        # note with a fuller note on a notice before them.
        old_43 = (
            "\\p \\v 43 Then an angel from heaven appeared to Him \\add and\\add* strengthened Him. "
            "\\v 44 And in \\add His\\add* anguish, He prayed more earnestly, and His sweat "
            "became like drops of blood falling to the ground.\\f + \\fr 22:44 \\ft Some manuscripts "
            "do not include verses 43 and 44.\\f*"
        )
        if old_43 not in text:
            raise ValueError("Luke 22:43–44 source did not match")
        note_43 = (
            "Some early Greek manuscripts do not include verses 43–44, including Papyrus 75, "
            "Codex Vaticanus, and Codex Alexandrinus. Most surviving Greek manuscripts do include "
            "them, and a few manuscripts place them after Matthew 26:39. The verses have been read "
            "in the church since ancient times. This edition keeps them because they are in the BSB "
            "and in most manuscripts, and sets them in double brackets to show the manuscript "
            "difference."
        )
        new_43 = (
            "\\tn Some early manuscripts do not include verses 43–44.\n"
            "\\p \\brko\\v 43 Then an angel from heaven appeared to Him \\add and\\add* strengthened Him. "
            "\\v 44 And in \\add His\\add* anguish, He prayed more earnestly, and His sweat "
            "became like drops of blood falling to the ground.\\brkc"
            "\\f + \\fr 22:44 \\ft " + note_43 + "\\f*"
        )
        text = text.replace(old_43, new_43, 1)

        # Luke 23:34a: bracket only the first sentence of verse 34 and keep a
        # footnote-only treatment.  A centered verse-wide notice could imply
        # that the whole of verse 34 is uncertain; the bracket, note, and
        # README all state that only the first sentence is in question.
        old_34 = (
            "\\p \\v 34 Then Jesus said, \\wj “Father, forgive them, for they do not know what "
            "they are doing.”\\wj*\\f + \\fr 23:34 \\ft Some manuscripts do not include \\fqa Then "
            "Jesus said, “Father... what they are doing.”\\f* And they divided up His garments by "
            "casting lots.\\f + \\fr 23:34 \\ft See \\ref Psalm 22:18|PSA 22:18\\ref*.\\f*"
        )
        if old_34 not in text:
            raise ValueError("Luke 23:34 source did not match")
        note_34 = (
            "Some early Greek manuscripts do not include this sentence, including Papyrus 75, "
            "Codex Vaticanus, and Codex Washingtonianus. Most manuscripts include it."
        )
        new_34 = (
            "\\p \\v 34 \\brk Then Jesus said, \\wj “Father, forgive them, for they do not know "
            "what they are doing.”\\wj*\\brk*"
            "\\f + \\fr 23:34 \\ft " + note_34 + "\\f*"
            " And they divided up His garments by casting lots."
            "\\f + \\fr 23:34 \\ft See \\ref Psalm 22:18|PSA 22:18\\ref*.\\f*"
        )
        text = text.replace(old_34, new_34, 1)

    if code == "MRK":
        # Mark 16:9–20: the BSB prints these verses.  Set the whole block in
        # dark-gray double brackets with one opening and one closing bracket,
        # and add a note on the manuscripts before the section heading.
        start, end = chapter_span(text, 16)
        body = text[start:end]
        head = "\n\\s1 Jesus Appears to Mary Magdalene\n"
        idx = body.find(head)
        if idx == -1:
            raise ValueError("Mark 16:9 heading not found")
        before = body[:idx]
        tail = body[idx + len(head):]
        out = []
        opened = closed = False
        for line in tail.splitlines():
            if line.startswith("\\p "):
                if not opened and re.search(r"\\v 9\b", line):
                    line = "\\p \\brko" + line[3:]
                    opened = True
                if re.search(r"\\v 20\b", line):
                    line = line.rstrip() + "\\brkc"
                    closed = True
            out.append(line)
        if not (opened and closed):
            raise ValueError("Mark 16:9–20 bracket boundaries not found")
        notice = (
            "\\tn Some of the earliest manuscripts do not include 16:9–20."
            "\\f + \\fr 16:9 \\ft Verses 9–20 are often called the Longer Ending of Mark. "
            "Some of the earliest manuscripts do not include them, including Codex Sinaiticus "
            "and Codex Vaticanus; a few other early witnesses end the book at verse 8 or give "
            "only the shorter ending (see note on verse 8). Most surviving Greek manuscripts "
            "do include verses 9–20, and early Christian writers such as Irenaeus knew them. "
            "Some manuscripts have the shorter ending followed by verses 9–20, and at least "
            "one adds a paragraph after verse 14. This edition keeps the verses because they "
            "are in the BSB and are found in most manuscripts, and sets them in double "
            "brackets to show the manuscript difference.\\f*"
        )
        body = before + "\n" + notice + "\n" + head + "\n" + "\n".join(out)
        text = text[:start] + body + text[end:]

    if code == "JHN":
        # John 7:53–8:11: bracket the whole passage.  Replace the short BSB
        # note at 7:52 with the fuller note at 8:11, and put the notice before
        # the opening bracket at 7:53.
        old_52 = (
            "\\f + \\fr 7:52 \\ft Some early manuscripts do not include "
            "\\ref John 7:53|JHN 7:53\\ref* through \\ref John 8:11|JHN 8:11\\ref*.\\f*"
        )
        if old_52 not in text:
            raise ValueError("John 7:52 note did not match")
        text = text.replace(old_52, "", 1)
        old_53 = "\\p \\v 53 Then each went to his own home."
        if old_53 not in text:
            raise ValueError("John 7:53 source did not match")
        notice_7 = "\\tn Some of the earliest manuscripts do not include 7:53–8:11."
        text = text.replace(
            old_53,
            notice_7 + "\n\\p \\brko\\v 53 Then each went to his own home.",
            1,
        )
        note_7 = (
            "Verses 7:53–8:11 are often called the story of the woman caught in adultery. Some of "
            "the earliest Greek manuscripts do not include it, including Papyrus 66, Papyrus 75, "
            "Codex Sinaiticus, and Codex Vaticanus. Most later Greek manuscripts do include it, and "
            "it appears in the Latin Vulgate and in many later translations. Some manuscripts place "
            "it after John 7:36, after John 21:25, or after Luke 21:38, with small differences in "
            "wording. The passage has been read in the church since ancient times. This edition keeps "
            "it because it is in the BSB and in most manuscripts, and sets it in double brackets to "
            "show the manuscript difference."
        )
        old_11 = (
            "\\p \\wj “Then neither do I condemn you,”\\wj* Jesus declared. "
            "\\wj “Now go and sin no more.”\\wj*"
        )
        if old_11 not in text:
            raise ValueError("John 8:11 source did not match")
        text = text.replace(
            old_11,
            old_11 + "\\brkc\\f + \\fr 7:53 \\ft " + note_7 + "\\f*",
            1,
        )

    if code == "ROM":
        # Verses 24–26 are absent from Romans 14 in the BSB; insert the
        # bracketed doxology at the end of chapter 14 with its footnote.
        start, end = chapter_span(text, 14)
        body = text[start:end]
        body = remove_notes(
            body,
            lambda n: "place the text of" in n and "16:25" in n,
        )
        body = body.rstrip() + (
            "\n\\s1 Doxology\n"
            "\\r (\\ref Jude 1:24–25|JUD 24-25\\ref*)\n"
            "\\p \\v 24 \\brk " + ROMANS_14_DOXOLOGY + "\\brk*"
            "\\f + \\fr 14:26 \\ft Some manuscripts place the text of "
            "\\ref Romans 16:25–27|ROM 16:25-27\\ref* here; "
            "the earliest manuscripts do not include them at this point.\\f*\n"
        )
        text = text[:start] + body + text[end:]

    return text


def contents_line(code: str, title: str, chapters: list[int]) -> str:
    out = [
        "#block(above: 11pt, below: 0pt, width: 100%, breakable: false, {",
        "  set par(justify: false, leading: 6.5pt, spacing: 0pt, first-line-indent: 0pt)",
        f'  link("{LINK_BASE}book/{code}")[#box(width: 100%, inset: (y: 0.5mm), text(font: font-head, size: 11.5pt, fill: red, weight: "medium", smallcaps({typst_str(title)})))]',
        "  v(0.7mm)",
        '  line(length: 100%, stroke: 0.35pt + rgb("#d9bfc4"))',
        "  v(1.8mm)",
        "  grid(",
        "    columns: (1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr),",
        "    column-gutter: 0.8mm,",
        "    row-gutter: 1.1mm,",
    ]
    for n in chapters:
        out.append(
            f'    link("{LINK_BASE}chap/{code}/{n}")[#box(width: 100%, height: 6.8mm, '
            f'align(center + horizon, text(font: font-head, size: 9.8pt, fill: ink)[{n}]))],'
        )
    out += ["  )", "})"]
    return "\n".join(out)


def front_matter(book_infos: list[tuple[str, str, list[int]]]) -> str:
    lines = [
        "#v(42mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 19pt, fill: red, weight: "medium", tracking: 0.4pt, smallcaps("The Critical Text Bible")))',
        "  v(3mm)",
        '  align(center, text(font: font-head, size: 11.5pt, fill: ink, style: "italic")[with Integrated and Footnoted Variants])',
        "  v(20mm)",
        '  align(center, text(font: font-head, size: 15pt, fill: red, weight: "medium", tracking: 0.5pt, smallcaps("The New Testament")))',
        "  v(20mm)",
        '  align(center, text(font: font-head, size: 10pt, fill: ink, style: "italic")[An enhanced edition based on the Berean Standard Bible (BSB)])',
        "  v(2.5mm)",
        '  align(center, text(font: font-head, size: 8.5pt, fill: caption-gray)[Critical-text base · Footnote variants · Restored verse numbers])',
        "})",
        "#pagebreak()",
        "#metadata((about: true))",
        "#v(7mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 15pt, fill: red, weight: "medium", tracking: 0.5pt, smallcaps("About This Edition")))',
        "})",
        "#v(5mm)",
    ]

    def about_heading(text, top=2.5):
        if top:
            lines.append(f"#v({top}mm)")
        lines.extend([
            "#block(above: 0pt, below: 0pt, width: 100%, {",
            "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
            f'  text(font: font-head, size: 10.5pt, fill: red, weight: "medium", smallcaps("{text}"))',
            "})",
            "#v(2.5mm)",
        ])

    def about_para(text, gap=0, italic_gray=False):
        if gap:
            lines.append(f"#v({gap}mm)")
        lines.extend([
            "#block(above: 0pt, below: 0pt, width: 100%, {",
            "  set par(justify: true, leading: 6.5pt, spacing: 0pt, first-line-indent: 0pt)",
        ])
        if italic_gray:
            lines.append('  set text(size: 9.5pt, fill: caption-gray, style: "italic")')
        lines.extend([
            f"  [{text}]",
            "})",
        ])

    about_para(
        "This New Testament is an independent edition based on the Berean Standard Bible (BSB). The BSB is in the public domain and provides the starting text. This is not the official BSB. In keeping with the BSB publishers’ request, the Berean name is used only to credit the source text, not as the name of this edition."
    )
    about_para(
        "The Critical Text Bible with Integrated and Footnoted Variants is a study edition. It keeps the BSB translation, uses the BSB notes as its starting point, restores missing verse numbers in dark-gray double brackets, and links variant notes to their verses. It is a study and review text, not a new translation or Greek text.",
        gap=3.4,
    )

    about_heading("What this project is")
    about_para(
        "The body text is the BSB text, with restored verses in brackets. The BSB New Testament follows a critical-text base: a modern reconstruction of the Greek New Testament from the earliest manuscripts. This edition does not replace the BSB text with the Majority Text or the Textus Receptus. Variant readings stay in footnotes."
    )

    about_heading("Critical text, Majority Text, and Textus Receptus")
    about_para(
        "Modern critical editions include Nestle-Aland (NA), the SBL Greek New Testament (SBL), and Editio Critica Maior (ECM). The BSB New Testament follows this critical-text base."
    )
    about_para(
        "The Majority Text, also called the Byzantine text, is the Greek reading found in most surviving manuscripts. The Majority Standard Bible (MSB), also called the Majority Bible, is a public-domain English New Testament translated from the Robinson-Pierpont Byzantine Majority Text. The BSB marks Majority readings with BYZ. The Majority Bible is a useful comparison, but it is not the starting text or main text of this edition.",
        gap=3.4,
    )
    about_para(
        "The Textus Receptus (TR) is the printed Greek New Testament behind the King James Version (KJV). The BSB source key defines TR as Scrivener’s and Stephanus’s editions. The Majority Text and TR are close, but not identical. Neither is the main text of this edition.",
        gap=4.2,
    )

    lines.append("#pagebreak()")
    about_heading("What this edition adds", top=0)
    about_para(
        "No existing BSB verse is rewritten. Variant readings remain in footnotes. Philippians 4:13 shows how this works. The body keeps the BSB wording, “through Christ who gives me strength.” The BSB footnote gives the critical reading, “in the One who gives me strength,” and the Majority Text and Textus Receptus reading, “in Christ who gives me strength.”"
    )
    about_para(
        "The BSB notes are generally retained. This edition adds, expands, replaces, or moves notes to explain restored verses and major bracketed passages: Mark 16:9–20, John 7:53–8:11, Luke 22:43–44, and Luke 23:34a. They are selected notes, not a complete textual apparatus, and do not list every manuscript or small difference. Notes on restored verses keep the BSB witness labels and cross-references where possible.",
        gap=2.4,
    )
    about_para(
        "Verses absent from the BSB verse numbering are restored in dark-gray double brackets. This edition restores sixteen single verses and Romans 14:24–26, nineteen verses in all. Their wording follows the BSB footnotes or the Majority Text, and each note says that the earliest manuscripts do not include the passage. Many are familiar from the King James Version; they are bracketed because they are not in the critical-text main line. Mark 16:9–20, John 7:53–8:11, Luke 22:43–44, and the first sentence of Luke 23:34 are also set in double brackets with manuscript notes; Luke 23:34a has a footnote only.",
        gap=2.4,
    )

    about_heading("How to use the notes")
    about_para(
        "Footnotes use short witness labels. Greek editions: NA (Nestle-Aland), SBL (SBL Greek New Testament), ECM (Editio Critica Maior), NE (Eberhard Nestle), WH (Westcott and Hort). Manuscript tradition: BYZ (Byzantine, or Majority Text). Ancient versions: LXX (Septuagint), PT (Peshitta), HF (Harklean Syriac). Other witness: DSS (Dead Sea Scrolls). TR (Textus Receptus) and BSB (Berean Standard Bible) are also cited. For BYZ notes, compare the MSB; for TR notes, compare the KJV. Footnote markers link to notes; note numbers link back to the verse."
    )

    about_heading("Source attribution", top=3.0)
    source_para = (
        "Source text: The Holy Bible, Berean Standard Bible, BSB, produced in "
        "cooperation with Bible Hub, Discovery Bible, OpenBible.com, and the "
        "Berean Bible Translation Committee. The BSB text was dedicated to the "
        "public domain on April 30, 2023 (CC0 1.0)."
    )
    about_para(source_para)
    about_para(
        "A study and review text, not a new translation.",
        gap=2.4,
        italic_gray=True,
    )
    lines += [
        "#pagebreak()",
        "#metadata((contents: true))",
        "#block(above: 4pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 14pt, fill: red, weight: "medium", smallcaps("Contents")))',
        "})",
        "#v(3.5mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        f'  align(center, link("{LINK_BASE}testament/NT")[#text(font: font-head, size: 10pt, fill: red, weight: "medium", smallcaps("The New Testament"))])',
        "})",
        "#v(2.5mm)",
    ]
    for code, title, chapters in book_infos:
        if code == "1PE":
            # Balance the four contents pages: James ends p. 6, and
            # 1 Peter through Revelation fill p. 7.
            lines.append("#pagebreak()")
        lines.append(contents_line(code, title, chapters))
    lines += [
        "#pagebreak()",
        "#metadata((testament: true))",
        "#v(62mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 22pt, fill: red, weight: "medium", tracking: 0.6pt, smallcaps("The New Testament")))',
        "})",
    ]
    return "\n".join(lines) + "\n"


def compile_typst(source: Path, output: Path) -> None:
    cmd = [
        str(TYPST), "compile", "--root", str(ROOT), "--font-path", str(FONTS),
        str(source), str(output),
    ]
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    if not TYPST.exists():
        raise SystemExit(f"Typst not found at {TYPST}. Restore bin/typst.")
    if not FONTS.exists():
        raise SystemExit(f"Fonts folder not found at {FONTS}.")

    import fitz  # PyMuPDF

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)

    book_infos: list[tuple[str, str, list[int]]] = []
    transformed: dict[str, tuple[dict, str]] = {}

    for code in NT_BOOKS:
        src = BSB / f"{code}.usfm"
        raw = transform_book(code, src.read_text(encoding="utf-8"))
        out_path = OUT_DIR / f"{code}.usfm"
        out_path.write_text(raw, encoding="utf-8")
        parsed = parse_usfm(out_path)
        title = parsed["title"]
        chapters = sorted(e["number"] for e in parsed["events"] if e["type"] == "chapter")
        book_infos.append((code, title, chapters))
        transformed[code] = (parsed, title)

    # 1. Front matter (title page, linked contents, testament page).
    front_source = OUT_DIR / "00-front.typ"
    front_source.write_text(
        '#import "../../src/treveris.typ": *\n'
        "#show: doc => treveris-book.with(\n"
        '  running-title: "",\n'
        f'  pdf-title: {typst_str(EDITION_TITLE + " — New Testament (Treveris-style proof)")},\n'
        ")(doc)\n"
        + front_matter(book_infos),
        encoding="utf-8",
    )
    front_pdf = PDF_DIR / "00-front.pdf"
    compile_typst(front_source, front_pdf)
    with fitz.open(front_pdf) as d:
        front_count = d.page_count
    print(f"Wrote front matter: {front_count} pages")

    # 2. Compile each book on its own, with the page counter shifted to the
    #    final page number.  Hidden headings record chapter start pages in the
    #    PDF outline so the combined contents and outline can use them.
    pages_so_far = 0
    book_pdfs: list[Path] = []
    book_pages: dict[str, int] = {}
    chapter_pages: dict[tuple[str, int], int] = {}

    def book_prefix(code: str, title: str, idx: int, start_display: int,
                    guide: bool) -> str:
        return (
            '#import "../../src/treveris.typ": *\n'
            "#show: doc => {\n"
            f"  counter(page).update({start_display})\n"
            "  treveris-book.with(\n"
            f"    running-title: {typst_str(title)},\n"
            f"    pdf-title: {typst_str(title + ' — ' + EDITION_TITLE + ' (Treveris-style proof)')},\n"
            f"    page-offset: {start_display - 1},\n"
            f"    label-guide: {str(guide).lower()},\n"
            "  )(doc)\n"
            "}\n"
            f"#metadata((book: {typst_str(title)}, bookidx: {idx}, opening: true))\n"
            f"#heading(level: 1, outlined: true, bookmarked: true)[{esc(title)}]\n"
        )

    for idx, (code, title, chapters) in enumerate(book_infos, start=1):
        parsed, _ = transformed[code]
        expected_labels: list[tuple[int, int]] = []
        start_display = front_count + pages_so_far + 1
        source = OUT_DIR / f"{code}.typ"
        pdf = PDF_DIR / f"{code}.pdf"
        # Draft pass: every verse uses a margin label plus a tiny white guide
        # dot at its exact start position.
        content = generate_content(
            parsed,
            display_title=title,
            book_key=code,
            book_idx=idx,
            label_log=expected_labels,
        )
        source.write_text(
            book_prefix(code, title, idx, start_display, guide=True) + content,
            encoding="utf-8",
        )
        compile_typst(source, pdf)
        guides = read_guides(pdf)
        # Every verse number belongs in the margin, including when its
        # verse begins mid-line.  When multiple verses start on one baseline,
        # shift the earlier labels left so the sequence reads across the margin.
        shift_counts = find_verse_label_nudges(pdf, expected_labels)
        content = generate_content(
            parsed,
            display_title=title,
            shift_counts=shift_counts,
            book_key=code,
            book_idx=idx,
        )
        source.write_text(
            book_prefix(code, title, idx, start_display, guide=False) + content,
            encoding="utf-8",
        )
        compile_typst(source, pdf)
        verify_margin_labels(
            pdf,
            expected_labels,
            book_code=code,
            first_words=verse_first_words(parsed),
            guides=guides,
        )
        stats = {"margin": len(expected_labels), "inline": 0}
        with fitz.open(pdf) as d:
            page_count = d.page_count
            toc = d.get_toc()
        book_local = None
        chap_local: dict[int, int] = {}
        for level, entry_title, page in toc:
            if level == 1 and entry_title == title:
                book_local = page
            elif entry_title.startswith("Chapter "):
                chap_local[int(entry_title.split()[1])] = page
        if book_local is None or any(n not in chap_local for n in chapters):
            raise SystemExit(f"Missing outline entries for {code}: {toc[:8]}")
        book_pages[code] = start_display + book_local - 2
        for n in chapters:
            chapter_pages[(code, n)] = start_display + chap_local[n] - 2
        book_pdfs.append(pdf)
        pages_so_far += page_count
        label_note = (
            f", {stats['inline']} inline / {stats['margin']} margin labels"
        )
        print(f"Wrote {code}: {page_count} pages (starts at page {start_display}{label_note})")

    # 3. Merge front matter and all books, replace contents links with real
    #    internal links, add the outline, and save the proof.
    merged = fitz.open()
    with fitz.open(front_pdf) as d:
        merged.insert_pdf(d)
    for pdf in book_pdfs:
        with fitz.open(pdf) as d:
            merged.insert_pdf(d)

    targets = {"testament/NT": front_count - 1}
    for code in NT_BOOKS:
        targets[f"book/{code}"] = book_pages[code]
        for n in next(ch for c, _, ch in book_infos if c == code):
            targets[f"chap/{code}/{n}"] = chapter_pages[(code, n)]

    replaced = 0
    for page_index in range(front_count):
        page = merged[page_index]
        for link in list(page.get_links()):
            uri = link.get("uri", "")
            if not uri.startswith(LINK_BASE):
                continue
            key = uri[len(LINK_BASE):].strip("/")
            if key not in targets:
                raise SystemExit(f"Unknown contents link target: {uri}")
            rect = link["from"]
            page.delete_link(link)
            page.insert_link({
                "kind": fitz.LINK_GOTO,
                "from": rect,
                "page": targets[key],
                "to": fitz.Point(0, 0),
                "zoom": 0,
            })
            replaced += 1

    toc = [[1, "The New Testament", front_count]]
    for code, title, chapters in book_infos:
        toc.append([2, title, book_pages[code] + 1])
        for n in chapters:
            toc.append([3, f"Chapter {n}", chapter_pages[(code, n)] + 1])
    merged.set_toc(toc)
    merged.set_metadata({
        "title": EDITION_TITLE + " — New Testament (Treveris-style proof)",
        "author": EDITION_TITLE,
    })
    merged.save(OUTPUT)
    total_pages = merged.page_count
    merged.close()
    print(f"Replaced {replaced} contents links; total {total_pages} pages")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    published = DOCS / "new-testament-proof.pdf"
    shutil.copy2(OUTPUT, published)
    print(f"Wrote {published.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
