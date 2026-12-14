---
title: "Use record: Elephant-Goldfish egm-lite, one diff-review round on a number normaliser and a root finder"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-14
ingested: 2026-12-14
repo: google/elephant-goldfish-model
part: egm-lite
version: "0.2.0"
status: in use
tags: [catalog, trial, use-record, kind-plugin, elephant-goldfish-model, egm, egm-lite, diff-review, python, shell]
summary: "egm-lite read from the clone, one fresh-reviewer round on a small change (decimal comma against thousands mark in an evidence check, wiki root detection, four runbook rules): 2 findings, both P2 (an unneeded guard that merged CSV fields, a fallback branch with no test), both fixed and checked by the tests; no second round."
sensitivity: internal
derived_by: "model"
id: "notes:0efb86d5c07b"
---

# Use record: egm-lite, one diff-review round on a number normaliser and a root finder

- **Tool and part**: google/elephant-goldfish-model, part `egm-lite`, version 0.2.0, read from the clone (Section 4).
- **How it was read**: Section 4 as a standalone diff review: the checklist and the full diff to one fresh general-purpose subagent (Sonnet), read-only, experiments in a throwaway folder. Triage shown to the owner before the fixes.
- **Task, by kind**: a number check read a decimal comma with three places as a thousands number; a root finder took a repository folder for part of a wiki; a runbook got four rules.
- **Kind of record**: real use. Status after it: `in use`.

## Result

| Round | Findings | Highest | Notes |
|---|---|---|---|
| 1 | 2 | P2 | A guard in a regular expression that no test needed and that merged fields of a CSV row; a fallback branch covered only by its negative case. |

- Fixes: both, each with a test.
- No second round: two small P2 fixes checked by tests.

## Cost

Round 1: 69470 subagent tokens (5 tool calls, about 2 minutes).
