---
title: "Trial: exporting a knowledge-base topic as an OKF v0.3 bundle and checking it"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-22
ingested: 2026-12-22
repo: open-knowledge-format/open-knowledge-format
part: "bundle and concepts, frontmatter syntax, core fields, extension keys, provenance, trust, lifecycle, links and paths, actors, index files and bundle metadata, log files, conformance, okf-generate skill"
version: "0.3"
status: tried
tags: [catalog, trial, kind-pattern, okf, open-knowledge-format, knowledge-base, export-format, frontmatter]
summary: "A new kit script exported the kit's public tool catalog (183 files) as an OKF v0.3 bundle in 0.36 s without changing it: 183 concepts, 9 index files, a log; 426 wikilinks became Markdown links, 477 sources entries got paths relative to the file; its own check found 0 errors and 0 warnings in 2687 links and 477 path fields, and a second YAML parser read all 184 frontmatter blocks the same way. Exclusion of local and confidential files, ADR statuses and leak blocking were tested on a synthetic topic. The repository's validate.py and scan.py were not run."
sensitivity: internal
derived_by: "model"
id: "notes:200ed95107e6"
---

# Trial: exporting a knowledge-base topic as an OKF v0.3 bundle and checking it

- **Tool and part**: open-knowledge-format/open-knowledge-format, spec `0.3` at commit `527e81aff559`; the parts listed above. Desk check: `../../repos/open-knowledge-format-open-knowledge-format-desk-check-2026-12-22.md`.
- **Task, by kind**: make an agent-maintained Markdown knowledge base readable by tools that speak OKF, as an export, not as the storage format: map the wiki's frontmatter and links to OKF, keep local and confidential files out, and check the result against the rules of the spec.
- **Data**: the kit's own public tool catalog at the commit that added the OKF card (`c3a6f9f`): 183 files in scope (94 raw files, 89 articles), no local and no confidential file. Exclusion, ADR statuses and leak blocking were tested on a synthetic topic in a temporary folder.
- **Sandbox**: a session scratch folder for the bundle; the catalog was only read. Nothing was installed. The `okf-generate` and `okf-consume` skills were only read from a temporary clone of the repository; their `validate.py` and `scan.py` were not run: the task said to only read the skills, and both need PyYAML, which is not installed here. As a second YAML parser the system Ruby's Psych (already on the machine, a YAML 1.1 parser) read the frontmatter.
- **Kind of record**: sandbox trial of the format through a kit script, not real use.

## What was built

