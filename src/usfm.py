"""Small USFM reader for the critical-text proof.

It handles the markers used by Philippians and Psalms and the wider set named
in spec.md.  The output is plain JSON-able data; no Typst lives here.

Unknown inline markers raise UsfmError by default.  A caller may pass
``ignored_inline_markers`` (or change ``IGNORED_INLINE_MARKERS``) to name
marker types that the project has deliberately decided to ignore; only those
types are skipped, and their inner text is kept.
"""
from __future__ import annotations

import re
from pathlib import Path

INLINE_SPANS = {"add", "wj", "nd", "qt", "qs", "bk", "tl", "sig", "rq", "w", "brk"}
# Marker names in this set, opening or closing, are skipped when a caller
# explicitly allows them.  The default is empty: strict parsing.
IGNORED_INLINE_MARKERS: frozenset[str] = frozenset()
NOTE_BOUNDARY = re.compile(r"\\(f\*|fqa\*?|fr|ft|fv)(?![a-z])")
MARKER = re.compile(r"\\([a-z0-9]+)(\*?)")
KNOWN_INLINE = INLINE_SPANS | {"ref", "f", "v", "brko", "brkc"}
NOTE_MARKERS = {"fqa", "ft", "fr", "fv"}


class UsfmError(ValueError):
    pass


def _merge_text(out: list, text: str) -> None:
    if not text:
        return
    if out and out[-1].get("type") == "text":
        out[-1]["text"] += text
    else:
        out.append({"type": "text", "text": text})


def _inline_error(
    s: str,
    i: int,
    context: dict | None,
    message: str,
) -> UsfmError:
    snippet = s[max(0, i - 30):min(len(s), i + 60)].strip()
    if context:
        file_part = str(context.get("file") or "")
        line_part = f":{context['line']}" if context.get("line") is not None else ""
        verse_part = (
            f" (verse {context['verse']})"
            if context.get("verse") is not None
            else ""
        )
        prefix = f"{file_part}{line_part}{verse_part}: "
        return UsfmError(f"{prefix}{message}: {snippet!r}")
    return UsfmError(f"{message}: {snippet!r}")


def parse_inlines(
    s: str,
    *,
    context: dict | None = None,
    ignored: frozenset[str] | set[str] | None = None,
) -> list:
    """Turn inline USFM into a small tree.

    ``context`` is an optional mutable dict with ``file``, ``line`` and
    ``verse`` keys used in diagnostics.  The ``verse`` key is updated when a
    verse marker is read.
    """
    allowed_ignored = IGNORED_INLINE_MARKERS if ignored is None else frozenset(ignored)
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
            if marker in allowed_ignored:
                i = after
                continue
            if marker in KNOWN_INLINE:
                raise _inline_error(
                    s, i, context, f"unmatched closing marker \\{marker}*"
                )
            raise _inline_error(
                s, i, context, f"unsupported closing marker \\{marker}*"
            )

        if marker in allowed_ignored:
            i = after
            continue

        if marker == "f":
            j = s.find("\\f*", after)
            if j < 0:
                raise _inline_error(
                    s, i, context, "footnote has no closing \\f*"
                )
            flush()
            out.append({
                "type": "footnote",
                "note": parse_footnote(
                    s[after:j], context=context, ignored=allowed_ignored
                ),
            })
            i = j + 3
            continue

        if marker == "v":
            vm = re.match(r"\s*(\d+)[ \t]*", s[after:])
            if not vm:
                raise _inline_error(
                    s, i, context, "verse marker has no number"
                )
            number = int(vm.group(1))
            if context is not None:
                context["verse"] = number
            flush()
            out.append({"type": "verse", "number": number})
            i = after + vm.end()
            continue

        if marker in ("brko", "brkc"):
            flush()
            out.append({
                "type": "bracket_open" if marker == "brko" else "bracket_close"
            })
            i = after
            continue

        if marker in INLINE_SPANS:
            end = f"\\{marker}*"
            j = s.find(end, after)
            if j < 0:
                raise _inline_error(
                    s, i, context, f"missing closing marker \\{marker}*"
                )
            inner = s[after:j].strip()
            i = j + len(end)
            flush()
            if marker == "w":
                inner = inner.split("|", 1)[0]
            child = parse_inlines(inner, context=context, ignored=allowed_ignored)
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
                raise _inline_error(
                    s, i, context, "missing closing marker \\ref*"
                )
            raw = s[after:j].strip()
            i = j + len(end)
            display = raw.split("|", 1)[0].strip()
            flush()
            out.append({
                "type": "ref",
                "display": parse_inlines(
                    display, context=context, ignored=allowed_ignored
                ),
            })
            continue

        if marker in NOTE_MARKERS:
            raise _inline_error(
                s, i, context, f"unsupported inline marker \\{marker}"
            )

        raise _inline_error(
            s, i, context, f"unsupported inline marker \\{marker}"
        )

    flush()
    return out


