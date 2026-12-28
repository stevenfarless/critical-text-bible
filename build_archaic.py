#!/usr/bin/env python3
"""Build the prerelease PDF of The Psalms in Thee and Thou.

    python3 build_archaic.py

Inputs: archaic/psalms/PSA-archaic.usfm, fonts/, src/treveris.typ
Output: the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf (also copied to docs/ for GitHub Pages)
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from generate import generate_content, typst_str  # noqa: E402
from usfm import parse_usfm  # noqa: E402

TYPST = ROOT / "bin" / "typst"
FONTS = ROOT / "fonts"
VERSION = "0.1.0-alpha.1"
TITLE = "The Psalms in Thee and Thou"
SOURCE = ROOT / "archaic" / "psalms" / "PSA-archaic.usfm"
OUTPUT = ROOT / f"the-psalms-in-thee-and-thou-v{VERSION}.pdf"
PDF_TITLE = f"{TITLE} — Prerelease v{VERSION}"
DOCS = ROOT / "docs"


def front_matter() -> str:
    lines: list[str] = [
        "#v(42mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 15pt, fill: red, weight: "medium", tracking: 0.3pt, smallcaps("The Psalms in Thee and Thou")))',
        "  v(3mm)",
        '  align(center, text(font: font-head, size: 11.5pt, fill: ink, style: "italic")[A stylistic edition of the Psalms in traditional English])',
        "  v(2.5mm)",
        '  align(center, text(font: font-head, size: 9pt, fill: caption-gray)[from the Berean Standard Bible])',
        "  v(26mm)",
        '  align(center, text(font: font-head, size: 10pt, fill: red, weight: "medium", tracking: 0.5pt, smallcaps("Prerelease")))',
        "  v(2mm)",
        f'  align(center, text(font: font-head, size: 9.5pt, fill: ink)[Version v{VERSION}, December 2026])',
        "  v(24mm)",
        '  align(center, text(font: font-head, size: 8.5pt, fill: caption-gray)[Psalms only. Thee and thou are used when the Psalms address God or Christ.])',
        "})",
        "#pagebreak()",
        "#metadata((about: true))",
        "#v(7mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 15pt, fill: red, weight: "medium", tracking: 0.5pt, smallcaps("About This Edition")))',
        "})",
        "#v(5mm)",
    ]

    def heading(text: str, top: float = 2.8) -> None:
        if top:
            lines.append(f"#v({top}mm)")
        lines.extend([
            "#block(above: 0pt, below: 0pt, width: 100%, {",
            "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
            f'  text(font: font-head, size: 10.5pt, fill: red, weight: "medium", smallcaps("{text}"))',
            "})",
            "#v(2.2mm)",
        ])

    def para(text: str, gap: float = 0, italic_gray: bool = False) -> None:
        if gap:
            lines.append(f"#v({gap}mm)")
        lines.extend([
            "#block(above: 0pt, below: 0pt, width: 100%, {",
            "  set par(justify: true, leading: 6.5pt, spacing: 0pt, first-line-indent: 0pt)",
        ])
        if italic_gray:
            lines.append('  set text(size: 9pt, fill: caption-gray, style: "italic")')
        lines.extend([
            f"  [{text}]",
            "})",
        ])

    para(
        "This prerelease sets the 150 Psalms of the public-domain Berean Standard Bible (BSB) in traditional second-person singular English. It is a stylistic adaptation of the BSB Psalms, not a new translation from Hebrew and not the official BSB. In keeping with the BSB publishers’ request, the Berean name is used only to credit the source text, not as the name of this edition."
    )
    para(
        "Thee and thou appear only in the Psalms. This prerelease does not cover the New Testament. Quotations of the Psalms in the New Testament keep the modern BSB wording. Headings, superscriptions, footnotes, and cross-references keep the modern BSB wording too.",
        gap=3.2,
    )

    heading("The rule")
    para(
        "Thee and thou are used only in designated poetic passages that directly address God or Christ. The conversion applies to second-person pronouns and their matching verbs: You becomes Thou or Thee; Your becomes Thy or Thine; Yours becomes Thine; Yourself becomes Thyself. Divine pronouns take a capital letter, as in the BSB; verbs stay lowercase."
    )
    para(
        "Modern forms stay when the addressee is a human, when the speaker addresses himself, when the addressee is personified, or when the addressee is uncertain. Of 1,498 capitalised second-person pronouns in the Psalm body, 1,475 are converted. Nineteen pronouns in human-addressed verses stay modern. Four pronouns in three debated verses stay modern and are logged as REVIEW items. In all, 469 verbs are converted. The other 48 Psalms have no approved conversion in the body and keep the BSB wording.",
        gap=2.6,
    )

    heading("REVIEW items and limits")
    para(
        "Psalm 45:6–7: the royal addressee may be God, Christ, or the human king. The pronouns stay modern and are marked REVIEW in the decision table and log."
    )
    para(
        "Psalm 87:7: the addressee may be personified Zion or God. The pronoun stays modern and is marked REVIEW.",
        gap=2.2,
    )
    para(
        "The Psalms are Hebrew poetry, and Greek stands behind the New Testament. Neither language has a separate reverential second-person singular pronoun. The choice of thou, thee, thy, and thine is an English stylistic convention, not a feature of the source languages.",
        gap=2.6,
    )

    lines.append("#pagebreak()")
    heading("Source attribution and files", top=0)
    para(
        "Source text: The Holy Bible, Berean Standard Bible, BSB, produced in cooperation with Bible Hub, Discovery Bible, OpenBible.com, and the Berean Bible Translation Committee. The BSB text was dedicated to the public domain on April 30, 2023 (CC0 1.0)."
    )
    para(
        "Every converted pronoun and verb, and every REVIEW row, is recorded in the files under archaic/psalms. The source file usfm/PSA.usfm is unchanged. See README.md and archaic/psalms/README.md for the decision table, verb edits, conversion log, and rebuild commands.",
        gap=2.4,
    )
    para(
        "Prerelease v0.1.0-alpha.1, December 2026. The choice of thee and thou is an English stylistic convention.",
        gap=3.2,
        italic_gray=True,
    )

    lines.extend([
        "#pagebreak()",
        "#metadata((contents: true))",
        "#block(above: 4pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 14pt, fill: red, weight: "medium", smallcaps("Contents")))',
        "})",
        "#v(3.5mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        "  grid(",
        "    columns: (1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr, 1fr),",
        "    column-gutter: 0.6mm,",
        "    row-gutter: 1.0mm,",
    ])
    for n in range(1, 151):
        lines.append(
            f"    context {{ let loc = locate(<chap_PSA_{n}>); "
            "link(loc)[#box(width: 100%, height: 9mm, align(center + horizon, "
            "stack(dir: ttb, spacing: 0.4mm, "
            f"text(font: font-head, size: 9.5pt, weight: \"medium\", fill: ink)[{n}], "
            "text(font: font-head, size: 7.5pt, fill: caption-gray)[#loc.page()])))] },"
        )
    lines.extend([
        "  )",
        "})",
        "#v(3mm)",
        "#block(above: 0pt, below: 0pt, width: 100%, {",
        "  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)",
        '  align(center, text(font: font-head, size: 8.5pt, fill: caption-gray)[Psalm number above, printed page below. Each entry links to its Psalm.])',
        "})",
        "#pagebreak()",
        "#metadata((opening: true, body: true))",
        "#heading(level: 1, outlined: true, bookmarked: true)[The Psalms in Thee and Thou]",
    ])
    return "\n".join(lines) + "\n"


def add_chapter_marks(content: str) -> str:
    """Add stable links and Psalm bookmarks at each chapter start."""
    def repl(match: re.Match) -> str:
        n = int(match.group(1))
        fresh = match.group(2)
        return (
            f'#anchor("chap_PSA_{n}") <chap_PSA_{n}>\n'
            f"#heading(level: 2, outlined: true, bookmarked: true)[Psalm {n}]\n"
            f"#chapter-start({n}, fresh: {fresh})"
        )
    return re.sub(r"#chapter-start\((\d+), fresh: (true|false)\)", repl, content)


def make_source() -> Path:
    if not SOURCE.exists():
        raise SystemExit(
            f"Converted text not found at {SOURCE}. Run: python3 src/archaic.py convert"
        )
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    parsed = parse_usfm(SOURCE)
    content = add_chapter_marks(generate_content(parsed, display_title=TITLE, title_size=19))
    (build / "archaic-psalms-content.typ").write_text(
        '#import "../src/treveris.typ": *\n' + content, encoding="utf-8"
    )
    source = build / "archaic-psalms.typ"
    source.write_text(
        '#import "../src/treveris.typ": *\n'
        "#show: treveris-book.with(\n"
        f"  running-title: {typst_str(TITLE)},\n"
        f"  pdf-title: {typst_str(PDF_TITLE)},\n"
        f"  author: {typst_str(TITLE)},\n"
        ")\n"
        + front_matter()
        + '#include "archaic-psalms-content.typ"\n',
        encoding="utf-8",
    )
    return source


def main() -> None:
    if not TYPST.exists():
        raise SystemExit(f"Typst not found at {TYPST}. Restore bin/typst.")
    if not FONTS.exists():
        raise SystemExit(f"Fonts folder not found at {FONTS}.")

    source = make_source()
    cmd = [
        str(TYPST), "compile", "--root", str(ROOT), "--font-path", str(FONTS),
        str(source), str(OUTPUT),
    ]
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    published = DOCS / OUTPUT.name
    shutil.copy2(OUTPUT, published)
    print(f"Wrote {published.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
