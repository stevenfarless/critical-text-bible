"""Turn parsed USFM events into clean Typst content files."""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from usfm import parse_usfm

EDITION_TITLE = "The Critical Text Bible with Integrated and Footnoted Variants"

TYPST_SPECIAL = set("\\#$*_[]@<>~`;")

# Two or more verses can start on the same typeset line in margin-only builds
# (for example the Philippians proof and the full New Testament proof).  For
# those, the builder measures the draft layout and passes the number of slots
# each label must move left.  The full New Testament build now keeps every
# verse number in the margin; inline_verses remains available for older hybrid
# builds.
SHIFT_ACTIVE = [{}]
INLINE_ACTIVE = [set()]
LABEL_LOG = [None]
CURRENT_CHAPTER = [1]
MINOR_WORDS = {
    "a", "an", "the", "and", "or", "of", "for", "to", "in", "on", "at", "by",
    "with", "from", "as", "but", "nor", "so", "yet",
}


# Words whose automatic hyphenation looks wrong in EB Garamond; keep them whole.
PROTECT_WORDS = ("mutilators", "persecuting")


def esc(text: str) -> str:
    out = []
    for ch in text:
        if ch in TYPST_SPECIAL:
            out.append("\\")
        out.append(ch)
    s = "".join(out)
    for w in PROTECT_WORDS:
        s = re.sub(rf"\b{w}\b", f"#box[{w}]", s)
    return s


