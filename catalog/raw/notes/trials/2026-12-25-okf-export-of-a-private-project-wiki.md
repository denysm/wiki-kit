---
title: "Trial: a first real private wiki exported as an OKF v0.3 bundle for its owner"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-25
ingested: 2026-12-26
repo: open-knowledge-format/open-knowledge-format
part: "bundle and concepts, index files and bundle metadata, conformance, validate.py, scan.py"
version: "0.3"
status: tried
tags: [catalog, trial, kind-pattern, okf, open-knowledge-format, knowledge-base, export-format, privacy]
summary: "A private project wiki (192 files in scope) was exported with okf_export.py for its owner only: 190 concepts, 196 files, 0 errors and 0 warnings in the kit's check and in validate.py --strict. The first run wrote nothing: a handoff note named a confidential file, and the export went through from a copy of the wiki with that one name removed. The bundle was not handed over, so the format stays tried, not in use. Two other private wikis hold only confidential files and would give an empty bundle."
sensitivity: internal
derived_by: "model"
id: "notes:43c7084efbb9"
---

# Trial: a first real private wiki exported as an OKF v0.3 bundle for its owner

- **Tool and part**: open-knowledge-format/open-knowledge-format, spec `0.3`, clone at commit `527e81aff559`; the parts listed above, through the kit's `scripts/okf_export.py` at `edb707c`. Trials before this one: `2026-12-22-okf-export-of-a-knowledge-base-topic.md` and `2026-12-25-okf-validate-and-scan-on-an-exported-bundle.md` in this folder.
- **Task, by kind**: export a real private wiki of a software project (lessons, handoff notes, tool trials, a few overview articles) for its owner, with a leak check before the export and a reading for names after it.
- **Data**: 192 files in scope; the wiki was only read, and its checksums were equal before and after.
- **Sandbox**: a session scratch folder; the clone in its own empty folder; a throwaway venv with only PyYAML `6.0.5`.
- **Kind of record**: sandbox trial on real data, not real use: the owner saw the result and decided to keep it as a trial. The bundle was not handed to anyone or to any tool.

## Choosing what to export

- The effective sensitivity decides more than the wish does. In two other private wikis every Markdown file in scope is confidential, so without `--include-confidential` their bundle would be empty; exporting a part of them needs a copy with the level of chosen articles decided by the owner.
- `fair_export.py ROOT --check-only` with the owner's private-names list blocked 0 files. It reads the same scope but does not look for mentions of left-out files; the exporter does.

## Export

- **First run: exit 1, nothing written.** One handoff note named a confidential note by its file name in plain text; the final scan stopped the export and named the note to fix. Correct behaviour, on a case nobody had prepared.
- **Way round it without touching the source**: a scratch copy of the wiki with that one file name replaced by words; the leak check ran again on the copy (0 blocked), then the export.
- **Second run: exit 0**: 190 concepts, 6 index files, 196 files, 1.3 MB; 2 files left out, both labelled confidential (a session note and a generated backlog page). The log was not exported: its reader has the source.
- The first run took 0.23 s.

## Checks

- Kit check: 0 errors, 0 warnings; 268 links, 19 path fields, 20 sources entries.
- `validate.py --strict`: "196 files checked: 0 errors, 0 warnings, 0 info. The bundle is conformant."
- `scan.py`: 190 concepts, all unverified and stable, 0 stale, 0 deprecated, 0 draft.

## Reading for names

- All 6 `index.md` files were read: no names of people. They carry every file's title and summary, so they are the quickest place to see what a bundle tells a stranger.
- A search of the whole bundle for home paths, e-mail addresses, phone numbers and the owner's and employers' names found nothing. A list of capitalised word pairs, which no names list replaces, brought up one personal name; it was a phrase that a speech recogniser invents on silence, not a contact.
- A clean names check is not a clean audience check: the notes still describe the owner's machines and working habits. For another reader the list and the reading have to be done again.

## Found in the exporter, not fixed

- `okf_export.py` says in its help that a source that is not in the bundle keeps "never its path", but for a source it cannot find in the wiki it writes `not found in the source wiki: <path>` as the scope descriptor. Here that was the path of one design document outside the wiki, harmless; for another reader such a path may say too much. Either the help or the code should change, with a test.

## Status of the card's parts after this trial

- Unchanged: all parts named above stay `tried`. `in use` waits for a bundle that is really handed to a tool or a person.

## Cost

$1.89 at list prices for the session up to the result; no money for the format.
