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
    find_verse_label_nudges,
    verify_margin_labels,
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

    def test_same_baseline_margin_labels_side_by_side_pass(self):
        def draw(page):
            page.insert_text(fitz.Point(54, 200),
                             "Rejoice at all times. Pray without ceasing.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 26, 200, "16", LABEL_SIZE)
            insert_label(page, 40, 200, "17", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        verify_margin_labels(
            path,
            expected=[(5, 16), (5, 17)],
            first_words={(5, 16): "rejoice", (5, 17): "pray"},
        )

    def test_midline_margin_label_beside_its_word_passes(self):
        def draw(page):
            page.insert_text(fitz.Point(54, 200),
                             "Previous verse ends. New verse starts here.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 40, 200, "2", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        verify_margin_labels(
            path,
            expected=[(1, 2)],
            first_words={(1, 2): "new"},
        )

    def test_margin_label_on_previous_line_fails(self):
        def draw(page):
            page.insert_text(fitz.Point(54, 200), "Previous verse ends here.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            page.insert_text(fitz.Point(54, 213), "New verse starts here.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 40, 200, "2", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_margin_labels(
                path,
                expected=[(1, 2)],
                first_words={(1, 2): "new"},
            )
        self.assertIn("without its first word", str(caught.exception))

    def test_margin_label_wrong_guide_baseline_fails(self):
        def draw(page):
            page.insert_text(fitz.Point(54, 200), "New verse starts here.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 40, 200, "2", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_margin_labels(
                path,
                expected=[(1, 2)],
                first_words={(1, 2): "new"},
                guides=[{"page": 1, "x": 54, "baseline": 213}],
            )
        self.assertIn("does not match verse start", str(caught.exception))

    def test_overlapping_same_baseline_margin_labels_fail(self):
        def draw(page):
            page.insert_text(fitz.Point(54, 200),
                             "Rejoice at all times. Pray without ceasing.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 32, 200, "16", LABEL_SIZE)
            insert_label(page, 40, 200, "17", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_margin_labels(
                path,
                expected=[(5, 16), (5, 17)],
                first_words={(5, 16): "rejoice", (5, 17): "pray"},
            )
        self.assertIn("overlapping verse labels", str(caught.exception))

    def test_chapter_number_sharing_baseline_nudges_chapter_left(self):
        def draw(page):
            page.insert_text(fitz.Point(37, 200), "7",
                             fontname="helv", fontsize=16, color=RED)
            insert_label(page, 42, 200, "2", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        self.assertEqual(
            find_verse_label_nudges(path, [(7, 2)]),
            {(7, 1): 1},
        )

    def test_chapter_number_overlapping_label_fails(self):
        def draw(page):
            page.insert_text(fitz.Point(37, 200), "7",
                             fontname="helv", fontsize=16, color=RED)
            insert_label(page, 42, 200, "2", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_margin_labels(path, expected=[(7, 2)])
        self.assertIn("chapter 7 number overlaps", str(caught.exception))

    def test_chapter_number_left_of_shared_label_passes(self):
        def draw(page):
            page.insert_text(fitz.Point(20, 200), "7",
                             fontname="helv", fontsize=16, color=RED)
            page.insert_text(fitz.Point(54, 200),
                             "Do not judge. For with the same measure.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 40, 200, "2", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        verify_margin_labels(
            path,
            expected=[(7, 2)],
            book_code="MAT",
            first_words={(7, 2): "for"},
        )

    def test_three_same_baseline_labels_get_two_slot_nudges(self):
        def draw(page):
            insert_label(page, 22, 200, "16", LABEL_SIZE)
            insert_label(page, 32, 200, "17", LABEL_SIZE)
            insert_label(page, 42, 200, "18", LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        self.assertEqual(
            find_verse_label_nudges(path, [(5, 16), (5, 17), (5, 18)]),
            {(5, 16): 2, (5, 17): 1},
        )

    def test_inline_label_fails_margin_only_build(self):
        def draw(page):
            page.insert_text(fitz.Point(54, 200),
                             "Previous verse ends. New verse starts here.",
                             fontname="helv", fontsize=10, color=(0, 0, 0))
            insert_label(page, 180, 200 - INLINE_RAISE, "2", INLINE_LABEL_SIZE)

        path = self.track([make_pdf(draw)])[0]
        with self.assertRaises(SystemExit) as caught:
            verify_margin_labels(path, expected=[(1, 2)])
        self.assertIn("inline verse label", str(caught.exception))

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
