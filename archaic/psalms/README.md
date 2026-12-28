# The Psalms in Thee and Thou — Prerelease v0.1.0-alpha.1

A stylistic edition of the public-domain Berean Standard Bible (BSB) Psalms in traditional second-person singular English.

**Download:** [the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf](../../the-psalms-in-thee-and-thou-v0.1.0-alpha.1.pdf) (257 pages)

This is an independent edition. It is not a new translation from Hebrew, and it is not the official BSB. In keeping with the BSB publishers’ request, the Berean name is used only to credit the source text, not as the name of this edition.

## Scope and rule

Thee and thou appear only in the Psalms. This prerelease does not cover the New Testament. Quotations of the Psalms in the New Testament keep the modern BSB wording.

Thee and thou are used only in designated poetic passages that directly address God or Christ. The change applies to capitalised second-person pronouns in the Psalm body and their matching verbs:

- **You** (subject) becomes **Thou**; **You** (object) becomes **Thee**.
- **Your** becomes **Thy**, or **Thine** before a vowel sound.
- **Yours** becomes **Thine**; **Yourself** becomes **Thyself**.
- Divine pronouns take a capital letter, as in the BSB; verbs stay lowercase.

Modern forms stay when the addressee is a human, when the speaker addresses himself, when the addressee is personified, or when the addressee is uncertain.

The Psalms are Hebrew poetry, and Greek stands behind the New Testament. Neither language has a separate reverential second-person singular pronoun. The choice of thou, thee, thy, and thine is an English stylistic convention, not a feature of the source languages.

## What is converted and what is kept

| Item | Count |
| --- | ---: |
| Capitalised second-person pronoun candidates in the Psalm body | 1,498 |
| Pronouns converted | 1,475 |
| Verbs converted | 469 |
| Human-addressed pronouns kept modern | 19 |
| REVIEW pronouns kept modern | 4 |
| Psalms with at least one conversion | 102 |
| Psalms that keep the BSB body wording | 48 |

The 19 capitalised pronouns kept modern in human-addressed verses are in:

- Psalm 14:6; 22:23
- Psalm 45:2, 5, 16
- Psalm 50:19–21; 52:2–4
- Psalm 69:32; 81:7; 82:6
- Psalm 91:5, 8, 13; 115:11; 128:3

Direct address to Christ is converted in Psalm 2:7–9 and Psalm 110:1–5 (16 capitalised pronouns).

### REVIEW items (kept modern)

- **Psalm 45:6–7** — the royal addressee may be God, Christ, or the human king. The pronouns stay modern and each token is marked REVIEW in `decisions.tsv` and `conversion-log.tsv`.
- **Psalm 87:7** — the addressee may be personified Zion or God. The pronoun stays modern and is marked REVIEW.

### Not converted in this prerelease

- Headings, superscriptions, footnotes, and cross-references keep the modern BSB wording. For example, footnotes in Psalm 2:7 and 2:9 still use modern “You”.
- The source file `usfm/PSA.usfm` is unchanged. All USFM markers outside the approved pronoun and verb words are preserved.
- The New Testament is not part of this prerelease.
- Trim size and notice-gray printing work (issues #8 and #9) stays on hold. The prerelease uses the existing proof layout.

## Files

- `PSA-archaic.usfm` — converted Psalms text; all 150 Psalms, all original markers, footnotes, and headings kept.
- `decisions.tsv` — one row for each of the 1,498 capitalised pronoun candidates: id, reference, token, role, addressee, action (`convert`, `keep`, or `review`), and reason.
- `verb-edits.tsv` — 21 reviewed extra verb edits for coordinated verbs and relative verbs that the primary rule does not reach (for example Psalm 21:2, 44:2, 80:5, 89:43, 145:16).
- `conversion-log.tsv` — generated log of all 1,475 pronoun conversions, 469 verb conversions, and 4 REVIEW rows.

## Regenerate

From the repository root:

```bash
python3 src/archaic.py scan
python3 src/archaic.py write-decisions   # only after a converter role or addressee change
python3 src/archaic.py convert
python3 build_archaic.py
python3 -m unittest tests.test_archaic -v
```

`usfm/PSA.usfm` is the input and must stay unchanged. The converter checks that every candidate has a decision row, that every verb edit matches its source word, and that footnotes, markers, and non-body lines are preserved.

## Release notes — v0.1.0-alpha.1 (December 24, 2026)

First prerelease.

- Added the converter, scanner, and decision data under `src/archaic.py` and `archaic/psalms/`.
- Converted all 150 Psalms in the body text: 1,475 pronouns and 469 verbs.
- Kept 19 human-addressed pronouns and 4 REVIEW pronouns modern, with an explicit log row for each REVIEW item.
- Built a 257-page PDF with a title page, two-page edition notice, 150 linked contents entries, and 151 PDF bookmarks.
- Added tests for Psalm 23 and Psalm 51, Christ addresses, reviewed verb fixes, human and REVIEW exceptions, decision coverage, marker and footnote preservation, and USFM parsing.
- Known limits: body text only; headings, superscriptions, footnotes, and cross-references stay modern; New Testament not included.

## Source attribution

Source text: The Holy Bible, Berean Standard Bible, BSB, produced in cooperation with Bible Hub, Discovery Bible, OpenBible.com, and the Berean Bible Translation Committee. The BSB text was dedicated to the public domain on April 30, 2023 (CC0 1.0).
