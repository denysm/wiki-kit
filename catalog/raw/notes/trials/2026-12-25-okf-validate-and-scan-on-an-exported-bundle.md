---
title: "Trial: the OKF repository's validate.py and scan.py on a bundle exported from a knowledge base"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-25
ingested: 2026-12-25
repo: open-knowledge-format/open-knowledge-format
part: "validate.py, scan.py"
version: "0.3"
status: tried
tags: [catalog, trial, kind-pattern, okf, open-knowledge-format, validator, knowledge-base, export-format]
summary: "The OKF repository's validate.py and scan.py ran in a throwaway venv (PyYAML only) on the kit catalog exported by okf_export.py: 195 files, 0 errors, 0 warnings, 0 info, conformant, also with --strict; scan.py read 185 concepts, all unverified, stable and current, and on a synthetic topic read the ADR mapping as intended. Of 13 deliberate defects both tools found 9; validate.py alone found a date without a time in generated.at, which the kit's check then learned; the kit's check alone found a wikilink, a link out of the bundle and a case mismatch on macOS."
sensitivity: internal
derived_by: "model"
id: "notes:9006863a98e4"
---

# Trial: the OKF repository's validate.py and scan.py on an exported bundle

- **Tool and part**: open-knowledge-format/open-knowledge-format at commit `527e81aff559` (spec `0.3`); `skills/okf-generate/scripts/validate.py` and `skills/okf-consume/scripts/scan.py`. The default branch head was still `dfef2d1`, and `SPEC.md` and `skills/` had not changed since `527e81aff559`. Desk check: `../../repos/open-knowledge-format-open-knowledge-format-desk-check-2026-12-22.md`; the export trial before this one: `2026-12-22-okf-export-of-a-knowledge-base-topic.md` in this folder.
- **Task, by kind**: check that a bundle written by the kit's exporter passes the format's own validator and reads as intended in the format's own consumer, and compare the validator with the kit's check on deliberate defects.
- **Data**: the kit's public tool catalog at commit `c9f2922`, exported with `okf_export.py export catalog --with-log`: 185 concepts, 195 files; and a synthetic topic of one note and four ADRs (superseded, accepted, proposed, rejected).
- **Sandbox**: a session scratch folder. The repository was cloned into its own empty folder; a venv in another folder got only PyYAML `6.0.5` (with libyaml) on Python 3.15.2; both scripts ran with the venv's `python -I` and the bundle path as an argument, from a third folder. Nothing was installed outside the venv. The user said yes to this run.
- **Kind of record**: sandbox trial, not real use.

## validate.py

- On the catalog bundle: "195 files checked: 0 errors, 0 warnings, 0 info. The bundle is conformant." Exit 0; with `--strict` (exit 1 on warnings) also exit 0; 0.24 s. The JSON report has `findings` as a list and `errors`, `warnings`, `info` as counts.
- On the synthetic ADR topic, with `--strict`: "10 files checked: 0 errors, 0 warnings, 0 info. The bundle is conformant."
- **Deliberate defects**, each in a fresh copy of the catalog bundle, the validator's codes against the kit's check:

| Defect | validate.py | kit check |
|---|---|---|
| no `type` | W120 | error okf-no-type |
| broken body link | W115 | error okf-link-missing |
| source path from the bundle root without `/` | W116 | error okf-path-missing |
| subfolder `index.md` with frontmatter | E004 | error okf-index-frontmatter |
| `okf_version` not quoted | W117 | error okf-version |
| actor without scheme or version | W103 | error okf-actor |
| unknown `status` | W105 | warning okf-status |
| key without `x-` prefix | I203 | warning okf-key-no-x-prefix |
| duplicate key | E007 | error okf-frontmatter |
| a date without a time in `generated.at` | W122 | nothing, then warning okf-date-only after the fix below |
| a `[[wikilink]]` left in the body | nothing | error okf-wikilink |
| a link out of the bundle | nothing | error okf-link-outside |
| a link whose case differs from the file | nothing | error okf-link-case |

- Before the fix both tools found 9 of the 13 defects, the validator alone 1 and the kit's check alone 3.
- Why they differ: the spec says `[[wikilinks]]` "are not links", so the validator does not report them; a value outside the bundle root is "external" for the spec, not malformed; the case mismatch passed the validator because the disk of this Mac ignores case, so the file exists for it, while the spec says paths are case-sensitive. The kit's check is stricter by design: the export must leave no wikilink and every link must resolve inside the bundle.
- **Fix in the kit**: `okf_export.py check` now warns `okf-date-only` for a date without a time in `generated.at` or `verified[].at` (the spec: "Producers SHOULD use the date-time form"); the exporter already wrote date-times. `test_okf.sh` asserts it; the catalog bundle still has 0 warnings. One egm-lite round reviewed the fix (`2026-12-25-egm-lite-diff-review-okf-date-only.md` in this folder): an impossible date got both the error and the new warning, and two cases had no test; all three fixed before the commit.

## scan.py

- On the catalog bundle, 0.20 s: "185 concepts, okf_version 0.3"; it printed the bundle's title and description as "Bundle" and "Scope"; types repos 57, reference 56, notes 35, topic 33, data 4, the same counts as the kit's check; "Trust: human-reviewed 0, machine-confirmed 0, unverified 185. Stale 0, deprecated 0, draft 0, not current 0." Filters: `--current` 185, `--unverified` 185, `--stale` 0, `--deprecated` 0; `--type reference --tag kind-pattern` gave 2. No file counted as "not a concept".
- All unverified is expected: the exporter writes no `verified` event, because the plugin's `verified` date names no reviewer. All stable and fresh is expected too: the catalog has no ADR and no `stale_after`.
- On the synthetic ADR topic: the superseded ADR read as `deprecated`, not current, with the replacement `wiki/references/adr-0002-new`; the accepted one `stable`; the proposed one `draft` and current; the rejected one `deprecated` and not current; `--current` listed the note, the accepted and the proposed ADR.

## Status of the card's parts after this trial

- `validate.py`: `tried`. `scan.py`: `tried`.
- Unchanged: the `okf-consume` skill stays `candidate` (its script ran, the skill itself did not answer questions); freshness, attested computations and versioning stay `candidate`.

## Cost

About $5 at list prices for this run (session total from $13.75 to $18.92: a long session whose context is read again on every call); no money for the tools.
