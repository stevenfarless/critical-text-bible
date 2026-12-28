"""Focused tests for The Psalms in Thee and Thou prerelease."""
from __future__ import annotations

import csv
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import archaic  # noqa: E402
from usfm import parse_usfm  # noqa: E402

SOURCE = ROOT / "usfm" / "PSA.usfm"
OUTPUT = ROOT / "archaic" / "psalms" / "PSA-archaic.usfm"
DECISIONS = ROOT / "archaic" / "psalms" / "decisions.tsv"
LOG = ROOT / "archaic" / "psalms" / "conversion-log.tsv"

BODY_RE = re.compile(r"^\\([a-z0-9]+)\b")
FOOTNOTE_RE = re.compile(r"\\f(?:\s|\+).*?\\f\*")
MARKER_RE = re.compile(r"\\[a-z0-9]+\*?")
CAP_PRONOUN_RE = re.compile(r"\b(You|Your|Yours|Yourself)\b")
ARCHAIC_RE = re.compile(r"\b(Thou|Thee|Thy|Thine|Thyself)\b")


def strip_notes(line: str) -> str:
    return FOOTNOTE_RE.sub("", line)


def index_lines(lines: list[str]) -> list[dict]:
    rows = []
    chapter = verse = 0
    for raw in lines:
        cm = re.match(r"\\c\s+(\d+)\b", raw)
        if cm:
            chapter = int(cm.group(1))
            verse = 0
        vm = re.search(r"\\v\s+(\d+)\b", raw)
        if vm:
            verse = int(vm.group(1))
        mm = BODY_RE.match(raw)
        marker = mm.group(1) if mm else ""
        rows.append({
            "marker": marker, "chapter": chapter, "verse": verse, "raw": raw,
        })
    return rows


def verse_text(rows: list[dict], chapter: int, verse: int) -> str:
    return " ".join(
        strip_notes(r["raw"]) for r in rows
        if r["chapter"] == chapter and r["verse"] == verse
        and r["marker"] in archaic.BODY_MARKERS
    )


def chapter_text(rows: list[dict], chapter: int) -> str:
    return "\n".join(
        strip_notes(r["raw"]) for r in rows
        if r["chapter"] == chapter and r["marker"] in archaic.BODY_MARKERS
    )


class ArchaicPsalmsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = SOURCE.read_text(encoding="utf-8").splitlines()
        cls.out = OUTPUT.read_text(encoding="utf-8").splitlines()
        cls.src_rows = index_lines(cls.src)
        cls.out_rows = index_lines(cls.out)
        cls.decisions = archaic.load_decisions(DECISIONS)
        with LOG.open(encoding="utf-8", newline="") as fh:
            cls.log = list(csv.DictReader(fh, delimiter="\t"))
        _, candidates = archaic.scan_source()
        cls.candidates = candidates

    def test_decisions_cover_every_candidate(self):
        self.assertEqual(len(self.candidates), 1498)
        self.assertEqual(len(self.decisions), 1498)
        self.assertEqual(
            {c.id for c in self.candidates}, set(self.decisions)
        )
        counts = Counter(row["action"] for row in self.decisions.values())
        self.assertEqual(counts, {"convert": 1475, "keep": 19, "review": 4})
        addressees = Counter(row["addressee"] for row in self.decisions.values())
        self.assertEqual(addressees["human"], 19)
        self.assertEqual(addressees["uncertain"], 4)
        self.assertEqual(addressees["Christ"], 16)

    def test_conversion_log_matches_decisions(self):
        counts = Counter(
            (r["action"], r["kind"]) for r in self.log
        )
        self.assertEqual(counts[("convert", "pronoun")], 1475)
        self.assertEqual(counts[("convert", "verb")], 469)
        self.assertEqual(counts[("review", "pronoun")], 4)
        converted_ids = {
            cid for cid, row in self.decisions.items()
            if row["action"] == "convert"
        }
        logged_convert = {
            r["id"] for r in self.log
            if r["action"] == "convert" and r["kind"] == "pronoun"
        }
        self.assertEqual(logged_convert, converted_ids)
        review_refs = {r["ref"] for r in self.log if r["action"] == "review"}
        self.assertEqual(review_refs, {"45:6", "45:7", "87:7"})
        extra_ids = [r["id"] for r in self.log if " verb#" in r["id"]]
        self.assertEqual(len(extra_ids), 21)
        self.assertEqual(len(set(extra_ids)), 21)
        for row in self.log:
            if row["action"] == "review":
                self.assertEqual(row["from"], row["to"])
            else:
                self.assertNotEqual(row["from"], row["to"])

    def test_decision_file_matches_current_rules(self):
        for c in self.candidates:
            row = self.decisions[c.id]
            self.assertEqual(row["token"], c.token, c.id)
            self.assertEqual(row["role"], c.role, c.id)
            self.assertEqual(row["addressee"], c.addressee, c.id)
            self.assertEqual(row["action"], c.action, c.id)
            self.assertEqual(row["reason"], c.reason, c.id)

    def test_psalm_23_expected_text(self):
        text = chapter_text(self.out_rows, 23)
        for line in [
            "The LORD is my shepherd;",
            "for Thou art with me;",
            "Thy rod and Thy staff, they comfort me.",
            "Thou preparest a table before me",
            "Thou anointest my head with oil;",
            "and I will dwell in the house of the LORD",
        ]:
            self.assertIn(line, text)
        self.assertIsNone(CAP_PRONOUN_RE.search(text))
        self.assertIn("He makes me lie down in green pastures;", text)

    def test_psalm_51_expected_text(self):
        text = chapter_text(self.out_rows, 51)
        for line in [
            "according to Thy loving devotion;",
            "Against Thee, Thee only, have I sinned",
            "and done what is evil in Thy sight,",
            "so that Thou mayest be proved right when Thou speakest",
            "and blameless when Thou judgest.",
            "let the bones Thou hast crushed rejoice.",
            "For Thou dost not delight in sacrifice, or I would bring it;",
            "O God, Thou wilt not despise.",
            "and sinners will return to Thee.",
            "and my mouth will declare Thy praise.",
        ]:
            self.assertIn(line, text)
        self.assertIsNone(CAP_PRONOUN_RE.search(text))

    def test_human_and_review_verses_stay_modern(self):
        refs = set(archaic.HUMAN_VERSES) | set(archaic.REVIEW_VERSES)
        src_by_ref: dict[tuple[int, int], list[str]] = {}
        for row in self.src_rows:
            key = (row["chapter"], row["verse"])
            if key in refs and row["marker"] in archaic.BODY_MARKERS:
                src_by_ref.setdefault(key, []).append(row["raw"])
        for key in refs:
            self.assertIn(key, src_by_ref)
            self.assertEqual(verse_text(self.out_rows, *key),
                             strip_notes(" ".join(src_by_ref[key])))
        self.assertIn("in You.", verse_text(self.out_rows, 87, 7))
        self.assertIn("Your throne, O God,", verse_text(self.out_rows, 45, 6))

    def test_christ_address_converts(self):
        ch2 = chapter_text(self.out_rows, 2)
        self.assertIn("Thou \\add art\\add* My Son;", ch2)
        self.assertIn("Thou wilt break them", ch2)
        ch110 = chapter_text(self.out_rows, 110)
        for line in [
            "until I make Thine enemies",
            "a footstool for Thy feet.”",
            "Rule in the midst of Thine enemies.”",
            "“Thou art a priest forever",
            "The Lord is at Thy right hand;",
        ]:
            self.assertIn(line, ch110)

    def test_reviewed_conversion_fixes(self):
        checks = {
            (21, 2): ["and hast not withheld the request of his lips."],
            (25, 3): ["Surely none who wait for Thee will be put to shame;"],
            (30, 1): ["and hast not allowed my foes"],
            (44, 7): [
                "For Thou savest us from our enemies;",
                "Thou puttest those who hate us to shame.",
            ],
            (44, 24): [
                "Why dost Thou hide Thy face",
                "and forget our affliction and oppression?",
            ],
            (44, 2): [
                "With Thy hand Thou drovest out the nations",
                "and plantedst \\add our fathers\\add* there;",
                "and didst cast them out.",
            ],
            (69, 9): ["and the insults of those who insult Thee have fallen on me."],
            (74, 2): ["and redeemedst as the tribe of Thine inheritance —"],
            (77, 14): ["Thou art the God who works wonders;"],
            (80, 5): ["and madest them drink the full measure of \\add their\\add* tears."],
            (82, 8): ["for all the nations are Thine inheritance."],
            (83, 18): ["art Most High over all the earth."],
            (89, 43): ["and hast not sustained him in battle."],
            (118, 25): ["We beseech Thee, O LORD, cause us to prosper!"],
            (130, 3): ["If Thou, O LORD, keptest track of iniquities,"],
            (145, 16): ["and satisfiest the desire of every living thing."],
        }
        for (chapter, verse), phrases in checks.items():
            text = verse_text(self.out_rows, chapter, verse)
            for phrase in phrases:
                with self.subTest(ref=f"{chapter}:{verse}", phrase=phrase):
                    self.assertIn(phrase, text)

    def test_markers_footnotes_and_nonbody_lines_preserved(self):
        self.assertEqual(len(self.src), len(self.out))
        self.assertEqual(
            [r["marker"] for r in self.src_rows],
            [r["marker"] for r in self.out_rows],
        )
        changed = 0
        for srow, orow in zip(self.src_rows, self.out_rows):
            raw_s, raw_o = srow["raw"], orow["raw"]
            self.assertEqual(
                MARKER_RE.findall(raw_s), MARKER_RE.findall(raw_o),
                f"markers differ at {srow['chapter']}:{srow['verse']}",
            )
            self.assertEqual(
                FOOTNOTE_RE.findall(raw_s), FOOTNOTE_RE.findall(raw_o),
                f"footnotes differ at {srow['chapter']}:{srow['verse']}",
            )
            if srow["marker"] not in archaic.BODY_MARKERS:
                self.assertEqual(raw_s, raw_o)
                self.assertIsNone(ARCHAIC_RE.search(raw_s))
            else:
                if raw_s != raw_o:
                    changed += 1
        self.assertEqual(changed, 1359)
        self.assertEqual(sum(1 for r in self.src_rows if r["marker"] == "c"), 150)
        changed_chapters = set()
        for srow, orow in zip(self.src_rows, self.out_rows):
            if (srow["raw"] != orow["raw"]
                    and srow["marker"] in archaic.BODY_MARKERS):
                changed_chapters.add(srow["chapter"])
        self.assertEqual(len(changed_chapters), 102)
        self.assertEqual(150 - len(changed_chapters), 48)

    def test_output_parses(self):
        src_book = parse_usfm(SOURCE)
        out_book = parse_usfm(OUTPUT)
        self.assertEqual(len(src_book["events"]), len(out_book["events"]))
        self.assertEqual(src_book["title"], "Psalm")
        self.assertEqual(out_book["title"], "Psalm")
        self.assertEqual(len(out_book["events"]), 7211)

    def test_only_approved_capital_pronouns_remain_in_body(self):
        expected = {
            (14, 6), (22, 23), (45, 2), (45, 5), (45, 6), (45, 7), (45, 16),
            (50, 19), (50, 20), (50, 21), (52, 2), (52, 3), (52, 4),
            (69, 32), (81, 7), (82, 6), (87, 7), (91, 5), (91, 8), (91, 13),
            (115, 11), (128, 3),
        }
        found = []
        for row in self.out_rows:
            if row["marker"] not in archaic.BODY_MARKERS:
                continue
            for word in CAP_PRONOUN_RE.findall(strip_notes(row["raw"])):
                found.append((row["chapter"], row["verse"], word))
        self.assertEqual(len(found), 23)
        self.assertEqual({(c, v) for c, v, _ in found}, expected)


if __name__ == "__main__":
    unittest.main()
