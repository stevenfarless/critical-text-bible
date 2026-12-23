"""Small USFM reader for the critical-text proof.

It handles the markers used by Philippians and Psalms and the wider set named
in spec.md.  The output is plain JSON-able data; no Typst lives here.
"""
from __future__ import annotations

import re
from pathlib import Path

INLINE_SPANS = {"add", "wj", "nd", "qt", "qs", "bk", "tl", "sig", "rq", "w", "brk"}
NOTE_BOUNDARY = re.compile(r"\\(f\*|fqa\*?|fr|ft|fv)(?![a-z])")
MARKER = re.compile(r"\\([a-z0-9]+)(\*?)")


class UsfmError(ValueError):
    pass


def _merge_text(out: list, text: str) -> None:
    if not text:
        return
    if out and out[-1].get("type") == "text":
        out[-1]["text"] += text
    else:
        out.append({"type": "text", "text": text})


def parse_inlines(s: str) -> list:
    """Turn inline USFM into a small tree."""
    out: list = []
    buf: list[str] = []
    i = 0

    def flush() -> None:
        if buf:
            _merge_text(out, "".join(buf))
            buf.clear()

    while i < len(s):
        if s[i] != "\\":
            buf.append(s[i])
            i += 1
            continue

        m = MARKER.match(s, i)
        if not m:
            buf.append(s[i])
            i += 1
            continue

        marker, star = m.group(1), m.group(2) == "*"
        after = m.end()

        if star:
            # A closing marker should normally be consumed by its opener.
            i = after
            continue

        if marker == "f":
            j = s.find("\\f*", after)
            if j < 0:
                raise UsfmError(f"footnote has no closing \\f*: {s[i:i + 100]!r}")
            flush()
            out.append({"type": "footnote", "note": parse_footnote(s[after:j])})
            i = j + 3
            continue

        if marker == "v":
            vm = re.match(r"\s*(\d+)[ \t]*", s[after:])
            if not vm:
                raise UsfmError(f"verse marker has no number: {s[i:i + 40]!r}")
            flush()
            out.append({"type": "verse", "number": int(vm.group(1))})
            i = after + vm.end()
            continue

        if marker in ("brko", "brkc"):
            flush()
            out.append({"type": "bracket_open" if marker == "brko" else "bracket_close"})
            i = after
            continue

        if marker in INLINE_SPANS:
            end = f"\\{marker}*"
            j = s.find(end, after)
            if j < 0:
                inner = s[after:].strip()
                i = len(s)
            else:
                inner = s[after:j].strip()
                i = j + len(end)
            flush()
            if marker == "w":
                inner = inner.split("|", 1)[0]
            child = parse_inlines(inner)
            if marker == "add":
                out.append({"type": "add", "inlines": child})
            elif marker in ("wj", "w"):
                out.append({"type": "wj", "inlines": child})
            elif marker == "brk":
                out.append({"type": "bracket", "inlines": child})
            else:
                out.append({"type": "span", "marker": marker, "inlines": child})
            continue

        if marker == "ref":
            end = "\\ref*"
            j = s.find(end, after)
            if j < 0:
                raw = s[after:].strip()
                i = len(s)
            else:
                raw = s[after:j].strip()
                i = j + len(end)
            display = raw.split("|", 1)[0].strip()
            flush()
            out.append({"type": "ref", "display": parse_inlines(display)})
            continue

        if marker in ("fqa", "ft", "fr", "fv"):
            # Stray note-level marker outside a note: drop the marker.
            i = after
            continue

        # Unknown inline marker: drop it but keep any following text.
        i = after

    flush()
    return out


