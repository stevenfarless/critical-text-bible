"""Focused tests for the margin/inline verse-label audit."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from margin_audit import (  # noqa: E402
    INLINE_LABEL_SIZE,
    INLINE_RAISE,
    LABEL_SIZE,
    RED,
    _tokens_match,
    verify_verse_labels,
)


def make_pdf(draw) -> Path:
    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    tmp.close()
    path = Path(tmp.name)
    doc = fitz.open()
    page = doc.new_page(width=140 * 72 / 25.4, height=216 * 72 / 25.4)
    draw(page)
    doc.save(path)
    doc.close()
    return path


def insert_label(page, x, baseline, text, size):
    page.insert_text(
        fitz.Point(x, baseline),
        text,
        fontname="helv",
        fontsize=size,
        color=RED,
    )


class LabelAuditTests(unittest.TestCase):
    def tearDown(self):
        for path in getattr(self, "_paths", []):
            path.unlink(missing_ok=True)

    def track(self, paths) -> list[Path]:
        self._paths = getattr(self, "_paths", []) + list(paths)
        return paths

    def test_tokens_match_handles_hyphenated_first_word(self):
        self.assertTrue(_tokens_match("look", "looking"))
        self.assertTrue(_tokens_match("re", "rejoice"))
        self.assertFalse(_tokens_match("quartus", "may"))

    def test_margin_label_beside_previous_line_fails(self):
        path = self.track([make_pdf(lambda page: (
            page.insert_text(fitz.Point(54, 200), "previous verse ends here",
                             fontname="helv", fontsize=10, color=(0, 0, 0)),
            page.insert_text(fitz.Point(54, 213), "New verse starts here",
                             fontname="helv", fontsize=10, color=(0, 0, 0)),
            insert_label(page, 43, 200, "2", LABEL_SIZE),
        ))])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_verse_labels(
                path,
                expected=[(1, 2)],
                inline_keys=set(),
                first_words={(1, 2): "new"},
            )
        self.assertIn("sits beside", str(caught.exception))

    def test_overlapping_margin_labels_fail(self):
        path = self.track([make_pdf(lambda page: (
            page.insert_text(fitz.Point(54, 200), "New verse starts here",
                             fontname="helv", fontsize=10, color=(0, 0, 0)),
            insert_label(page, 42, 200, "2", LABEL_SIZE),
            insert_label(page, 42, 200, "3", LABEL_SIZE),
        ))])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_verse_labels(
                path,
                expected=[(1, 2), (1, 3)],
                inline_keys=set(),
                first_words={(1, 2): "new", (1, 3): "new"},
            )
        self.assertIn("multiple margin labels", str(caught.exception))

    def test_inline_label_at_midline_verse_start_passes(self):
        label = "2"
        width = fitz.get_text_length(label, fontname="helv", fontsize=INLINE_LABEL_SIZE)
        x_new = 150.0
        x_label = x_new - width - 0.2

        def draw(page):
            page.insert_text(fitz.Point(54, 200), "Previous text ends.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            page.insert_text(fitz.Point(x_new, 200), "New verse starts here",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, x_label, 200 - INLINE_RAISE, label, INLINE_LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        stats = verify_verse_labels(
            path,
            expected=[(1, 2)],
            inline_keys={(1, 2)},
            first_words={(1, 2): "new"},
        )
        self.assertEqual(stats, {"margin": 0, "inline": 1})


if __name__ == "__main__":
    unittest.main()
