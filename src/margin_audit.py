"""Read and check the red verse labels in the generated proofs."""
from __future__ import annotations

import re
from pathlib import Path

import fitz

RED = (0.65, 0.1, 0.18)
WHITE = (1.0, 1.0, 1.0)
LABEL_SIZE = 7.0
CHAP_LABEL_SIZE = 16.0
INLINE_LABEL_SIZE = 5.7
GUIDE_SIZE = 1.0
BASELINE_TOLERANCE = 0.6
MIN_LABEL_GAP = 1.0
LINE_START_TOLERANCE = 2.0
INLINE_BASELINE_TOLERANCE = 4.0
INLINE_RAISE = 2.3  # pt above the body baseline; matches vn-inline()

# Explicit regression cases from issue #1 (with the corrected references),
# plus Mark 15:42-43 and the three-verse same-line run in 1 Thess 5:16-18:
# book code -> chapter -> verse numbers that must stay separately legible and
# correctly associated with their own verse text.
REGRESSION_CASES = {
    "MAT": {3: (5, 6)},
    "MRK": {15: (42, 43)},
    "LUK": {23: (20, 21)},
    "JHN": {7: (43, 44, 47, 48), 8: (30, 31)},
    "ACT": {8: (36, 37), 15: (34, 35), 24: (6, 7, 8)},
    "ROM": {16: (23, 24)},
    "1TH": {5: (16, 17, 18)},
}

# These verse starts are expected to share one printed baseline while keeping
# both numbers in the margin, read left to right.
#
# Mark 15:42-43 is deliberately not here: 15:42 starts on the first line of
# its paragraph, and 15:43 starts partway through the next line (after the
# end of 15:42).  Their labels belong on two consecutive baselines, each beside
# the start of its own verse.  Mark 15:43 is covered by MIDLINE_CASES instead.
SAME_BASELINE_CASES = {
    "LUK": {23: ((20, 21),)},
    "JHN": {7: ((43, 44), (47, 48)), 8: ((30, 31),)},
    "ACT": {15: ((34, 35),)},
    "1TH": {5: ((16, 17, 18),)},
}

# Verse starts that must begin partway through a printed line and still use a
# margin label.  These are checked against the draft pass guide positions.
MIDLINE_CASES = {
    "MRK": {15: (43,)},
}

# Chapter-opening cases where a later verse starts on the same baseline as the
# large chapter number.  The chapter number must move left, then the verse
# label(s), so the sequence reads side by side without overprinting.
CHAPTER_SAME_BASELINE_CASES = {
    "MAT": {7: (2,)},
}


def _span_color(span) -> tuple[float, float, float]:
    return tuple(round(c, 2) for c in span["color"])


def _span_text(span) -> str:
    return "".join(chr(c[0]) for c in span["chars"]).strip()


def _baseline(span) -> float:
    return span["chars"][0][2][1]


def read_margin_labels(pdf_path: Path) -> list[dict]:
    """Read red 7 pt margin verse labels, including any placed off page."""
    labels: list[dict] = []
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            width = page.rect.width
            for span in page.get_texttrace():
                text = _span_text(span)
                if not text or _span_color(span) != RED:
                    continue
                if abs(span["size"] - LABEL_SIZE) > 0.1:
                    continue
                if not text.isdigit():
                    raise SystemExit(
                        f"Unexpected red 7 pt label {text!r} on page {page_no}"
                    )
                x0, x1 = span["bbox"][0], span["bbox"][2]
                if x0 < 2 or x1 > width - 2:
                    raise SystemExit(
                        f"{pdf_path.name}: margin label {text!r} is off the page on page {page_no}"
                    )
                labels.append({
                    "page": page_no,
                    "y": span["bbox"][1],
                    "y1": span["bbox"][3],
                    "baseline": _baseline(span),
                    "x0": x0,
                    "x1": x1,
                    "number": int(text),
                    "kind": "margin",
                })
    return labels


