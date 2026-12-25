---
title: "Use record: Elephant-Goldfish egm-lite, one diff-review round on a new timestamp warning of a bundle checker"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-25
ingested: 2026-12-25
repo: google/elephant-goldfish-model
part: egm-lite
version: "0.2.0"
status: in use
tags: [catalog, trial, use-record, kind-plugin, elephant-goldfish-model, egm, egm-lite, diff-review, python, shell]
summary: "egm-lite read from the clone, one fresh-reviewer round on a small change (a warning for a date without a time in a bundle checker, and its test): 3 findings, 1 P1 (an impossible date got an error and the new warning at once, also through a trailing newline the date pattern accepted) and 2 P2 test gaps; all fixed, the P1 also checked by a mutation run; no second round."
sensitivity: internal
derived_by: "model"
id: "notes:9e1ee27ca5f9"
---

# Use record: egm-lite, one diff-review round on a new timestamp warning

- **Tool and part**: google/elephant-goldfish-model, part `egm-lite`, version 0.2.0, read from the clone (Section 4); the part had not changed upstream since the clone.
- **How it was read**: Section 4 as a standalone diff review: the requirement and the 55-line diff to one fresh general-purpose subagent (Sonnet), read-only, probes in a throwaway folder. Triage shown in the session before the fixes.
- **Task, by kind**: a bundle checker for an open knowledge format had to warn, not fail, on a date without a time in two timestamp fields, as the format's own validator does.
- **Kind of record**: real use. Status after it: `in use`.

## Result

| Round | Findings | Highest | Notes |
|---|---|---|---|
| 1 | 3 | P1 | An impossible date got both "not a date" and "is a date"; the date pattern's `$` let a trailing newline through. Two test gaps: the second field had no case, and nothing asserted the absence of the double finding. |

- Fixes: all three, each with a test; the P1 guard was broken on purpose once and the test failed.
- No second round: a small fix checked by tests and a mutation run.

## Cost

Round 1: 60960 subagent tokens (5 tool calls, under half a minute).
