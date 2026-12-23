"""Read and check the red margin verse labels in the generated proofs."""
from __future__ import annotations

from pathlib import Path

import fitz

RED = (0.65, 0.1, 0.18)
LABEL_SIZE = 7.0
BASELINE_TOLERANCE = 0.6
MIN_LABEL_GAP = 1.0


def read_margin_labels(pdf_path: Path) -> list[dict]:
    """Read red 7 pt margin verse labels, including any placed off page."""
    labels: list[dict] = []
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, start=1):
            width = page.rect.width
            for span in page.get_texttrace():
                text = "".join(chr(c[0]) for c in span["chars"]).strip()
                color = tuple(round(c, 2) for c in span["color"])
                if not text or color != RED:
                    continue
                if abs(span["size"] - LABEL_SIZE) > 0.1:
                    continue
                if not text.isdigit():
                    raise SystemExit(f"Unexpected red 7 pt label {text!r} on page {page_no}")
                x0, x1 = span["bbox"][0], span["bbox"][2]
                if x0 < 2 or x1 > width - 2:
                    raise SystemExit(
                        f"{pdf_path.name}: margin label {text!r} is off the page on page {page_no}"
                    )
                labels.append({
                    "page": page_no,
                    "y": span["bbox"][1],
                    "x0": x0,
                    "x1": x1,
                    "number": int(text),
                })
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


def find_verse_label_nudges(
    pdf_path: Path, expected: list[tuple[int, int]]
) -> dict[tuple[int, int], int]:
    """Find verse labels sharing a baseline and return their left-shift slots."""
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


def verify_margin_labels(pdf_path: Path, expected: list[tuple[int, int]]) -> None:
    """Fail the build if a margin label is missing, off page, or overlaps."""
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