def read_chapter_labels(pdf_path: Path) -> list[dict]:
    """Read the large red chapter numbers (16 pt) from a proof."""
    labels: list[dict] = []
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            width = page.rect.width
            for span in page.get_texttrace():
                text = _span_text(span)
                if not text or _span_color(span) != RED:
                    continue
                if abs(span["size"] - CHAP_LABEL_SIZE) > 0.1:
                    continue
                if not text.isdigit():
                    continue
                x0, y0, x1, y1 = span["bbox"]
                if x0 < 2 or x1 > width - 2:
                    raise SystemExit(
                        f"{pdf_path.name}: chapter label {text!r} is off the page on page {page_no}"
                    )
                labels.append({
                    "page": page_no,
                    "y": y0,
                    "y1": y1,
                    "baseline": _baseline(span),
                    "x0": x0,
                    "x1": x1,
                    "number": int(text),
                    "kind": "chapter",
                })
    return labels


def read_inline_labels(pdf_path: Path) -> list[dict]:
    """Read small raised red verse labels placed inline at mid-line starts."""
    labels: list[dict] = []
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            width, height = page.rect.width, page.rect.height
            for span in page.get_texttrace():
                text = _span_text(span)
                if not text or _span_color(span) != RED:
                    continue
                if abs(span["size"] - INLINE_LABEL_SIZE) > 0.1:
                    continue
                if not text.isdigit():
                    raise SystemExit(
                        f"Unexpected red inline label {text!r} on page {page_no}"
                    )
                x0, y0, x1, y1 = span["bbox"]
                if x0 < 2 or x1 > width - 2 or y0 < 2 or y1 > height - 2:
                    raise SystemExit(
                        f"{pdf_path.name}: inline label {text!r} is off the page on page {page_no}"
                    )
                labels.append({
                    "page": page_no,
                    "y": y0,
                    "baseline": _baseline(span),
                    "x0": x0,
                    "x1": x1,
                    "number": int(text),
                    "kind": "inline",
                })
    return labels


def read_guides(pdf_path: Path) -> list[dict]:
    """Read the tiny white guide dots from a draft build."""
    guides: list[dict] = []
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            for span in page.get_texttrace():
                if _span_color(span) != WHITE:
                    continue
                if abs(span["size"] - GUIDE_SIZE) > 0.1:
                    continue
                if _span_text(span) != ".":
                    continue
                origin = span["chars"][0][2]
                guides.append({
                    "page": page_no,
                    "x": origin[0],
                    "baseline": origin[1],
                })
    return guides


def _page_lines(page) -> list[dict]:
    """Return body lines on a page as baseline + positioned characters."""
    chars_by_y: dict[float, list[dict]] = {}
    for span in page.get_texttrace():
        color = _span_color(span)
        text = _span_text(span)
        size = span["size"]
        is_margin = color == RED and abs(size - LABEL_SIZE) <= 0.1 and text.isdigit()
        is_chapter = color == RED and abs(size - CHAP_LABEL_SIZE) <= 0.1 and text.isdigit()
        is_inline = (
            color == RED and abs(size - INLINE_LABEL_SIZE) <= 0.1 and text.isdigit()
        )
        is_guide = color == WHITE and abs(size - GUIDE_SIZE) <= 0.1 and text == "."
        if is_margin or is_chapter or is_inline or is_guide:
            continue
        for ch in span["chars"]:
            char = chr(ch[0])
            if char == "\x00" or char == "\ufffd":
                continue
            origin = ch[2]
            bbox = ch[3]
            key = round(origin[1], 1)
            chars_by_y.setdefault(key, []).append({
                "char": char,
                "x0": bbox[0],
                "x1": bbox[2],
                "x": origin[0],
            })
    # Merge near-equal baselines (rounded y values a tenth apart).
    ordered = sorted(chars_by_y)
    lines: list[dict] = []
    for y in ordered:
        target = None
        for line in lines:
            if abs(line["baseline"] - y) < 0.45:
                target = line
                break
        if target is None:
            target = {"baseline": y, "chars": []}
            lines.append(target)
        target["chars"].extend(chars_by_y[y])
    for line in lines:
        line["chars"].sort(key=lambda c: c["x0"])
    lines.sort(key=lambda line: line["baseline"])
    return lines