def parse_footnote(
    body: str,
    *,
    context: dict | None = None,
    ignored: frozenset[str] | set[str] | None = None,
) -> dict:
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
            parts.append({
                "kind": "ft",
                "inlines": parse_inlines(text, context=context, ignored=ignored),
            })
        elif cur == "fqa":
            parts.append({
                "kind": "fqa",
                "inlines": parse_inlines(text, context=context, ignored=ignored),
            })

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
    """Return (line_number, marker, rest) records from a USFM file."""
    records: list[list] = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("\\"):
            m = re.match(r"\\([a-z0-9]+)\*?(?:[ \t]+(.*))?$", line)
            if not m:
                raise UsfmError(
                    f"line {line_no}: cannot read USFM line: {line[:80]!r}"
                )
            records.append([line_no, m.group(1), m.group(2) or ""])
        elif records:
            # A wrapped continuation line belongs to the previous marker.
            records[-1][2] += " " + line.strip()
        else:
            raise UsfmError(
                f"line {line_no}: text before first marker: {line[:80]!r}"
            )
    return records


METADATA = {
    "id", "h", "toc1", "toc2", "toc3", "mt1", "mt2", "mt3",
    "is", "ip", "ide", "usfm", "rem", "sts",
}


def parse_usfm(
    path: str | Path,
    chapters: list[int] | None = None,
    *,
    ignored_inline_markers: frozenset[str] | set[str] | None = None,
) -> dict:
    path = Path(path)
    records = _line_records(path.read_text(encoding="utf-8"))
    book = {"code": "", "title": "", "running": "", "events": []}
    events = book["events"]
    context = {"file": path.name, "line": None, "verse": None}
    ignored = ignored_inline_markers

    def inline(rest: str) -> list:
        return parse_inlines(rest, context=context, ignored=ignored)

    for line_no, marker, rest in records:
        context["line"] = line_no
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
                raise UsfmError(
                    f"{path.name}:{line_no}: bad chapter marker: {rest!r}"
                ) from exc
            context["verse"] = None
            events.append({"type": "chapter", "number": n})
        elif marker == "p":
            events.append({"type": "para", "inlines": inline(rest)})
        elif marker == "m":
            events.append({"type": "para", "inlines": inline(rest)})
        elif marker in ("q1", "q", "q2", "qr"):
            style = {"q1": "q1", "q": "q1", "q2": "q2", "qr": "qr"}[marker]
            events.append({
                "type": "poetry", "style": style, "inlines": inline(rest)
            })
        elif marker == "qa":
            # Acrostic heading line (Hebrew letter then its transliteration).
            events.append({"type": "acrostic", "text": rest})
        elif marker == "b":
            events.append({"type": "stanza_break"})
        elif marker == "lf":
            events.append({"type": "block_para", "inlines": inline(rest)})
        elif marker in ("li1", "li2"):
            events.append({
                "type": "list", "level": int(marker[-1]), "inlines": inline(rest)
            })
        elif marker == "pc":
            events.append({"type": "pc", "inlines": inline(rest)})
        elif marker == "d":
            events.append({"type": "d", "inlines": inline(rest)})
        elif marker == "ms":
            events.append({"type": "ms", "text": rest})
        elif marker in ("s1", "s2"):
            events.append({
                "type": "heading",
                "level": int(marker[-1]),
                "inlines": inline(rest),
            })
        elif marker == "r":
            events.append({"type": "refs", "inlines": inline(rest)})
        elif marker == "tn":
            events.append({"type": "textnote", "inlines": inline(rest)})
        else:
            raise UsfmError(
                f"{path.name}:{line_no}: unsupported USFM marker "
                f"\\{marker}: {rest[:70]!r}"
            )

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
