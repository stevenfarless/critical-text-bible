"""Read and check the red verse labels in the generated proofs."""
from __future__ import annotations

import re
from pathlib import Path

import fitz

RED = (0.65, 0.1, 0.18)
WHITE = (1.0, 1.0, 1.0)
LABEL_SIZE = 7.0
INLINE_LABEL_SIZE = 5.7
GUIDE_SIZE = 1.0
BASELINE_TOLERANCE = 0.6
MIN_LABEL_GAP = 1.0
LINE_START_TOLERANCE = 2.0
INLINE_BASELINE_TOLERANCE = 4.0
INLINE_RAISE = 2.3  # pt above the body baseline; matches vn-inline()

# Explicit regression cases from issue #1 (with the corrected references):
# book code -> chapter -> verse numbers that must stay separately legible and
# correctly associated with their own verse text.
REGRESSION_CASES = {
    "MAT": {3: (5, 6)},
    "LUK": {23: (20, 21)},
    "JHN": {7: (43, 44, 47, 48), 8: (30, 31)},
    "ACT": {8: (36, 37), 15: (34, 35), 24: (6, 7, 8)},
    "ROM": {16: (23, 24)},
}

# These verse starts are expected to share one printed baseline while keeping
# both numbers in the margin.  In particular, Mark 15:43 begins on the same
# line where 15:42 ends; its number belongs beside 42 in the margin.
SAME_BASELINE_CASES = {
    "MRK": {15: ((42, 43),)},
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
                    "baseline": _baseline(span),
                    "x0": x0,
                    "x1": x1,
                    "number": int(text),
                    "kind": "margin",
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


def _read_guides(pdf_path: Path) -> list[dict]:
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
        is_inline = (
            color == RED and abs(size - INLINE_LABEL_SIZE) <= 0.1 and text.isdigit()
        )
        is_guide = color == WHITE and abs(size - GUIDE_SIZE) <= 0.1 and text == "."
        if is_margin or is_inline or is_guide:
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
    guides = _read_guides(pdf_path)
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
    """Find margin verse labels sharing a baseline and return left-shift slots."""
    labels = _checked_labels(pdf_path, expected)
    nudges: dict[tuple[int, int], int] = {}
    for group in _baseline_groups(labels):
        if len(group) < 2:
            continue
        group.sort()  # document order: earlier verse first
        last = len(group) - 1
        for pos, idx in enumerate(group):
            count = last - pos
            if count:
                nudges[expected[idx]] = count
    return nudges


def verify_margin_labels(
    pdf_path: Path,
    expected: list[tuple[int, int]],
    book_code: str | None = None,
) -> None:
    """Fail if a margin label is missing, off page, overlaps, or breaks a fixture."""
    labels = _checked_labels(pdf_path, expected)
    for group in _baseline_groups(labels):
        if len(group) < 2:
            continue
        group.sort()
        for a, b in zip(group, group[1:]):
            left, right = labels[a], labels[b]
            if left["x1"] + MIN_LABEL_GAP > right["x0"]:
                raise SystemExit(
                    f"{pdf_path.name}: overlapping verse labels "
                    f"{left['number']} and {right['number']} on page {left['page']}"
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
