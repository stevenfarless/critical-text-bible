# The Critical Text Bible with Integrated and Footnoted Variants

A study edition of the New Testament. The body text is the Berean Standard Bible (BSB) text, with restored verses in dark-gray double brackets. The BSB notes are generally retained, with additions, expansions, replacements, or relocations where needed for restored verses and major bracketed passages.

This is an independent edition. It is not the official BSB, and it is not a new translation or a new Greek text.

**Read or download:** <https://stevenfarless.github.io/critical-text-bible/>  
**Direct PDF:** <https://stevenfarless.github.io/critical-text-bible/new-testament-proof.pdf>

**Prerelease — The Psalms in Thee and Thou:** [the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf](the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf) · [notes and files](archaic/psalms/README.md)

## What this edition is

- **Main text:** the BSB text, with restored verses in brackets. Existing BSB wording is unchanged; added verses appear only in brackets. The BSB New Testament follows a critical-text base. The main text is not replaced with Majority Text or Textus Receptus readings. For example, Philippians 4:13 keeps the BSB wording (“through Christ who gives me strength”); the footnote gives the critical reading (“in the One who gives me strength”) and the Majority Text and Textus Receptus reading (“in Christ who gives me strength”).
- **Notes:** the BSB notes are generally retained. This edition adds, expands, replaces, or moves notes where needed to explain restored verses and major bracketed passages: Mark 16:9–20, John 7:53–8:11, Luke 22:43–44, and Luke 23:34a. They are the BSB’s selected notes, not a complete textual apparatus. Notes on restored verses keep the BSB witness labels and cross-references where possible.
- **Restored verses:** sixteen single verses and Romans 14:24–26 (nineteen verses in all) are restored in dark-gray double brackets. Their wording follows the BSB footnotes or the Majority Text, and each note says that the earliest manuscripts do not include the passage. Mark 16:9–20, John 7:53–8:11, Luke 22:43–44, and the first sentence of Luke 23:34 are in the BSB and are also set in double brackets, with notes on the manuscripts. Luke 23:34a has a footnote only: the doubt concerns one sentence inside a longer verse, so a separate notice could imply that the whole verse is disputed.
- **Navigation:** the contents links to the New Testament, each book, and each chapter. The PDF has bookmarks. Each footnote marker links to its note, and each note number links back to the verse.
- **Introduction:** the two-page “About This Edition” section (PDF pages 2–3) explains the project, the source labels, and how to compare the readings.

### Textual traditions in this edition