def _nearest_line(
    lines: list[dict], baseline: float, tolerance: float
) -> dict | None:
    best = None
    best_dist = tolerance
    for line in lines:
        dist = abs(line["baseline"] - baseline)
        if dist <= best_dist:
            best = line
            best_dist = dist
    return best


def _line_left(line: dict) -> float | None:
    for char in line["chars"]:
        if not char["char"].isspace():
            return char["x0"]
    return None


def _first_token(text: str) -> str | None:
    m = re.search(r"[^\W_]+", text, re.UNICODE)
    return m.group(0).casefold() if m else None


def _tokens_match(got: str | None, expected: str) -> bool:
    if got is None:
        return False
    if got == expected:
        return True
    # The first word of a verse can be hyphenated over a line break; its
    # extracted prefix still has to match the start of the expected word.
    return (len(got) >= 2 or len(expected) == 1) and expected.startswith(got)


def _line_text(line: dict) -> str:
    return "".join(c["char"] for c in line["chars"])


def _line_text_after(line: dict, x: float) -> str:
    return "".join(c["char"] for c in line["chars"] if c["x0"] >= x - 0.5)


def _scan_pages(pdf_path: Path):
    """Yield (page_no, width, height, lines) for every page of a PDF."""
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            yield page_no, page.rect.width, page.rect.height, _page_lines(page)


def find_midline_verses(
    pdf_path: Path, expected: list[tuple[int, int]]
) -> set[tuple[int, int]]:
    """Return verse keys that start after other text on the same line.

    The draft build draws a tiny white guide dot at each verse start.  The
    dot's x position is compared with the left edge of its body line.
    """
    labels = _checked_labels(pdf_path, expected)
    guides = read_guides(pdf_path)
    if len(guides) != len(labels):
        raise SystemExit(
            f"{pdf_path.name}: found {len(guides)} verse-start guides, "
            f"expected {len(labels)}"
        )
    page_data = {}
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            page_data[page_no] = _page_lines(page)
    midline: set[tuple[int, int]] = set()
    for idx, (label, key) in enumerate(zip(labels, expected)):
        guide = guides[idx]
        if guide["page"] != label["page"]:
            raise SystemExit(
                f"{pdf_path.name}: guide {idx} is on page {guide['page']}, "
                f"label is on page {label['page']}"
            )
        if abs(guide["baseline"] - label["baseline"]) > 1.5:
            raise SystemExit(
                f"{pdf_path.name}: guide {idx} baseline {guide['baseline']:.2f} "
                f"does not match label baseline {label['baseline']:.2f}"
            )
        line = _nearest_line(
            page_data[label["page"]], label["baseline"], BASELINE_TOLERANCE
        )
        if line is None:
            raise SystemExit(
                f"{pdf_path.name}: no body line for label {label['number']} "
                f"on page {label['page']}"
            )
        left = _line_left(line)
        if left is None:
            raise SystemExit(
                f"{pdf_path.name}: empty body line for label {label['number']} "
                f"on page {label['page']}"
            )
        if guide["x"] > left + LINE_START_TOLERANCE:
            midline.add(key)
    return midline


def _checked_labels(pdf_path: Path, expected: list[tuple[int, int]]) -> list[dict]:
    labels = read_margin_labels(pdf_path)
    if len(labels) != len(expected):
        raise SystemExit(
            f"{pdf_path.name}: found {len(labels)} verse labels, expected {len(expected)}"
        )
    for idx, (label, (_, verse)) in enumerate(zip(labels, expected)):
        if label["number"] != verse:
            raise SystemExit(
                f"{pdf_path.name}: verse label {idx} is {label['number']}, expected {verse}"
            )
    return labels


def _baseline_groups(labels: list[dict]):
    by_page: dict[int, list[int]] = {}
    for idx, label in enumerate(labels):
        by_page.setdefault(label["page"], []).append(idx)
    for indices in by_page.values():
        ordered = sorted(indices, key=lambda i: (labels[i]["y"], i))
        group = [ordered[0]]
        for idx in ordered[1:]:
            if abs(labels[idx]["y"] - labels[group[0]]["y"]) < BASELINE_TOLERANCE:
                group.append(idx)
            else:
                yield group
                group = [idx]
        yield group