- `scripts/okf_export.py export ROOT --to DIR` (standard-library Python, 1332 lines) writes the bundle; `check BUNDLE` tests the rules a producer can test. `scripts/test_okf.sh` (441 lines, 140 assertion lines) runs in CI.
- Mapping applied: `category` (raw files: `type`) to `type`; `summary` to `description`; `tags` kept as a list; article `sources:` paths to `sources[]` entries with the raw file's id, a `resource` relative to the article (section 6, rule 3) and its title; a raw file's `source:` URL to an entry with id `origin`; `updated` (raw files: `ingested`) to `generated.at` at 00:00 UTC; `derived_by` to `generated.by`: `model` to `model:unknown` (the model is not recorded), `human` to `human:owner` (an id the user passes; never read from the machine), `script:<name>@<commit>` to `<name>/<commit>`; `sensitivity`, `confidence`, `volatility`, `id` and every other key to `x-wikikit-<key>`.
- ADR statuses: `proposed` to `draft`, `accepted` to `stable`, `superseded` (also `rejected`, `deprecated`) to `deprecated`, with `superseded_by` from the old ADR's "superseded by" link or a newer ADR's "supersedes" link. A `status` outside ADRs (the catalog's trial records say `tried` or `in use`) stays only as `x-wikikit-status`: as an OKF status it would read as "not current".
- Not mapped: the plugin's `verified: <date>` names no actor, and `okf-generate` says "Do not claim a verification that did not occur.", so it stays `x-wikikit-verified` and no OKF `verified` event is written. `stale_after` is not written: no review date is known.
- Indexes: an `index.md` per folder is written from the exported files (title and description), with no frontmatter below the root; `_index.md` is not copied, because it lists files that are left out. The root `index.md` gets `okf_version: "0.3"`, title and description from the topic's product card and `license` from it (`MIT`). `log.md` (with `--with-log`) regroups the topic log by date, newest first.
- Left-out files: `*.local.md` and confidential files stay out by default; a frontmatter that never closes or a sensitivity that cannot be read counts as confidential. A link, reference definition or HTML link to a left-out file becomes text, its source entry gets a generic id, carried values that name it become "withheld", and a final scan for its path, file name, id and specific stem blocks the whole export: nothing is written and the previous bundle stays.
- Paths: written relative to the file, as the task asked; the `okf-generate` skill writes path fields with a leading `/`, which the spec also allows.

## Result on the catalog

- **Export**: 183 concepts, 9 index files, 1 log file with 17 entries, 193 files in the bundle; 426 wikilinks turned into Markdown links; 4 links whose targets were already missing in the catalog (quoted upstream README links) became text; 477 sources entries, 416 with a path in the bundle and 61 origin URLs. Types as the wiki names them: repos 57, reference 56, notes 33, topic 33, data 4.
- **Check**: 0 errors, 0 warnings: every file other than `index.md` and `log.md` has a non-empty `type`; 2687 links (7 URLs) and 477 path fields (61 URLs) resolve from the folder of their file, inside the bundle and with the exact case of the file on disk; no `[[` link is left; every `generated.by` has the actor form; every `generated.at` is RFC 3339.
- **Second parser**: Psych read all 184 frontmatter blocks (183 concepts and the root `index.md`) to the same values as the check; the 9 files without frontmatter are the 8 subfolder indexes and `log.md`.
- **Source unchanged**: checksums of every catalog file were equal before and after; `git status` showed no change.
- **Speed**: export 0.36 to 0.37 s, check 0.18 to 0.19 s (3 runs each); the test 2.51 s on Python 3.15.2 and 4.86 s on Python 3.9.6, both passing.

## Result on the synthetic topic (`scripts/test_okf.sh`)

- 25 files in scope, 15 exported; left out: 1 local file, 6 confidential (unknown level, a key in quotes, a value on the next line, Windows line ends, a byte-order mark among them), 1 never-closed frontmatter, 2 with an unreadable sensitivity; skipped: a non-UTF-8 file, a symbolic link, a source file named `index.md`. No body text, path, file name or id of a left-out file reached the bundle.
- ADR statuses, `superseded_by` (forward link, reverse link, negated line ignored, a status with words after the keyword), embeds, reference definitions, HTML links, key collisions after normalising, `--model-actor`, `--human-id`, `--license` and the product card were asserted.
- The check refused, each with its rule: a missing type, no frontmatter, a wikilink left, a missing link target, a link out of the bundle or into a dot-path, a case mismatch, a path field written from the bundle root without `/`, a bad actor, a bad or impossible timestamp, a duplicate key, an unreadable line, a subfolder index with frontmatter, `okf_version` not a string, no root index, a log with frontmatter or a heading that is not a date. A one-digit fraction of a second with an offset passes on Python 3.9 too.
- Two privacy guards each were broken on purpose (mutation runs): the test failed every time and passed again once restored.

## Review

Two egm-lite diff-review rounds by a fresh reviewer: 16 then 3 findings, among them three privacy defects in round 1 and one in round 2, all fixed with tests before the commit (`2026-12-22-egm-lite-diff-review-okf-exporter.md` in this folder).

## Status of the card's parts after this trial

- `tried`: bundle and concepts, frontmatter syntax, core fields, extension keys, provenance, trust (`generated` only), links and paths, actors, index files and bundle metadata, log files, conformance, lifecycle (ADR mapping on the synthetic topic only: the catalog holds no ADRs).
- `method taken`: `okf-generate` skill: its rules on honest authorship, no invented verification, no frontmatter in subfolder indexes or logs, and `x-` keys are followed by the exporter; the skill itself is not run.
- Still `candidate`: freshness (no review dates to write), attested computations, versioning, `validate.py` and `scan.py` (next: run both in a throwaway venv with PyYAML on an exported bundle, after the user's yes), the `okf-consume` skill.

## Cost

$10.82 at list prices for the whole session up to this record (desk check, exporter, two review rounds, trial); the review rounds used 88214 and 74852 subagent tokens. No money for the format.
