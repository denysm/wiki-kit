---
title: "Use record summary: Elephant-Goldfish egm-lite, 16 more diff reviews on a private native macOS app (2026-12-08 to 2026-12-12)"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-12
ingested: 2026-12-12
repo: google/elephant-goldfish-model
part: egm-lite
version: "0.2.0"
status: in use
tags: [catalog, trial, use-record, kind-plugin, elephant-goldfish-model, egm, egm-lite, diff-review, swift, python, shell, summary]
summary: "Totals of 16 egm-lite use records from 2026-12-08 to 2026-12-12, each a fresh-reviewer diff review of changes in the owner's private native macOS app: 27 rounds, 150 findings in the 23 rounds that state a count, at least 21 of them P1, no P0 and no round with no finding."
id: "notes:fa0c46b4304f"
derived_by: "model"
sensitivity: internal
---

# Use record summary: egm-lite, 16 more diff reviews on a private native macOS app

- **Tool and part**: google/elephant-goldfish-model, part `egm-lite` at `v0.2.0`, read from a read-only clone, never installed.
- **How it was read**: as in the [summary to 2026-12-07](2026-12-07-egm-lite-private-app-summary.md): one fresh general-purpose subagent per round, read-only, with a checklist and the full diff; triage before any fix. The per-change records are kept in the owner's private repository.
- **Task, by kind**: changes in a native macOS app in Swift and in its Python and shell code, from about 90 to about 2160 diff lines per round.

## Result

| What | 2026-12-08 to 2026-12-12 |
|---|---|
| Use records | 16 |
| Rounds | 27 (one to four per record) |
| Findings | 150 in 23 rounds; the 4 rounds of one record state no total |
| P0 | 0 |
| P1 | at least 21, in 9 records |
| Rounds with no finding | 0 |
| Cost | about 50,000 to 172,000 subagent tokens a round where counted |

- All 7 rounds that looked at the fixes of an earlier round found something again. One second round caught a fix that had made the opposite error possible.
- Reviewers that ran code (a probe with real process lists, a fake model, hostile input lines) proved defects that unit tests with made-up fixtures had passed.
- Masking free text by pattern before it goes into a committed report failed the review; an allowlist of known phrases replaced it.
- What reviews could not find: behaviour of the live model and audio. Short live runs stayed necessary.