- **Critical text:** a modern reconstruction of the Greek New Testament from the earliest available manuscripts. The BSB New Testament follows this base. Modern critical editions cited in notes include Nestle-Aland (NA), the SBL Greek New Testament (SBL), Editio Critica Maior (ECM), Eberhard Nestle (NE), and Westcott and Hort (WH).
- **Majority Text:** also called the Byzantine text. It is the Greek reading found in most surviving New Testament manuscripts. The BSB marks these readings **BYZ**. The **Majority Standard Bible (MSB)**, also called the **Majority Bible** (<https://majoritybible.com/>), is a public-domain English New Testament translated from the Robinson-Pierpont Byzantine Majority Text. It is a useful comparison for BYZ notes, but it is not the starting text or main text of this edition.
- **Textus Receptus (TR):** the printed Greek New Testament behind the **King James Version (KJV)**. The BSB source key defines TR as Scrivener’s and Stephanus’s editions. Readers can compare TR notes with the KJV. The Majority Text and the Textus Receptus are close, but not identical. Neither the Majority Bible nor the KJV is the main text of this edition.

The MSB files under `usfm/nt/msb/` are kept for reference and comparison. The printed New Testament proof does not set the MSB or the KJV as a parallel text.

## Published proof

The current New Testament proof is a 625-page PDF. It contains a title page, the two-page introduction, linked contents, a testament page, and all 27 New Testament books. The standalone proofs are for layout and typography review.

GitHub Pages publishes the site from the `main` branch, `/docs` folder:

- `docs/index.html` — landing page with download buttons and embedded PDF viewers for the New Testament proof and The Psalms in Thee and Thou prerelease
- `docs/new-testament-proof.pdf` — published copy of the current New Testament proof
- `docs/the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf` — published copy of The Psalms in Thee and Thou prerelease
- `docs/.nojekyll` — tells GitHub Pages to serve the files as they are

The two PDF viewers sit side by side on wide screens and stack on narrow screens.

The landing page is at <https://stevenfarless.github.io/critical-text-bible/>.

## Prerelease: The Psalms in Thee and Thou

The Psalms in Thee and Thou is a prerelease stylistic edition of the public-domain BSB Psalms in traditional second-person singular English, using thou, thee, thy, and thine. It is a stylistic adaptation, not a new translation from Hebrew and not the official BSB.

**Thee and thou appear only in the Psalms.** The New Testament is not converted, and quotations of the Psalms in the New Testament keep the modern BSB wording.

The change is an English stylistic convention. Hebrew, the source language of the Psalms, and Greek, the source language of the New Testament, have no separate reverential second-person singular pronoun. This edition makes no claim about a reverential pronoun in those languages.

- **Rule:** Thee and thou are used only in designated poetic passages that directly address God or Christ. Pronouns and their matching verbs convert together (You → Thou or Thee; Your → Thy or Thine; Yours → Thine; Yourself → Thyself). Divine pronouns take a capital letter, as in the BSB; verbs stay lowercase.
- **Kept modern:** Human addressees, self-address, personified addressees, and uncertain addressees keep modern BSB forms. The 19 human-addressed pronouns are in Psalms 14:6; 22:23; 45:2, 5, 16; 50:19–21; 52:2–4; 69:32; 81:7; 82:6; 91:5, 8, 13; 115:11; and 128:3. Four REVIEW pronouns stay modern in Psalm 45:6–7 and Psalm 87:7.
- **Scope for v0.1.0-alpha.1:** All 150 Psalms are in view. The body text has 1,498 capitalised pronoun candidates: 1,475 pronouns and 469 verbs convert; 19 human-addressed pronouns and 4 REVIEW pronouns stay modern. Headings, superscriptions, footnotes, and cross-references keep the modern BSB wording. No USFM marker is changed, and `usfm/PSA.usfm` is unchanged.
- **Audit files:** Every candidate has a row in `archaic/psalms/decisions.tsv`; every conversion and REVIEW item is in `archaic/psalms/conversion-log.tsv`. Reviewed coordinated-verb fixes are in `archaic/psalms/verb-edits.tsv`.
- **PDF:** 257 pages, with a title page, edition notice, 150 linked contents entries, and 151 bookmarks.

Files: [prerelease notes](archaic/psalms/README.md), [converted USFM](archaic/psalms/PSA-archaic.usfm), [decision table](archaic/psalms/decisions.tsv), [conversion log](archaic/psalms/conversion-log.tsv), and [PDF](the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf).

## Layout and typography

- Proof page size: 140 × 216 mm (5.512 × 8.504 in); the print trim size is not yet decided
- Margins: inside 19 mm, outside 21 mm, top 18 mm, bottom 17 mm; measure 100 mm
- Printing is on hold until the text block and layout are final. Do not make printer-margin or trim-size versions yet.
- Body text: 10 pt on 13 pt, justified
- Inks: black `#000000` for body text and footnotes; deep red `#A6192E` for verse and chapter numbers, running heads, links, and display headings
- Bracketed text: dark gray `#333333`, inside double brackets, for restored verses and major bracketed passages
- Manuscript notices and secondary captions: gray `#7A7A7A`; this stays distinct from the darker bracketed-text gray
- Proof PDFs use a Treveris-inspired layout; “Treveris-style” in proof filenames and PDF metadata is a design label, not the edition name.

## Repository layout

```text
build_nt.py                     full New Testament builder and link merger
build.py                        Philippians and Psalm 1 proof builder
build_full.py                   full 150-Psalms proof builder
build_archaic.py                The Psalms in Thee and Thou prerelease PDF builder
build/make_variant_previews.py  optional variant-preview showcase builder
src/usfm.py                     small USFM parser
src/archaic.py                  Psalms scanner, decision tool, and converter
src/generate.py                 USFM to Typst content generator
src/treveris.typ                page, type, heading, footnote, and drop-cap styles
src/droplet/                    vendored drop-cap layout code (MIT; see LICENSE)
usfm/nt/bsb/                    27 Berean Standard Bible New Testament USFM books
usfm/nt/msb/                    27 Majority Standard Bible New Testament books (reference)
usfm/PHP.usfm                   Philippians proof source
usfm/PSA.usfm                   Psalms proof source (unchanged)
archaic/psalms/                 Psalms in Thee and Thou USFM, decisions, verb edits, conversion log, notes
tests/test_archaic.py           Psalms in Thee and Thou preservation and conversion tests
fonts/                          fonts used by the Typst build
docs/                           GitHub Pages landing page and published PDFs
new-testament-proof.pdf         full New Testament proof
philippians-treveris-proof.pdf  Philippians layout proof
psalm1-proof.pdf                Psalm 1 and Psalm 3 feature proof
psalms-full-proof.pdf           full Psalms layout proof
the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf  The Psalms in Thee and Thou prerelease
```

`bin/`, `build/`, `preview/`, and Python cache files are ignored by git. `build/` holds generated intermediate files plus the tracked helper script `build/make_variant_previews.py`. `preview/` holds generated PNG and PDF previews. `bin/` holds the local Typst binary needed by the build scripts.

## Building

### Requirements

- Python 3.10 or newer (the current proof was built with Python 3.12)
- PyMuPDF (`pip install pymupdf`), imported in the scripts as `fitz`. It is required by `build_nt.py` and the optional variant previews.
- Typst 0.15.1 CLI at `bin/typst`. The build scripts call `./bin/typst` directly. Download the release for your platform from <https://github.com/typst/typst/releases/tag/v0.15.1>, create `bin/`, and save the executable there as `bin/typst`. `bin/` is ignored by git, so this step is needed after cloning. On Linux or macOS, run `chmod +x bin/typst`.
- The font files in `fonts/` (tracked in the repository). No system fonts are required.

### Commands

```bash
# Full New Testament proof: writes new-testament-proof.pdf and docs/new-testament-proof.pdf
python3 build_nt.py

# Philippians and Psalm 1 proofs
python3 build.py
python3 build.py --preview        # also render PNG pages into preview/

# Full Psalms proof
python3 build_full.py
python3 build_full.py --preview   # also render PNG pages into preview/psalms-full/

# The Psalms in Thee and Thou prerelease PDF: writes the PDF and copies it to docs/ for GitHub Pages
python3 build_archaic.py

# Rebuild the converted text and its audit files, then the PDF
python3 src/archaic.py write-decisions   # only after a converter role or addressee change
python3 src/archaic.py convert
python3 build_archaic.py

# Parser tests (USFM marker handling and current BSB files)
python3 -m unittest discover -s tests

# Optional showcase pages for variant notes and bracketed verses
mkdir -p build/bsb
cp usfm/nt/bsb/*.usfm build/bsb/
python3 build/make_variant_previews.py
```

`build_nt.py` applies the edition’s transforms to the BSB USFM files one book at a time, compiles the front matter and each book with Typst, merges the PDFs with PyMuPDF, replaces placeholder contents links with internal links, and adds the PDF outline. It then copies the finished PDF to `docs/` for GitHub Pages.

### Updating the published site

1. Run `python3 build_nt.py`. When the Psalms prerelease changes, also run `python3 build_archaic.py`.
2. Commit the changed PDFs and their copies in `docs/`. Commit `docs/index.html` and source changes if they changed.
3. Push to `main`. GitHub Pages rebuilds from `/docs` automatically.

## Source attribution

Source text: The Holy Bible, Berean Standard Bible, BSB, produced in cooperation with Bible Hub, Discovery Bible, OpenBible.com, and the Berean Bible Translation Committee. The BSB text was dedicated to the public domain on April 30, 2023 (CC0 1.0).

This is an independent edition, not the official BSB. In keeping with the BSB publishers’ request, the Berean name is used only to credit the source text, not as the name of this edition.

The Majority Standard Bible (MSB) and the King James Version (KJV) are mentioned for comparison only. The vendored code under `src/droplet/` is licensed under the MIT License; see `src/droplet/LICENSE`.