def typst_str(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def smallcaps_source(text: str) -> str:
    """Make ALL-CAPS USFM titles print as real small caps."""
    if not text or not text.isupper():
        return text
    words = text.split()
    out = []
    for i, word in enumerate(words):
        if re.fullmatch(r"[IVXLCDM]+", word) and len(word) <= 5:
            out.append(word)
        else:
            low = word.lower()
            if i > 0 and low in MINOR_WORDS:
                out.append(low)
            else:
                out.append(word[0].upper() + word[1:].lower())
    return " ".join(out)


def plain_text(tokens) -> str:
    out = []
    for t in tokens:
        kind = t["type"]
        if kind == "text":
            out.append(t["text"])
        elif kind in ("add", "wj", "span", "ref", "bracket"):
            out.append(plain_text(t.get("inlines", t.get("display", []))))
        elif kind == "footnote":
            pass
    return "".join(out)


def gen_note(note: dict) -> str:
    chunks = []
    for part in note["parts"]:
        kind = part["kind"]
        if kind in ("fr", "fv"):
            s = f"#noteref[{esc(part['text'])}]"
            start = part["text"][:1]
            end = part["text"][-1:]
        elif kind == "fqa":
            s = f"#fqa[{gen_inline(part['inlines'])[0]}]"
            pt = plain_text(part["inlines"])
            start, end = pt[:1], pt[-1:]
        else:  # ft
            s = gen_inline(part["inlines"])[0]
            pt = plain_text(part["inlines"])
            start, end = pt[:1], pt[-1:]
        chunks.append((s, start, end))

    if not chunks:
        return ""
    out = [chunks[0][0]]
    for (s, start, end), (prev_s, prev_start, prev_end) in zip(chunks[1:], chunks[:-1]):
        if start in ",.;:!?)]”’" or prev_end in "([“‘":
            sep = ""
        else:
            sep = " "
        out.append(sep + s)
    return "".join(out)


def gen_inline(tokens, chap: int | None = None):
    """Return (Typst markup, chapter-number-used)."""
    chap_box = [chap]

    def verse(n: int) -> str:
        c = chap_box[0]
        if c is not None:
            chap_box[0] = None
            count = SHIFT_ACTIVE[0].get((c, n), 0)
            if count:
                return f"#vn({n}, chap: {c}, nudge: {count});"
            return f"#vn({n}, chap: {c});"
        if LABEL_LOG[0] is not None:
            LABEL_LOG[0].append((CURRENT_CHAPTER[0], n))
        key = (CURRENT_CHAPTER[0], n)
        if key in INLINE_ACTIVE[0]:
            return f"#vn-inline({n});"
        count = SHIFT_ACTIVE[0].get(key, 0)
        if count:
            return f"#vn({n}, nudge: {count});"
        return f"#vn({n});"

    def walk(toks) -> str:
        out = []
        for t in toks:
            kind = t["type"]
            if kind == "text":
                out.append(esc(t["text"]))
            elif kind == "add":
                out.append(f"#add[{walk(t['inlines'])}];")
            elif kind == "wj":
                out.append(f"#wj[{walk(t['inlines'])}];")
            elif kind == "bracket":
                out.append(f"#bracketed[[[{walk(t['inlines'])}]]];")
            elif kind == "bracket_open":
                out.append("#bracketopen();")
            elif kind == "bracket_close":
                out.append("#bracketclose();")
            elif kind == "span":
                out.append(walk(t["inlines"]))
            elif kind == "ref":
                out.append(f"#xref[{walk(t['display'])}];")
            elif kind == "footnote":
                out.append(f"#footnote[{gen_note(t['note'])}];")
            elif kind == "verse":
                out.append(verse(t["number"]))
            else:
                raise ValueError(f"unknown inline token: {kind}")
        return "".join(out)

    markup = walk(tokens)
    return markup, chap_box[0] is None


def gen_qr(tokens, chap: int | None = None):
    """Flush-right italic line; footnotes stay in roman and outside emphasis."""
    chap_box = [chap]
    parts = []
    buf = []

    def flush():
        if buf:
            parts.append("#emph[" + gen_inline(buf)[0] + "]")
            buf.clear()

    for t in tokens:
        if t["type"] == "footnote":
            flush()
            parts.append(gen_inline([t])[0])
        elif t["type"] == "verse":
            flush()
            c = chap_box[0]
            if c is not None:
                chap_box[0] = None
                count = SHIFT_ACTIVE[0].get((c, t["number"]), 0)
                suffix = f", nudge: {count}" if count else ""
                parts.append(f"#vn({t['number']}, chap: {c}{suffix});")
            else:
                if LABEL_LOG[0] is not None:
                    LABEL_LOG[0].append((CURRENT_CHAPTER[0], t["number"]))
                key = (CURRENT_CHAPTER[0], t["number"])
                if key in INLINE_ACTIVE[0]:
                    parts.append(f"#vn-inline({t['number']});")
                else:
                    count = SHIFT_ACTIVE[0].get(key, 0)
                    if count:
                        parts.append(f"#vn({t['number']}, nudge: {count});")
                    else:
                        parts.append(f"#vn({t['number']});")
        else:
            buf.append(t)
    flush()
    return "#h(1fr)" + "".join(parts), chap_box[0] is None


def is_opening_punct(ch: str) -> bool:
    """Opening quotes and brackets that must not become the drop cap."""
    return ch in '"\'‘“([{' or unicodedata.category(ch) in ("Pi", "Ps")


def remove_first_letter(tokens, chap=None):
    """Remove the first real letter; keep opening punctuation with the initial.

    Returns (letter, tokens, chap_used).  If a chapter starts with an opening
    quote, the quote is returned before the letter (for example ``“D``) so the
    stylesheet can hang it outside the drop-cap box and show the real letter.
    """
    chap_box = [chap]
    found = [None]
    lead = []

    def walk(toks):
        out = []
        for t in toks:
            if found[0] is not None:
                out.append(t)
                continue
            kind = t["type"]
            if kind == "text":
                s = t["text"]
                k = 0
                while k < len(s) and (s[k].isspace() or is_opening_punct(s[k])):
                    if not s[k].isspace():
                        lead.append(s[k])
                    k += 1
                if k >= len(s):
                    continue
                core = s[k]
                rest = s[k + 1:]
                found[0] = "".join(lead) + core
                if rest:
                    nt = dict(t)
                    nt["text"] = rest
                    out.append(nt)
            elif kind in ("add", "wj", "span", "ref", "bracket"):
                key = "display" if kind == "ref" else "inlines"
                new_children, used = walk(t[key])
                nt = dict(t)
                nt[key] = new_children
                out.append(nt)
                if used and chap_box[0] is not None:
                    chap_box[0] = None
            else:
                out.append(t)
        return out, chap_box[0] is None

    new_tokens, _ = walk(tokens)
    return found[0], new_tokens


def line_markup(ev, chap=None):
    style = ev["style"]
    if style == "qr":
        return gen_qr(ev["inlines"], chap)
    markup, used = gen_inline(ev["inlines"], chap)
    if style == "q2":
        markup = "#h(3.5mm);" + markup
    return markup, used


def generate_content(book: dict, *, display_title: str | None = None,
                     title_size: float | None = None,
                     pagebreak_before_chapters=None, shift_counts=None,
                     inline_verses=None,
                     book_key: str | None = None, book_idx: int = 0,
                     label_log: list | None = None) -> str:
    events = book["events"]
    CURRENT_CHAPTER[0] = 1
    SHIFT_ACTIVE[0] = dict(shift_counts or {})
    INLINE_ACTIVE[0] = set(inline_verses or ())
    LABEL_LOG[0] = label_log
    title = display_title or book["title"]
    if title_size is None:
        lines = [f"#book-title[{esc(title)}]"]
    else:
        lines = [f"#book-title(size: {title_size}pt)[{esc(title)}]"]
    # None means every chapter after the first starts on a new page.  Pass a
    # set of chapter numbers to limit the page breaks to those chapters.
    # The chapter-per-page policy is retained by decision on issue #2; short
    # chapter-ending pages (such as the sparse Matthew pages) are an accepted
    # consequence of that policy.
    pagebreak_set = None if pagebreak_before_chapters is None else set(pagebreak_before_chapters)
    seen_chapter = False

    pending_chap = None
    pending_drop = False
    just_after_heading = False
    prev = "title"
    prev_dc_only = False
    i = 0

    # Keep very short closing sections (for example "Final Greetings") on one
    # page instead of leaving a heading and one verse at the foot of a page.
    def contains_type(obj, wanted):
        if isinstance(obj, dict):
            if obj.get("type") == wanted:
                return True
            return any(contains_type(v, wanted) for v in obj.values())
        if isinstance(obj, list):
            return any(contains_type(v, wanted) for v in obj)
        return False

    def contains_footnote(obj):
        return contains_type(obj, "footnote")

    gray_active = False

    sticky_paras = set()
    sec_chars = 0
    sec_paras = []
    sec_note = False

    def close_section():
        # Short sections without footnotes stay together; paragraphs with
        # footnotes use fnpara so the closing line can move with its note.
        if sec_paras and sec_chars < 400 and not sec_note:
            sticky_paras.update(sec_paras)

    for idx, e in enumerate(events):
        if e["type"] in ("heading", "chapter"):
            close_section()
            sec_chars = 0
            sec_paras = []
            sec_note = False
        elif e["type"] == "para":
            sec_chars += len(plain_text(e["inlines"]))
            if contains_footnote(e):
                sec_note = True
        elif contains_footnote(e):
            sec_note = True
        if e["type"] == "para":
            sec_paras.append(idx)
    close_section()

    while i < len(events):
        ev = events[i]
        kind = ev["type"]

        if kind == "chapter":
            n = ev["number"]
            CURRENT_CHAPTER[0] = n
            fresh = len(lines) > 0 and (
                seen_chapter if pagebreak_set is None else n in pagebreak_set
            )
            seen_chapter = True
            if fresh:
                lines.append("#pagebreak()")
            if book_key is not None:
                label = f"chap_{book_key}_{n}"
                lines.append(f"#anchor({typst_str(label)}) <{label}>")
                lines.append(f"#heading(level: 2, outlined: true, bookmarked: true)[Chapter {n}]")
                lines.append(
                    f"#chapter-start({n}, fresh: {str(fresh).lower()}, "
                    f"book: {typst_str(book_key)}, bookidx: {book_idx})"
                )
            else:
                lines.append(f"#chapter-start({n}, fresh: {str(fresh).lower()})")
            pending_chap = n
            pending_drop = True
            just_after_heading = False
            prev = "chapter"
            prev_dc_only = False
            i += 1

        elif kind == "heading":
            body, _ = gen_inline(ev["inlines"])
            if ev["level"] == 1:
                section = typst_str(plain_text(ev["inlines"]))
                if book_key is not None:
                    meta = (
                        f"(section: {section}, book: {typst_str(book_key)}, "
                        f"bookidx: {book_idx})"
                    )
                else:
                    meta = f"(section: {section})"
                lines.append(f"#s1(meta: {meta})[{body}]")
            else:
                lines.append(f"#s2[{body}]")
            just_after_heading = True
            prev = "heading"
            prev_dc_only = False
            i += 1

        elif kind == "refs":
            body, _ = gen_inline(ev["inlines"])
            lines.append(f"#refs[{body}]")
            just_after_heading = True
            prev = "refs"
            prev_dc_only = False
            i += 1

        elif kind == "textnote":
            body, _ = gen_inline(ev["inlines"])
            lines.append(f"#textnote[{body}]")
            just_after_heading = False
            prev = "textnote"
            prev_dc_only = False
            i += 1

        elif kind == "ms":
            body = esc(smallcaps_source(ev["text"]))
            lines.append(f"#ms[{body}]")
            just_after_heading = True
            prev = "ms"
            prev_dc_only = False
            i += 1

        elif kind == "d":
            tokens = ev["inlines"]
            # A psalm superscription can open with \v 1 (for example Psalm 3).
            # Pull that first verse marker out so the centred title stays clean
            # and the numbers are placed at the block's left margin.
            vnum = None
            chap = None
            rest_tokens = []
            for tok in tokens:
                if vnum is None and tok.get("type") == "verse":
                    vnum = tok["number"]
                    chap = pending_chap
                    pending_chap = None
                else:
                    rest_tokens.append(tok)
            body, _ = gen_inline(rest_tokens)
            above = "12pt" if just_after_heading else "6.5pt"
            args = [f"above: {above}"]
            if vnum is not None:
                args.append(f"vnum: {vnum}")
            if chap is not None:
                args.append(f"chap: {chap}")
            lines.append(f"#dblock({', '.join(args)})[{body}]")
            # The drop cap still opens the first line of poetry after a
            # superscription (Psalm 3 is the proof example).
            just_after_heading = True
            prev = "d"
            prev_dc_only = False
            i += 1

        elif kind == "stanza_break":
            i += 1

        elif kind == "acrostic":
            # A pair of \qa lines: the Hebrew letter and its transliteration.
            parts = []
            while i < len(events) and events[i]["type"] == "acrostic":
                parts.append(events[i]["text"])
                i += 1
            hebrew = esc(parts[0]) if parts else ""
            translit = esc(" ".join(parts[1:])) if len(parts) > 1 else ""
            lines.append(f"#acrostic[{hebrew}][{translit}]")
            # The opening acrostic heading must not consume the chapter number
            # or the drop cap; those belong to the first verse line below it.
            just_after_heading = False
            prev = "acrostic"
            prev_dc_only = False

        elif kind == "poetry":
            # What spacing goes above this stanza?
            if just_after_heading or prev in ("refs", "d", "ms"):
                above = "12pt"
            elif prev == "acrostic":
                above = "8pt"
            elif prev == "poetry":
                above = "6.5pt" if prev_dc_only else "13pt"
            elif prev in ("title",):
                above = "0pt"
            else:
                above = "6.5pt"

            stanza = []
            while i < len(events) and events[i]["type"] == "poetry":
                stanza.append(events[i])
                i += 1
            while i < len(events) and events[i]["type"] == "stanza_break":
                i += 1

            if pending_drop:
                # Short opening stanzas still get a three-line initial.  Borrow
                # lines from the next stanza so the initial has three lines to
                # sit beside; any leftover lines follow directly beneath it.
                borrowed = False
                next_stanza = []
                if len(stanza) < 3:
                    while len(stanza) + len(next_stanza) < 3 and i < len(events):
                        if events[i]["type"] == "stanza_break":
                            i += 1
                            continue
                        if events[i]["type"] == "poetry":
                            next_stanza.append(events[i])
                            borrowed = True
                            i += 1
                            continue
                        break
                    while i < len(events) and events[i]["type"] == "poetry":
                        next_stanza.append(events[i])
                        i += 1
                combined = stanza + next_stanza
                first3 = combined[:3]
                rest = combined[3:]
                letter, first_tokens = remove_first_letter(first3[0]["inlines"]) if first3 else (None, [])
                if letter and len(first3) == 3:
                    first_style = first3[0]["style"]
                    if first_style == "qr":
                        body1, used1 = gen_qr(first_tokens, pending_chap)
                    else:
                        body1, used1 = gen_inline(first_tokens, pending_chap)
                        if first_style == "q2":
                            body1 = "#h(3.5mm);" + body1
                    if used1:
                        pending_chap = None
                    body2, used2 = line_markup(first3[1], pending_chap)
                    if used2:
                        pending_chap = None
                    body3, used3 = line_markup(first3[2], pending_chap)
                    if used3:
                        pending_chap = None
                    lines.append(
                        f"#poem-dc-stanza({typst_str(letter)}, above: {above}, "
                        f"lines: ([{body1}], [{body2}], [{body3}]))"
                    )
                    if rest:
                        rest_bodies = []
                        for k, e in enumerate(rest):
                            b, used = line_markup(e, pending_chap if k == 0 else None)
                            if used:
                                pending_chap = None
                            rest_bodies.append(b)
                        lines.append("#poem-stanza(above: 0pt, lines: (" + ", ".join(f"[{b}]" for b in rest_bodies) + ",))")
                        prev_dc_only = False
                    else:
                        # If the initial borrowed the whole following stanza, the
                        # next break still needs full stanza spacing.
                        prev_dc_only = not borrowed
                    pending_drop = False
                    pending_chap = None
                    just_after_heading = False
                    prev = "poetry"
                    continue

            # Ordinary stanza.
            stanza_bodies = []
            for k, e in enumerate(stanza):
                b, used = line_markup(e, pending_chap if k == 0 else None)
                if used:
                    pending_chap = None
                stanza_bodies.append(b)
            lines.append(
                f"#poem-stanza(above: {above}, lines: ("
                + ", ".join(f"[{b}]" for b in stanza_bodies)
                + ",))"
            )
            pending_drop = False
            pending_chap = None
            just_after_heading = False
            prev = "poetry"
            prev_dc_only = False

        elif kind == "para":
            # 6.5 pt is the paragraph leading: separate blocks need it to keep
            # the 13 pt baseline rhythm, so consecutive paragraphs read as one
            # continuous column with an indent, as in the Treveris sampler.
            above = "10pt" if just_after_heading else ("0pt" if prev == "title" else "6.5pt")
            if pending_drop:
                letter, new_tokens = remove_first_letter(ev["inlines"])
                if letter:
                    body, used = gen_inline(new_tokens, pending_chap)
                    if used:
                        pending_chap = None
                    # A short opening paragraph (for example Phil 1:1) would
                    # leave the lower two drop-cap lines empty.  Let the next
                    # paragraph start beside the initial after a visual
                    # paragraph break (line break + 5 mm indent).
                    step = 1
                    if (
                        len(plain_text(ev["inlines"])) < 200
                        and i + 1 < len(events)
                        and events[i + 1]["type"] == "para"
                    ):
                        nxt, _ = gen_inline(events[i + 1]["inlines"])
                        body += "#linebreak()#h(5mm)" + nxt
                        step = 2
                    gray_arg = ", gray: true" if gray_active else ""
                    lines.append(f"#drop-para({typst_str(letter)}, above: {above}{gray_arg})[{body}]")
                    pending_drop = False
                    pending_chap = None
                    just_after_heading = False
                    prev = "para"
                    prev_dc_only = False
                    i += step
                    continue
                pending_drop = False

            opens_gray = contains_type(ev, "bracket_open")
            closes_gray = contains_type(ev, "bracket_close")
            if opens_gray:
                gray_active = True
            body, used = gen_inline(ev["inlines"], pending_chap)
            pending_chap = None
            indent = "0mm" if (just_after_heading or prev in ("title", "chapter")) else "5mm"
            gray_arg = ", gray: true" if gray_active else ""
            # Keep a lead-in paragraph with the poem that follows it, and keep
            # short sections together.
            if contains_footnote(ev):
                lines.append(f"#fnpara(above: {above}, indent: {indent}{gray_arg})[{body}]")
            else:
                sticky = (i + 1 < len(events) and events[i + 1]["type"] == "poetry") or i in sticky_paras
                sticky_arg = ", sticky: true" if sticky else ""
                lines.append(f"#para(above: {above}, indent: {indent}{sticky_arg}{gray_arg})[{body}]")
            if closes_gray:
                gray_active = False
            just_after_heading = False
            prev = "para"
            prev_dc_only = False
            i += 1

        elif kind == "block_para":
            body, used = gen_inline(ev["inlines"], pending_chap)
            pending_chap = None
            pending_drop = False
            above = "12pt" if just_after_heading else "6.5pt"
            lines.append(f"#lf-block(above: {above})[{body}]")
            just_after_heading = False
            prev = "lf"
            prev_dc_only = False
            i += 1

        elif kind == "list":
            body, used = gen_inline(ev["inlines"], pending_chap)
            pending_chap = None
            pending_drop = False
            above = "12pt" if just_after_heading else "6.5pt"
            lines.append(f"#list-item(above: {above}, level: {ev['level']})[{body}]")
            just_after_heading = False
            prev = "list"
            prev_dc_only = False
            i += 1

        elif kind == "pc":
            body, used = gen_inline(ev["inlines"], pending_chap)
            pending_chap = None
            pending_drop = False
            lines.append(f"#pc[{body}]")
            just_after_heading = False
            prev = "pc"
            prev_dc_only = False
            i += 1

        else:
            raise ValueError(f"unknown event type: {kind}")

    LABEL_LOG[0] = None
    return "\n".join(lines) + "\n"


def write_build(project: Path, *, php_shift_counts=None, php_inline_verses=None,
                php_labels: list | None = None):
    build = project / "build"
    build.mkdir(exist_ok=True)

    include_import = '#import "../src/treveris.typ": *\n'
    php = parse_usfm(project / "usfm" / "PHP.usfm")
    php_content = generate_content(
        php, shift_counts=php_shift_counts, inline_verses=php_inline_verses,
        label_log=php_labels,
    )
    (build / "philippians-content.typ").write_text(include_import + php_content, encoding="utf-8")
    (build / "philippians.typ").write_text(
        '#import "../src/treveris.typ": *\n'
        '#show: treveris-book.with(running-title: "Philippians", '
        f'pdf-title: "Philippians — {EDITION_TITLE} (Treveris-style proof)")\n'
        '#include "philippians-content.typ"\n',
        encoding="utf-8",
    )

    # Psalm 1 is the proof page. Psalm 1 in the base text has no superscription
    # or Selah, so Psalm 3 is added as a second feature page for those markers.
    psa = parse_usfm(project / "usfm" / "PSA.usfm", chapters=[1, 3])
    psa_content = generate_content(psa, display_title="Psalms")
    (build / "psalm1-content.typ").write_text(include_import + psa_content, encoding="utf-8")
    (build / "psalm1.typ").write_text(
        '#import "../src/treveris.typ": *\n'
        '#show: treveris-book.with(running-title: "Psalms", '
        f'pdf-title: "Psalm 1 — {EDITION_TITLE} (Treveris-style proof, with Psalm 3 feature page)")\n'
        '#include "psalm1-content.typ"\n',
        encoding="utf-8",
    )
    return {
        "philippians": (build / "philippians.typ"),
        "psalm1": (build / "psalm1.typ"),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    print(write_build(root))
