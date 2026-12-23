#!/usr/bin/env python3
"""Rebuild the Treveris-style proof PDFs.

The edition is The Critical Text Bible with Integrated and Footnoted Variants.

    python3 build.py            # write PDFs
    python3 build.py --preview  # also render page PNGs into preview/

Inputs:  usfm/PHP.usfm, usfm/PSA.usfm, fonts/, src/treveris.typ
Outputs: philippians-treveris-proof.pdf, psalm1-proof.pdf
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from generate import write_build  # noqa: E402
from margin_audit import find_verse_label_nudges, verify_margin_labels  # noqa: E402

TYPST = ROOT / "bin" / "typst"
FONTS = ROOT / "fonts"


def typst_base() -> list[str]:
    return [str(TYPST), "compile", "--root", str(ROOT), "--font-path", str(FONTS)]


def compile_pdf(source: Path, output: Path) -> None:
    cmd = typst_base() + [str(source), str(output)]
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def compile_png(source: Path, template: Path) -> None:
    cmd = typst_base() + ["--format", "png", "--ppi", "170", str(source), str(template)]
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="also render PNG pages into preview/")
    args = parser.parse_args()

    if not TYPST.exists():
        raise SystemExit(f"Typst not found at {TYPST}. Restore bin/typst.")
    if not FONTS.exists():
        raise SystemExit(f"Fonts folder not found at {FONTS}.")

    php_labels: list[tuple[int, int]] = []
    roots = write_build(ROOT, php_labels=php_labels)
    php_output = ROOT / "philippians-treveris-proof.pdf"
    compile_pdf(roots["philippians"], php_output)
    nudges = find_verse_label_nudges(php_output, php_labels)
    if nudges:
        roots = write_build(ROOT, php_shift_counts=nudges)
        compile_pdf(roots["philippians"], php_output)
    verify_margin_labels(php_output, php_labels)
    print(f"Wrote {php_output.relative_to(ROOT)}")

    jobs = [
        ("psalm1", ROOT / "psalm1-proof.pdf"),
    ]
    for name, output in jobs:
        compile_pdf(roots[name], output)
        print(f"Wrote {output.relative_to(ROOT)}")

    if args.preview:
        preview = ROOT / "preview"
        preview.mkdir(exist_ok=True)
        for old in preview.glob("*.png"):
            old.unlink()
        for name, _ in jobs:
            compile_png(roots[name], preview / f"{name}-{{0p}}.png")
        print(f"Wrote PNG previews in {preview.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
