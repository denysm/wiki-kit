---
title: "Use record: Elephant-Goldfish egm-lite, two diff-review rounds on an export of a knowledge base to an open format"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-22
ingested: 2026-12-22
repo: google/elephant-goldfish-model
part: egm-lite
version: "0.2.0"
status: in use
tags: [catalog, trial, use-record, kind-plugin, elephant-goldfish-model, egm, egm-lite, diff-review, python, shell, privacy]
summary: "egm-lite read from the clone, two fresh-reviewer rounds on a new exporter from a knowledge-base topic to an open Markdown format, its test and a CI step: round 1, 16 findings (2 P0 and 1 P1 privacy leaks of left-out files, 3 more P1); round 2 on the fixes, 3 findings (1 P0 privacy, 2 P1). 16 fixed, 3 contested; all fixes covered by tests and mutation runs; no third round."
sensitivity: internal
derived_by: "model"
id: "notes:ffa7c3eba580"
---

# Use record: egm-lite, two diff-review rounds on an exporter to an open format

- **Tool and part**: google/elephant-goldfish-model, part `egm-lite`, version 0.2.0, read from the clone (Sections 4 and 5). On 2026-12-22 the upstream default branch had 26 commits after the clone; none touched `skills/egm-lite`, so the part read is current.
- **How it was read**: Section 4 as a standalone diff review: the requirements, the full change (two new files and a CI step) and, in round 2, the fixed findings and the accepted contest rationales, to one fresh general-purpose subagent (Sonnet) each round, read-only, experiments in a throwaway folder. Triage shown in the session before each fix pass.
- **Task, by kind**: a new standard-library exporter that turns a Markdown knowledge-base topic into a bundle of an open knowledge format, keeps local and confidential files out, and checks the bundle; its shell test; a CI step.
- **Kind of record**: real use. Status after it: `in use`.

## Result

| Round | Findings | Highest | Notes |
|---|---|---|---|
| 1 | 16 | P0 | Privacy: a confidential file was exported when its sensitivity sat on the next line or its frontmatter never closed; reference definitions and HTML links kept the paths of left-out files; slugs, ids and carried values named them. P1: a source `index.md` overwritten, the old bundle deleted before the new one existed, one bad file stopped the run. P2 and P3: status words, a Python 3.9 timestamp parse, key collisions, multi-line titles, embeds, path edge cases, test gaps. |
| 2 | 3 | P0 | Privacy: a sensitivity key in quotes or in a flow mapping was not read, so the file was exported. P1: a failing leak scan still published the bundle; a `foo.md` beside a left-out `foo.local.md` made every mention of `foo` an error. |

- Triage round 1: 13 to fix, 3 contested (a test that pins fixture counts, two optional actor flags and an independent frontmatter parser, a CI step that checks the exit code); half of one fix contested too (the spec reserves `index.md` and `log.md` at every depth). Round 2: 3 to fix.
- Every fix has a test; the privacy guards were also broken on purpose and the test failed each time.
- No third round: three small fixes, each checked by tests and a mutation run.

## Cost

Round 1: 88214 subagent tokens (5 tool calls, about 1.5 minutes). Round 2: 74852 subagent tokens (5 tool calls, under a minute).
