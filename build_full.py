#!/usr/bin/env python3
"""Build the full 150-Psalms proof for layout and hyphenation checks.

    python3 build_full.py            # write psalms-full-proof.pdf
    python3 build_full.py --preview  # also write PNGs into preview/psalms-full/

Inputs: usfm/PSA.usfm, fonts/, src/treveris.typ
Output: psalms-full-proof.pdf
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from generate import EDITION_TITLE, generate_content  # noqa: E402
from usfm import parse_usfm  # noqa: E402

TYPST = ROOT / "bin" / "typst"
FONTS = ROOT / "fonts"


def make_source() -> Path:
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    psa = parse_usfm(ROOT / "usfm" / "PSA.usfm")
    content = generate_content(psa, display_title="Psalms", shift_first=set())
    (build / "psalms-full-content.typ").write_text(
        '#import "../src/treveris.typ": *\n' + content, encoding="utf-8"
    )
    source = build / "psalms-full.typ"
    source.write_text(
        '#import "../src/treveris.typ": *\n'
        '#show: treveris-book.with(running-title: "Psalms", '
        f'pdf-title: "Psalms — {EDITION_TITLE} (Treveris-style proof)")\n'
        '#include "psalms-full-content.typ"\n',
        encoding="utf-8",
    )
    return source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="also render PNG pages")
    args = parser.parse_args()

    if not TYPST.exists():
        raise SystemExit(f"Typst not found at {TYPST}. Restore bin/typst.")
    if not FONTS.exists():
        raise SystemExit(f"Fonts folder not found at {FONTS}.")

    source = make_source()
    output = ROOT / "psalms-full-proof.pdf"
    base = [str(TYPST), "compile", "--root", str(ROOT), "--font-path", str(FONTS)]
    result = subprocess.run(base + [str(source), str(output)], cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(result.returncode)
    print(f"Wrote {output.relative_to(ROOT)}")

    if args.preview:
        preview = ROOT / "preview" / "psalms-full"
        preview.mkdir(parents=True, exist_ok=True)
        for old in preview.glob("*.png"):
            old.unlink()
        result = subprocess.run(
            base + ["--format", "png", "--ppi", "130", str(source), str(preview / "{0p}.png")],
            cwd=ROOT,
        )
        if result.returncode != 0:
            raise SystemExit(result.returncode)
        print(f"Wrote PNG previews in {preview.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