def find_verse_label_nudges(
    pdf_path: Path, expected: list[tuple[int, int]]
) -> dict[tuple[int, int], int]:
    """Find margin labels sharing a baseline and return left-shift slots.

    Large chapter numbers (which stand in the margin slot for verse 1) are
    included in the groups.  The returned keys use (chapter, verse); a chapter
    number uses (chapter, 1), which matches the chapter's opening verse.
    """
    labels = _checked_labels(pdf_path, expected)
    items: list[dict] = []
    for idx, label in enumerate(labels):
        items.append({
            "page": label["page"],
            "baseline": label["baseline"],
            "key": expected[idx],
            "order": (1, idx),
        })
    for chapter in read_chapter_labels(pdf_path):
        items.append({
            "page": chapter["page"],
            "baseline": chapter["baseline"],
            "key": (chapter["number"], 1),
            "order": (0, 0),
        })
    nudges: dict[tuple[int, int], int] = {}
    by_page: dict[int, list[dict]] = {}
    for item in items:
        by_page.setdefault(item["page"], []).append(item)
    for page_items in by_page.values():
        page_items.sort(key=lambda item: (item["baseline"], item["order"]))
        groups: list[list[dict]] = []
        for item in page_items:
            if groups and abs(item["baseline"] - groups[-1][0]["baseline"]) < BASELINE_TOLERANCE:
                groups[-1].append(item)
            else:
                groups.append([item])
        for group in groups:
            if len(group) < 2:
                continue
            group.sort(key=lambda item: item["order"])
            last = len(group) - 1
            for pos, item in enumerate(group):
                count = last - pos
                if count:
                    nudges[item["key"]] = count
    return nudges


def _nearest_line_index(lines: list[dict], baseline: float, tolerance: float) -> int | None:
    best = None
    best_dist = tolerance
    for index, line in enumerate(lines):
        dist = abs(line["baseline"] - baseline)
        if dist <= best_dist:
            best = index
            best_dist = dist
    return best


def _find_word_token(text: str, word: str, start: int = 0) -> int | None:
    """Return the end of the first token matching ``word`` at or after ``start``."""
    wanted = word.casefold()
    for match in re.finditer(r"[^\W_]+", text[start:], re.UNICODE):
        got = match.group(0).casefold()
        if _tokens_match(got, wanted):
            return start + match.end()
    return None


