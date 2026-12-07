---
title: "Use record summary: Elephant-Goldfish egm-lite, 28 more diff reviews on a private native macOS app (2026-11-26 to 2026-12-07)"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-07
ingested: 2026-12-07
repo: google/elephant-goldfish-model
part: egm-lite
version: "0.1.1"
status: in use
tags: [catalog, trial, use-record, kind-plugin, elephant-goldfish-model, egm, egm-lite, diff-review, swift, python, shell, javascript, summary]
summary: "Totals of 28 egm-lite use records from 2026-11-26 to 2026-12-07, each a fresh-reviewer diff review of changes in the owner's private native macOS app (Swift, with Python, shell and a web page): 48 rounds, 387 findings, no round with no finding; about 2.26 million subagent tokens in the 11 records that counted them. Two session logs add 11 rounds without a use record. With the first summary: 45 records, 83 rounds, 572 findings."
---

# Use record summary: egm-lite, 28 more diff reviews on a private native macOS app

- **Tool and part**: google/elephant-goldfish-model, part `egm-lite`, read from a read-only clone at `ef27af6` and never installed. Its rubric and reviewer contract are the same in the `v0.2.0` release ([desk check of 2026-12-07](../../repos/google-elephant-goldfish-model-desk-check-2026-12-07.md)), so these reviews count for 0.2.0 too.
- **How it was read**: as in the [first summary](2026-11-25-egm-lite-private-app-summary.md): Section 4 as a standalone diff review, one fresh general-purpose subagent per round, read-only, given the goal, the privacy rules, the accepted decisions and the full diff; Section 5 triage shown to the owner before any fix. Reviewers were Sonnet for plain logic and Opus for concurrency, privacy and larger diffs.
- **Task, by kind**: changes in a native macOS app in Swift and in its Python, shell and web-page code, from about 80 to about 1360 diff lines per round.
- **Kind of record**: real use with the owner's standing yes. The 28 per-change records are kept in the owner's private repository, as the first 17 are; this summary keeps their totals here. Status after it: `in use`.

## Result

| What | 2026-11-26 to 2026-12-07 | With the first summary |
|---|---|---|
| Use records | 28 | 45 |
| Rounds | 48 (one to seven per record) | 83 |
| Findings | 387 | 572 |
| Rounds with no finding | 0 | 3 |
| Cost | about 2.26 million subagent tokens in the 11 records that counted them; the other 17 did not count | about 42.5 USD for the first 16, tokens since |

- Also run, but kept only in two session logs and not in a use record: 11 rounds on one feature (5 with 48 findings counted, 6 not counted, each with at least one P1 or P2). They are not in the totals above.
- Records with a P0: 5 of 28, among them a privacy leak in a test report pushed to git, and a cloud model that passed an allowlist meant for local models.
- Records with two or more rounds: 8. In one of them a rule lost real text in two rounds running and was tightened each time; in another the round after the fixes still found a P1.
- In 2 records the builder raised a reviewer's P2 to P1 after checking the data; in 1 record the reviewer's proposed fix, tried first, lost a real case and was replaced. Triage before fixing stayed necessary.
- Most records state "no false alarm".