def parse_footnote(body: str) -> dict:
    """Parse a footnote body (the text between \\f and \\f*)."""
    body = body.strip()
    if body.startswith("+"):
        body = body[1:].lstrip()

    parts: list = []
    cur = None
    pos = 0

    def flush(seg: str) -> None:
        nonlocal cur
        text = seg.strip()
        if cur is None or not text:
            return
        if cur in ("fr", "fv"):
            parts.append({"kind": cur, "text": text})
        elif cur == "ft":
            parts.append({"kind": "ft", "inlines": parse_inlines(text)})
        elif cur == "fqa":
            parts.append({"kind": "fqa", "inlines": parse_inlines(text)})

    for m in NOTE_BOUNDARY.finditer(body):
        flush(body[pos:m.start()])
        tok = m.group(1)
        if tok == "f*":
            cur = None
        elif tok.startswith("fqa"):
            # \fqa* closes an alternate reading; following text is \ft again.
            cur = "ft" if tok.endswith("*") else "fqa"
        else:
            cur = tok
        pos = m.end()
    flush(body[pos:])
    return {"parts": parts}


def _line_records(text: str):
    """Yield (marker, rest) records from a USFM file."""
    records: list[list[str]] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("\\"):
            m = re.match(r"\\([a-z0-9]+)\*?(?:[ \t]+(.*))?$", line)
            if not m:
                raise UsfmError(f"cannot read USFM line: {line[:80]!r}")
            records.append([m.group(1), m.group(2) or ""])
        elif records:
            # A wrapped continuation line belongs to the previous marker.
            records[-1][1] += " " + line.strip()
        else:
            raise UsfmError(f"text before first marker: {line[:80]!r}")
    return records


METADATA = {
    "id", "h", "toc1", "toc2", "toc3", "mt1", "mt2", "mt3",
    "is", "ip", "ide", "usfm", "rem", "sts",
}


def parse_usfm(path: str | Path, chapters: list[int] | None = None) -> dict:
    path = Path(path)
    records = _line_records(path.read_text(encoding="utf-8"))
    book = {"code": "", "title": "", "running": "", "events": []}
    events = book["events"]

    for marker, rest in records:
        rest = rest.strip()
        if marker in METADATA:
            if marker == "id":
                book["code"] = rest.split()[0] if rest else ""
            elif marker == "h":
                book["running"] = rest
            elif marker == "mt1":
                book["title"] = rest
            continue

        if marker == "c":
            try:
                n = int(rest.split()[0])
            except (ValueError, IndexError) as exc:
                raise UsfmError(f"bad chapter marker: {rest!r}") from exc
            events.append({"type": "chapter", "number": n})
        elif marker == "p":
            events.append({"type": "para", "inlines": parse_inlines(rest)})
        elif marker == "m":
            events.append({"type": "para", "inlines": parse_inlines(rest)})
        elif marker in ("q1", "q", "q2", "qr"):
            style = {"q1": "q1", "q": "q1", "q2": "q2", "qr": "qr"}[marker]
            events.append({"type": "poetry", "style": style, "inlines": parse_inlines(rest)})
        elif marker == "qa":
            # Acrostic heading line (Hebrew letter then its transliteration).
            events.append({"type": "acrostic", "text": rest})
        elif marker == "b":
            events.append({"type": "stanza_break"})
        elif marker == "lf":
            events.append({"type": "block_para", "inlines": parse_inlines(rest)})
        elif marker in ("li1", "li2"):
            events.append({"type": "list", "level": int(marker[-1]), "inlines": parse_inlines(rest)})
        elif marker == "pc":
            events.append({"type": "pc", "inlines": parse_inlines(rest)})
        elif marker == "d":
            events.append({"type": "d", "inlines": parse_inlines(rest)})
        elif marker == "ms":
            events.append({"type": "ms", "text": rest})
        elif marker in ("s1", "s2"):
            events.append({"type": "heading", "level": int(marker[-1]), "inlines": parse_inlines(rest)})
        elif marker == "r":
            events.append({"type": "refs", "inlines": parse_inlines(rest)})
        elif marker == "tn":
            events.append({"type": "textnote", "inlines": parse_inlines(rest)})
        else:
            raise UsfmError(f"unsupported USFM marker \\{marker} in {path.name}: {rest[:70]!r}")

    if not book["title"]:
        book["title"] = book["running"] or book["code"]
    if not book["running"]:
        book["running"] = book["title"]

    if chapters is not None:
        wanted = set(chapters)
        filtered = []
        keep = False
        for ev in events:
            if ev["type"] == "chapter":
                keep = ev["number"] in wanted
            if keep:
                filtered.append(ev)
        book["events"] = filtered
    return book