def verify_margin_labels(
    pdf_path: Path,
    expected: list[tuple[int, int]],
    book_code: str | None = None,
    first_words: dict[tuple[int, int], str] | None = None,
    guides: list[dict] | None = None,
) -> None:
    """Fail if a margin-only build has a missing, detached, or overlapping label.

    ``guides`` are the white verse-start dots from the draft pass.  When given,
    each final margin label must stay on the same page and baseline as its verse
    start.  ``first_words`` also checks that the label's body line contains the
    first word of its own verse.  Same-baseline labels must read left to right
    in verse order without touching or overlapping.
    """
    inline = read_inline_labels(pdf_path)
    if inline:
        raise SystemExit(
            f"{pdf_path.name}: found {len(inline)} inline verse label(s); "
            "margin-only builds must keep every verse number in the margin"
        )

    labels = _checked_labels(pdf_path, expected)
    for group in _baseline_groups(labels):
        if len(group) < 2:
            continue
        ordered = sorted(group)  # document/verse order
        by_x = sorted(ordered, key=lambda idx: labels[idx]["x0"])
        if by_x != ordered:
            page = labels[ordered[0]]["page"]
            raise SystemExit(
                f"{pdf_path.name}: same-baseline verse labels are out of order on page {page}"
            )
        for a, b in zip(ordered, ordered[1:]):
            left, right = labels[a], labels[b]
            if left["x1"] + MIN_LABEL_GAP > right["x0"]:
                raise SystemExit(
                    f"{pdf_path.name}: overlapping verse labels "
                    f"{left['number']} and {right['number']} on page {left['page']}"
                )

    chapters = read_chapter_labels(pdf_path)
    for chapter in chapters:
        for label in labels:
            if label["page"] != chapter["page"]:
                continue
            if (
                label["x1"] + 0.5 <= chapter["x0"]
                or chapter["x1"] + 0.5 <= label["x0"]
                or label["y1"] + 0.5 <= chapter["y"]
                or chapter["y1"] + 0.5 <= label["y"]
            ):
                continue
            raise SystemExit(
                f"{pdf_path.name}: chapter {chapter['number']} number overlaps "
                f"margin label {label['number']} on page {chapter['page']}"
            )

    if book_code in CHAPTER_SAME_BASELINE_CASES:
        chapter_by_number = {chapter["number"]: chapter for chapter in chapters}
        indices = {key: idx for idx, key in enumerate(expected)}
        for chapter_number, verses in CHAPTER_SAME_BASELINE_CASES[book_code].items():
            chapter = chapter_by_number.get(chapter_number)
            if chapter is None:
                raise SystemExit(
                    f"{pdf_path.name}: chapter {chapter_number} label missing"
                )
            keys = [(chapter_number, verse) for verse in verses]
            missing = [key for key in keys if key not in indices]
            if missing:
                raise SystemExit(
                    f"{pdf_path.name}: chapter-baseline regression verses missing: {missing}"
                )
            group = [labels[indices[key]] for key in keys]
            cursor = chapter["x1"]
            for label in group:
                if abs(label["baseline"] - chapter["baseline"]) > BASELINE_TOLERANCE:
                    raise SystemExit(
                        f"{pdf_path.name}: expected {chapter_number}:{verses} to share "
                        "the chapter number baseline"
                    )
                if cursor + MIN_LABEL_GAP > label["x0"]:
                    raise SystemExit(
                        f"{pdf_path.name}: chapter {chapter_number} and verse label "
                        f"{label['number']} are not separated in the margin"
                    )
                cursor = label["x1"]

    if guides is not None:
        if len(guides) != len(labels):
            raise SystemExit(
                f"{pdf_path.name}: found {len(guides)} verse-start guides, "
                f"expected {len(labels)}"
            )
        for idx, (label, guide) in enumerate(zip(labels, guides)):
            chapter, verse = expected[idx]
            if guide["page"] != label["page"]:
                raise SystemExit(
                    f"{pdf_path.name}: margin label {chapter}:{verse} is on page "
                    f"{label['page']}, but its verse starts on page {guide['page']}"
                )
            if abs(guide["baseline"] - label["baseline"]) > 1.5:
                raise SystemExit(
                    f"{pdf_path.name}: margin label {chapter}:{verse} baseline "
                    f"{label['baseline']:.2f} does not match verse start "
                    f"{guide['baseline']:.2f}"
                )

    if first_words is not None or guides is not None:
        lines_by_page = {
            page_no: lines
            for page_no, _, _, lines in _scan_pages(pdf_path)
        }
    else:
        lines_by_page = {}

    if first_words is not None:
        line_groups: dict[tuple[int, float], tuple[dict, list[tuple[int, dict, str]]]] = {}
        for idx, label in enumerate(labels):
            key = expected[idx]
            word = first_words.get(key)
            if not word:
                raise SystemExit(
                    f"{pdf_path.name}: no first word for regression verse "
                    f"{key[0]}:{key[1]}"
                )
            lines = lines_by_page.get(label["page"], [])
            line_index = _nearest_line_index(lines, label["baseline"], BASELINE_TOLERANCE)
            if line_index is None:
                raise SystemExit(
                    f"{pdf_path.name}: no body line for margin label "
                    f"{key[0]}:{key[1]} on page {label['page']}"
                )
            line = lines[line_index]
            left = _line_left(line)
            if left is None:
                raise SystemExit(
                    f"{pdf_path.name}: empty body line for margin label "
                    f"{key[0]}:{key[1]} on page {label['page']}"
                )
            if label["x1"] + 0.5 > left:
                raise SystemExit(
                    f"{pdf_path.name}: margin label {key[0]}:{key[1]} is not "
                    f"clear of the text margin on page {label['page']}"
                )
            group_key = (label["page"], line["baseline"])
            entry = line_groups.setdefault(group_key, (line, []))
            entry[1].append((idx, label, word))
        for (page, _), (line, entries) in line_groups.items():
            entries.sort(key=lambda item: item[0])
            text = _line_text(line)
            cursor = 0
            for idx, label, word in entries:
                chapter, verse = expected[idx]
                end = _find_word_token(text, word, cursor)
                if end is None:
                    raise SystemExit(
                        f"{pdf_path.name}: margin label {chapter}:{verse} sits "
                        f"beside a line without its first word {word!r} "
                        f"(page {page})"
                    )
                cursor = end

    if guides is not None and book_code in MIDLINE_CASES:
        indices = {key: idx for idx, key in enumerate(expected)}
        guide_by_key = {key: guides[idx] for idx, key in enumerate(expected)}
        for chapter, verses in MIDLINE_CASES[book_code].items():
            for verse in verses:
                key = (chapter, verse)
                if key not in indices:
                    raise SystemExit(
                        f"{pdf_path.name}: mid-line regression verse missing: {key}"
                    )
                label = labels[indices[key]]
                guide = guide_by_key[key]
                line_index = _nearest_line_index(
                    lines_by_page[guide["page"]], guide["baseline"], BASELINE_TOLERANCE
                )
                if line_index is None:
                    raise SystemExit(
                        f"{pdf_path.name}: no body line for mid-line verse {chapter}:{verse}"
                    )
                left = _line_left(lines_by_page[guide["page"]][line_index])
                if left is None or guide["x"] <= left + LINE_START_TOLERANCE:
                    raise SystemExit(
                        f"{pdf_path.name}: expected {chapter}:{verse} to start "
                        f"partway through a line (page {label['page']})"
                    )

    if book_code in SAME_BASELINE_CASES:
        indices = {key: idx for idx, key in enumerate(expected)}
        for chapter, groups in SAME_BASELINE_CASES[book_code].items():
            for verses in groups:
                keys = [(chapter, verse) for verse in verses]
                missing = [key for key in keys if key not in indices]
                if missing:
                    raise SystemExit(
                        f"{pdf_path.name}: same-baseline regression verses missing: {missing}"
                    )
                group = [labels[indices[key]] for key in keys]
                if max(label["baseline"] for label in group) - min(
                    label["baseline"] for label in group
                ) > BASELINE_TOLERANCE:
                    refs = ", ".join(f"{ch}:{v}" for ch, v in keys)
                    raise SystemExit(
                        f"{pdf_path.name}: expected {refs} to share a margin baseline"
                    )
                for left, right in zip(group, group[1:]):
                    if left["x1"] + MIN_LABEL_GAP > right["x0"]:
                        raise SystemExit(
                            f"{pdf_path.name}: expected {chapter}:{verses} to read "
                            f"side by side in the margin"
                        )


