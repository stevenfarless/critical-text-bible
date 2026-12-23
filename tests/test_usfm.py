"""Focused tests for USFM inline-marker parsing and the BSB corpus."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from usfm import UsfmError, parse_inlines, parse_usfm  # noqa: E402


def make_usfm(body: str) -> Path:
    tmp = tempfile.NamedTemporaryFile(
        "w", suffix=".usfm", delete=False, encoding="utf-8"
    )
    tmp.write(
        "\\id TST\n"
        "\\h Test\n"
        "\\mt1 Test\n"
        "\\c 1\n"
        "\\p " + body + "\n"
    )
    tmp.close()
    return Path(tmp.name)


class InlineMarkerTests(unittest.TestCase):
    def tearDown(self):
        for path in getattr(self, "_paths", []):
            path.unlink(missing_ok=True)

    def write(self, body: str) -> Path:
        path = make_usfm(body)
        self._paths = getattr(self, "_paths", []) + [path]
        return path

    def test_supported_markers_parse(self):
        path = self.write(
            "\\v 1 In the \\add beginning\\add* \\wj God\\wj* created "
            "\\w heaven|heaven\\w* and earth.\\f + \\fr 1:1 \\ft A note "
            "with \\fqa an alternate reading\\fqa* and more.\\f*"
        )
        book = parse_usfm(path)
        para = next(e for e in book["events"] if e["type"] == "para")
        kinds = [t["type"] for t in para["inlines"]]
        self.assertIn("verse", kinds)
        self.assertIn("add", kinds)
        self.assertIn("wj", kinds)
        self.assertIn("footnote", kinds)

    def test_unknown_opening_marker_raises_with_context(self):
        path = self.write("\\v 2 Text \\zz marked\\zz* more.")
        with self.assertRaises(UsfmError) as caught:
            parse_usfm(path)
        msg = str(caught.exception)
        self.assertIn(path.name, msg)
        self.assertIn(":5", msg)
        self.assertIn("verse 2", msg)
        self.assertIn("\\zz", msg)
        self.assertIn("unsupported inline marker", msg)

    def test_unknown_closing_marker_raises(self):
        path = self.write("\\v 3 Text \\zz* more.")
        with self.assertRaises(UsfmError) as caught:
            parse_usfm(path)
        msg = str(caught.exception)
        self.assertIn("unsupported closing marker \\zz*", msg)
        self.assertIn(path.name, msg)

    def test_unmatched_known_closing_marker_raises(self):
        path = self.write("\\v 4 Text \\add* more.")
        with self.assertRaises(UsfmError) as caught:
            parse_usfm(path)
        msg = str(caught.exception)
        self.assertIn("unmatched closing marker \\add*", msg)
        self.assertIn("verse 4", msg)

    def test_missing_closing_marker_raises(self):
        with self.assertRaises(UsfmError) as caught:
            parse_inlines("Text \\add without end")
        self.assertIn("missing closing marker \\add*", str(caught.exception))

    def test_explicit_ignored_marker_keeps_text(self):
        path = self.write("\\v 5 Text \\zz kept text\\zz* more.")
        book = parse_usfm(path, ignored_inline_markers={"zz"})
        para = next(e for e in book["events"] if e["type"] == "para")
        text = "".join(
            t.get("text", "")
            for t in para["inlines"]
            if t["type"] == "text"
        )
        self.assertIn("kept text", text)
        self.assertNotIn("zz", text)

    def test_all_bsb_new_testament_files_parse(self):
        files = sorted((ROOT / "usfm" / "nt" / "bsb").glob("*.usfm"))
        self.assertEqual(len(files), 27)
        for path in files:
            with self.subTest(file=path.name):
                book = parse_usfm(path)
                self.assertTrue(book["title"])
                self.assertTrue(any(e["type"] == "para" for e in book["events"]))


if __name__ == "__main__":
    unittest.main()