def verify_verse_labels(
    pdf_path: Path,
    expected: list[tuple[int, int]],
    inline_keys: set[tuple[int, int]],
    first_words: dict[tuple[int, int], str] | None = None,
    book_code: str | None = None,
) -> dict:
    """Verify the hybrid margin/inline verse labels for one book.

    Every expected verse must have exactly one visible label: a margin label
    beside a line that begins with that verse, or an inline raised number at a
    mid-line verse start.  Labels must not overlap and all regression fixtures
    must be present and correctly associated.
    """
    margin = read_margin_labels(pdf_path)
    inline = read_inline_labels(pdf_path)
    lines_by_page = {
        page_no: lines
        for page_no, _, _, lines in _scan_pages(pdf_path)
    }
    all_labels = []
    for label in margin + inline:
        lines = lines_by_page.get(label["page"], [])
        if label["kind"] == "inline":
            target_baseline = label["baseline"] + INLINE_RAISE
            tol = INLINE_BASELINE_TOLERANCE
        else:
            target_baseline = label["baseline"]
            tol = BASELINE_TOLERANCE
        line = _nearest_line(lines, target_baseline, tol)
        if line is None:
            raise SystemExit(
                f"{pdf_path.name}: no body line for {label['kind']} label "
                f"{label['number']} on page {label['page']}"
            )
        label = dict(label)
        label["line_baseline"] = line["baseline"]
        all_labels.append(label)
    all_labels.sort(key=lambda l: (l["page"], l["line_baseline"], l["x0"]))
    if len(all_labels) != len(expected):
        raise SystemExit(
            f"{pdf_path.name}: found {len(all_labels)} verse labels, "
            f"expected {len(expected)}"
        )
    for idx, (label, (chapter, verse)) in enumerate(zip(all_labels, expected)):
        if label["number"] != verse:
            raise SystemExit(
                f"{pdf_path.name}: verse label {idx} is {label['number']}, "
                f"expected {verse}"
            )
        key = (chapter, verse)
        want_inline = key in inline_keys
        if (label["kind"] == "inline") != want_inline:
            raise SystemExit(
                f"{pdf_path.name}: label {chapter}:{verse} is {label['kind']}, "
                f"expected {'inline' if want_inline else 'margin'}"
            )
        lines = lines_by_page[label["page"]]
        target_baseline = (
            label["baseline"] + INLINE_RAISE if want_inline else label["baseline"]
        )
        line = _nearest_line(
            lines,
            target_baseline,
            INLINE_BASELINE_TOLERANCE if want_inline else BASELINE_TOLERANCE,
        )
        if line is None:
            raise SystemExit(
                f"{pdf_path.name}: missing body line for {chapter}:{verse}"
            )
        left = _line_left(line)
        if left is None:
            raise SystemExit(
                f"{pdf_path.name}: empty body line for {chapter}:{verse}"
            )
        word = (first_words or {}).get(key)
        if want_inline:
            if label["x1"] <= left + LINE_START_TOLERANCE:
                raise SystemExit(
                    f"{pdf_path.name}: inline label {chapter}:{verse} is not "
                    f"at a mid-line start (page {label['page']})"
                )
            if word is not None:
                got = _first_token(_line_text_after(line, label["x1"]))
                if not _tokens_match(got, word.casefold()):
                    raise SystemExit(
                        f"{pdf_path.name}: inline label {chapter}:{verse} is not "
                        f"beside its first word {word!r} (page {label['page']})"
                    )
        else:
            if word is not None:
                got = _first_token(_line_text(line))
                if not _tokens_match(got, word.casefold()):
                    raise SystemExit(
                        f"{pdf_path.name}: margin label {chapter}:{verse} sits "
                        f"beside {got!r}, not its first word {word!r} "
                        f"(page {label['page']})"
                    )
    # No two margin labels may share a baseline, and no labels may overlap.
    by_page_line: dict[tuple[int, float], list[dict]] = {}
    for label in all_labels:
        line_key = None
        for existing in by_page_line:
            if existing[0] == label["page"] and abs(existing[1] - label["line_baseline"]) < 0.8:
                line_key = existing
                break
        if line_key is None:
            line_key = (label["page"], label["line_baseline"])
        by_page_line.setdefault(line_key, []).append(label)
    for (page, _), group in by_page_line.items():
        margins = [lab for lab in group if lab["kind"] == "margin"]
        if len(margins) > 1:
            raise SystemExit(
                f"{pdf_path.name}: multiple margin labels on one line on page {page}: "
                + ", ".join(str(lab["number"]) for lab in margins)
            )
        group.sort(key=lambda lab: lab["x0"])
        for left, right in zip(group, group[1:]):
            if left["x1"] + MIN_LABEL_GAP > right["x0"]:
                raise SystemExit(
                    f"{pdf_path.name}: overlapping verse labels "
                    f"{left['number']} and {right['number']} on page {page}"
                )
    if book_code and book_code in REGRESSION_CASES:
        expected_set = set(expected)
        for chapter, verses in REGRESSION_CASES[book_code].items():
            for verse in verses:
                key = (chapter, verse)
                if key not in expected_set:
                    raise SystemExit(
                        f"{pdf_path.name}: regression verse {chapter}:{verse} missing"
                    )
                found = [
                    lab for lab, (ch, v) in zip(all_labels, expected)
                    if (ch, v) == key
                ]
                if len(found) != 1:
                    raise SystemExit(
                        f"{pdf_path.name}: regression verse {chapter}:{verse} "
                        f"has {len(found)} labels"
                    )
    return {
        "margin": sum(1 for l in all_labels if l["kind"] == "margin"),
        "inline": sum(1 for l in all_labels if l["kind"] == "inline"),
    }
