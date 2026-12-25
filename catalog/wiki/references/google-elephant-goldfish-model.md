---
title: "google/elephant-goldfish-model"
category: reference
kind: plugin
areas: [designing-something-new, writing-code-with-agents, writing-documents-and-articles]
repo: google/elephant-goldfish-model
version: "0.2.0"
licence: Apache-2.0
desk_checked: 2026-12-25
sources:
  - raw/repos/google-elephant-goldfish-model-desk-check-2026-12-25.md
  - raw/notes/trials/2026-12-25-egm-lite-diff-review-okf-date-only.md
  - raw/notes/trials/2026-12-22-egm-lite-diff-review-okf-exporter.md
  - raw/notes/trials/2026-12-14-egm-lite-diff-review-decimal-and-root.md
  - raw/notes/trials/2026-12-07-egm-lite-private-app-summary.md
  - raw/notes/trials/2026-12-12-egm-lite-private-app-summary.md
  - raw/repos/google-elephant-goldfish-model-desk-check-2026-12-07.md
  - raw/notes/trials/2026-11-25-egm-lite-diff-review-leak-check-and-setup-script.md
  - raw/notes/trials/2026-11-25-egm-lite-private-app-summary.md
  - raw/notes/trials/2026-11-25-egm-lite-diff-review-retired-history-guard.md
  - raw/notes/trials/2026-11-25-egm-lite-diff-review-skill-router-tree.md
  - raw/repos/google-elephant-goldfish-model-desk-check-2026-11-21.md
  - raw/notes/trials/2026-11-21-egm-comprehension-catalog-design-review.md
created: 2026-11-21
updated: 2026-12-25
tags: [catalog, card, area-designing-something-new, area-writing-code-with-agents, area-writing-documents-and-articles, kind-plugin, claude-code, skills, agents, design-review, specifications]
confidence: high
volatility: hot
verified: 2026-12-25
summary: "Agent plugin for designing with full context and reviewing with fresh, context-free reviewer subagents: 8 skills (brainstorm, draft, staged review, review loop, resolve, codebase READMEs, drift report, a light loop for small changes), 10 reviewer personas, 5 document standards, plus a ChatGPT-only same-context skill. No hooks, no telemetry; read from a clone at v0.2.0. The comprehension persona and egm-lite are in use, the standard form is in the kit's card standard, the rest wait for a task."
sensitivity: internal
id: "wiki:e3a1cc956675"
derived_by: "model"
cites: ["notes:0efb86d5c07b", "notes:1137366cc774", "notes:279d04c8d225", "notes:33f6e8b01384", "notes:78e5cbff5620", "notes:9e1ee27ca5f9", "notes:e5f93f0d0f06", "notes:f3aa99de99f6", "notes:fa0c46b4304f", "notes:ffa7c3eba580", "repos:0c1702096504", "repos:53dbd869cac5", "repos:b381192bda26"]
---

# google/elephant-goldfish-model

> An agent plugin (kind `plugin`, licence Apache-2.0, version `0.2.0` read at the tag `v0.2.0`, commit `95a088f`; first read in full at `70406c4`): the "Elephant" drafts with the project's context, "Goldfish" reviewer subagents read the document without the earlier conversation, and the user decides. 8 skills, 10 personas, 5 document standards, and `egm-in-chat` in the OpenAI package; no hooks and no telemetry. Here its parts are read from a clone and the plugin is not installed.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Turn a half-formed idea into an agreed concept brief, challenged by fresh reviewers | `egm-brainstorm` | designing-something-new |
| Write a design document section by section from a brief or notes | `egm-draft` | designing-something-new |
| Review a software design document in stages before building it | `egm-review` | designing-something-new |
| Check that a document can be followed by a reader with no context | `comprehension` | designing-something-new |
| Act on review findings: contest with evidence, escalate, or fix | `egm-resolve` | designing-something-new |
| Review a project proposal with the Heilmeier questions | `heilmeier-standard` | designing-something-new |
| Review a card, article or other document against your own written standard | `egm-review-loop` | writing-documents-and-articles |
| Write a quality bar for a kind of document that a fresh reviewer can check | Standard form (shared by the five standards) | writing-documents-and-articles |
| Strip hype, filler and uncalibrated claims from prose | `style` | writing-documents-and-articles |
| Check that a plan leaves no design choice to the implementer | `implementation_readiness` | writing-code-with-agents |
| Document an existing code tree folder by folder | `egm-bootstrap` | writing-code-with-agents |
| Find where code has drifted from its design documents | `egm-drift-report` | writing-code-with-agents |
| Make a small change or bug fix with a checklist and a fresh diff review | `egm-lite` | writing-code-with-agents |

## Run it here

- **Clone**: `git clone --branch v0.2.0 https://github.com/google/elephant-goldfish-model $EXTERNAL/elephant-goldfish-model`, read-only. This card read the tag `v0.2.0` (commit `95a088f`); `egm-lite` is in this release. An older clone: `git fetch --tags && git checkout v0.2.0`.
- **Version**: `0.2.0` (manifest and release, 2026-12-04). `main` at `b60338c` (2026-12-22) is 76 commits ahead with no release and the same manifest version; the desk check of 2026-12-25 lists its changes: `egm-lite` unchanged, `comprehension` reworded, a router skill and format modules added. Before relying on this card: `gh api repos/google/elephant-goldfish-model --jq .pushed_at` and `gh api repos/google/elephant-goldfish-model/releases/latest --jq .tag_name`.
- **Read**: `skills/<skill>/SKILL.md`, reading `${CLAUDE_PLUGIN_ROOT}` as `$EXTERNAL/elephant-goldfish-model`. For a reviewer, spawn a general-purpose subagent told to read `agents/<persona>.md` first, as the skills allow; tell it to stay read-only and pass only the target, persona and standard paths. One skill runs another by reading its `SKILL.md` in the same thread.
- **In use**: `comprehension` at `0.2.0` (persona unchanged since `70406c4`), read from the clone, as a fresh reviewer of a design document and its sample card against the kit's card standard. The catalog design plans the same review for each new card. `egm-lite` at `0.2.0` (re-read at `ef27af6` on 2026-11-24: #511, standalone diff reviews resolve in chat with no checklist; at `v0.2.0` only the Codex/ChatGPT preamble and a logo field changed, rubric and reviewer contract unchanged), read from the clone and followed by hand, with fresh general-purpose subagents as Goldfish reviewers: Section 4 on an existing diff, then Section 5 triage and `exec`.
- **Switch off**: nothing. `docs/privacy.md` names no telemetry endpoint and no network call was found in skills, personas or resources; the analytics in `site/` belong to the website, not the plugin. `egm-bootstrap` may run a project's formatter, which can reach a package registry (on `main` it no longer does). On `main`, OpenSpec mode runs the user's own `openspec` CLI with `OPENSPEC_TELEMETRY=0` and, when it is missing, suggests an `npm install -g`; `classic` mode calls nothing.
- **Do not install**: the plugin (`claude plugin install egm@egm`) in any scope; a real install waits for the user's yes. It has no hooks. To see its read-only adapters work, run one session `claude --plugin-dir <copy>` on a uniquely named copy from a scratch folder.

## What's inside

Parts: 8 skills, 10 personas in `agents/` (Claude adapters in `.claude-plugin/agents/`), 5 standards and their shared form, the shared execution instructions; since `v0.2.0` also `egm-in-chat` in the OpenAI package. No hooks, no `commands/`. Other ports are not listed.

| Part | What it does | Status | Without plugin | Check when |
|------|--------------|--------|----------------|------------|
| `egm-brainstorm` | Open questions over several turns, then seven reviewer lenses in parallel; writes and refines `concepts_brief.md`, can publish it as an RFC. | candidate | Works; reviewers become general-purpose subagents reading their persona. Needs a subagent tool. | Try it on an idea with open scope, beside superpowers `brainstorming`; compare questions and cost. |
| `egm-draft` | Writes `design_draft.md` section by section with an approval gate after each; checks the draft against the brief before saving to `docs/designs/`. | candidate | Works; no subagents. Loads the execution instructions. | Try it when a brief or notes must become a design document for a code repo. |
| `egm-review` | Five stages on a design doc: zoom out, comprehension, critic, zoom out again, implementation readiness; interactive or one consolidated report. | candidate | Works with general-purpose reviewers, minus the adapters' read-only tools and `omitClaudeMd`: say both in each prompt. | Try it on the next design document for a code repo before planning. |
| `egm-review-loop` | Chosen reviewers against chosen standards (a path to your own works), round after round until two clean rounds. | candidate | As `egm-review`. | Try it when a non-software document needs a standard-based review by more than one reviewer. |
| `egm-resolve` | Sorts findings into contest (with evidence), escalate, fix, decline; writes `goldfish_review_report.md`; applies approved edits. | candidate | Works; run it in the session that wrote the document. | Try it with the first `egm-review-loop` run. |
| `egm-bootstrap` | Writes a `README.md` contract (interfaces, invariants, side effects) per folder of a code tree; asks before more than 15 subdirectories; no code edits, no commits. | candidate | Works; needs a shell and write access, subagents for large trees. | Try it on a script repo with undocumented folders, `target_filename` set; re-read first, upstream changed it after the clone. |
| `egm-drift-report` | Compares each design doc or README in a folder with the code; lists only divergences. | candidate | Works; no subagents. | Try it on design docs whose code has moved on. |
| `egm-lite` | Small-change loop: critique, checklist, fresh spec review, `exec`, fresh diff review, resolution. First released in `v0.2.0`. | in use | Works; subagents for the reviews, git for the diff. | Without the plugin the reviewers still load the user's own instruction file; write the checklist to the working directory as the Claude guide asks. |
| `comprehension` | Naive reader: paraphrases what the document proposes, then flags undefined project terms, assumed steps, vague explanations; an unparaphrasable section is a Blocker. | in use | Works as a general-purpose subagent reading the persona; tell it to stay read-only. | Re-check the persona file on a release after `0.2.0`: on `main` its REVIEW mode takes a multi-file scope (a single file still works) and a new finding location format. |
| `design_critic` | Hostile critic: gaps against the standard, unbacked assumptions, unmitigated risks. | candidate | Works as a general-purpose subagent reading the persona. | Try it with `feature-spec-standard` on a design with cost or scale claims. |
| `structural` | Heading hierarchy, required sections from the standard, Markdown and link form. | candidate | Same. | Try it with the card standard on a new card, beside `comprehension`. |
| `style` | Copy editor: hyperbole, jargon, filler, subjective praise, uncalibrated claims. | candidate | Same. | Try it on an article or README before publishing. |
| `zoom_out` | Skeptical architect: YAGNI, reuse found by code search, premature detail. | candidate | Same; needs the repo to search. | Try it on a plan that adds a module. |
| `inventive_catalyst` | TRIZ lens: trade-offs accepted as unavoidable, patterns with their own costs. | candidate | Same. | Try it on a design trading speed for cost. |
| `implementation_readiness` | The engineer who will write the code: flags every choice left to the implementer. | candidate | Same. | Try it on a plan before an agent executes it. |
| `codebase_details` | Doc against code: missing logic, undocumented constants; a contradiction with the code is a Blocker. | candidate | Same; needs the source files. | Try it on a README that describes a script. |
| `synthesizer` | Spawns reviewers in parallel, deduplicates, writes one report with a status per reviewer. | candidate | Needs a subagent that can spawn subagents; else reviewers are dispatched directly. | Try it when one review runs three or more reviewers. |
| `bootstrap_orchestrator` | Partitions a code tree and coordinates `egm-bootstrap` workers. | candidate | Used only through `egm-bootstrap`. | Read with `egm-bootstrap`. |
| `feature-spec-standard` | Bar for a feature spec: problem, goals, trade-offs; alternatives with reasons are mandatory; risks stated. | candidate | Plain text; pass it as a path. | Try it with `design_critic` on the next design doc. |
| `heilmeier-standard` | Heilmeier Catechism: objectives without jargon, state of the art, what is new, impact, risks, cost, timeline, exams. | candidate | Plain text. | Try it on a project proposal before it goes out. |
| `implementation-readiness-standard` | Bar for a plan: zero design choices left, buildable phases, exact files, test plan. | candidate | Plain text. | Try it on a multi-step plan before execution. |
| `re-implementation-standard` | Bar for documenting code so a fresh reader could rewrite it without guessing. | candidate | Plain text. | Try it on a README written by `egm-bootstrap`. |
| `zoom-out-standard` | Bar for a high-level design: context, root problem, simplicity, no weeds, reuse. | candidate | Plain text. | Try it with `zoom_out` on a plan that adds a component. |
| Standard form (shared by the five standards) | One line on what the bar is for, a Core Principle naming the fresh reader who must succeed, named rules. | method taken | Plain text. The kit's `docs/catalog-card-standard.md` is written in this form. | Re-read when a release adds or reshapes the standards. |
| `egm-in-chat` | ChatGPT web and desktop only (OpenAI package): brainstorm, plan or document review in the same chat, no shell, no independent reviewers; ends with "Same-context review, not independent." and answers Decision, Blockers, Fix while proceeding, Smallest next step. | candidate | Not a Claude Code skill; its text can be read as a prompt. | Only for a kit user on ChatGPT without a shell; in Claude Code a fresh-subagent review does more. |
| `execution_instructions.md` | Rules for design skills: no production code, a consensus gate per step, one question at a time, stop on a contradiction. | candidate | Plain text; `egm-draft` loads it. | Read with `egm-draft`. |
| `egm` | On `main` only, no release yet: a router skill that picks one existing EGM skill for the task and follows it, keeping its approval pauses; the model does not invoke it on its own (`disable-model-invocation: true`). | candidate | Works as read text from the clone. | Try when a task does not say which EGM skill fits, after a release ships it. |
| format resolver, `classic` and `openspec` modules (`resources/formats/`) | On `main` only: the resolver picks a module for the design and review skills; `classic` is one design file under `docs/designs/` and "requires zero external CLIs"; `openspec` writes OpenSpec Change bundles and checks them with the `openspec` CLI `>=1.2.0, <2.0.0`. | candidate | `classic`: plain text; `openspec`: a shell and the user's `openspec` CLI. | Try `openspec` mode on a change in a repository that already uses OpenSpec, after a release. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-11-21 | Review of a tool-catalog design document and its sample card against a card standard | `comprehension` | Real use, persona read from the clone, not as a plugin: one Blocker and four Major findings; one fix pass then made the card pass all 29 checks. | 81753 tokens | [use record](../../raw/notes/trials/2026-11-21-egm-comprehension-catalog-design-review.md) |
| 2026-11-22 to 2026-11-25 | 17 diff reviews of small changes in a private native macOS app (Swift, with Python and shell scripts) | `egm-lite` | Real use: 35 rounds, 185 findings, 3 rounds with no finding; in several, the second round caught a defect the first round's fixes had brought in. The per-change records are kept in the owner's private repository. | about 42.5 USD | [summary record](../../raw/notes/trials/2026-11-25-egm-lite-private-app-summary.md) |
| 2026-11-25 | Two diff-review rounds on a leak check's new flags, two pre-push hooks and a bash setup script, across two repositories | `egm-lite` | Real use: 9 findings (4 P1: a hook that checked only HEAD, an ignore-file append that un-ignored `.env`, repeated appends, a folder copied into), 8 fixed, 1 contested; round 2 confirmed all and found 2 P2 caused by the fixes (a push to a new remote always refused; a private name carried into other repositories). | 166681 tokens, about 1.9 USD | [use record](../../raw/notes/trials/2026-11-25-egm-lite-diff-review-leak-check-and-setup-script.md) |
| 2026-11-25 | Four diff-review rounds on a leak-check rule that keeps a rewritten history's dropped files, lines and old commits out | `egm-lite` | Real use: 7, 6, 5, then 1 findings; P1s in rounds 1 to 3 (a new branch, re-authored content, paths with a space or quotes); round 4 passed at the P1 bar. One P1 lies outside any in-repository check and was covered by host rules and resetting old clones. | 407923 tokens, about 5.5 USD | [use record](../../raw/notes/trials/2026-11-25-egm-lite-diff-review-retired-history-guard.md) |
| 2026-11-26 to 2026-12-07 | 29 more diff reviews of changes in the same private native macOS app (Swift, with Python, shell and a web page) | `egm-lite` | Real use: 62 rounds, 491 findings, no round with no finding; 5 records with a P0 (among them a privacy leak in a test report and a cloud model passing a local-only allowlist). With the first summary: 46 records, 97 rounds, 676 findings. Reviews at `ef27af6` hold for `v0.2.0` (same rubric and contract). | about 2.26 million subagent tokens in the 11 records that counted them | [summary record](../../raw/notes/trials/2026-12-07-egm-lite-private-app-summary.md) |
| 2026-12-08 to 2026-12-12 | 16 more diff reviews of changes in the same private native macOS app (Swift, with Python and shell) | `egm-lite` | Real use: 27 rounds, 150 findings in the 23 rounds that state a count, at least 21 P1, no P0, no round with no finding; all 7 rounds on earlier fixes found something again. | about 50,000 to 172,000 subagent tokens a round where counted | [summary record](../../raw/notes/trials/2026-12-12-egm-lite-private-app-summary.md) |
| 2026-12-14 | One diff-review round on a number normaliser, a wiki root finder and four runbook rules | `egm-lite` | Real use: 2 findings, both P2, both fixed with tests | 69470 subagent tokens | [use record](../../raw/notes/trials/2026-12-14-egm-lite-diff-review-decimal-and-root.md) |
| 2026-12-22 | Two diff-review rounds on a new exporter from a knowledge-base topic to an open Markdown format, its test and a CI step | `egm-lite` | Real use: 16 findings, then 3 on the fixes; P0 privacy leaks of left-out files in both rounds, which the first tests had missed; 16 fixed with tests, 3 contested; no third round | 88214 and 74852 subagent tokens | [use record](../../raw/notes/trials/2026-12-22-egm-lite-diff-review-okf-exporter.md) |
| 2026-12-25 | One diff-review round on a new timestamp warning of a bundle checker and its test | `egm-lite` | Real use: 3 findings, 1 P1 (an impossible date got two contradictory findings), 2 P2 test gaps; all fixed with tests | 60960 subagent tokens | [use record](../../raw/notes/trials/2026-12-25-egm-lite-diff-review-okf-date-only.md) |
| 2026-11-25 | One diff-review round on a skill router turned from a flat list of method packages into a tree with a map script and a CI check | `egm-lite` | Real use: 9 findings (2 P1: a crash on a Windows code page, a package that vanished from routing when its division had no parent row), all fixed after the owner's triage; no second round. | 130736 tokens, about 2.1 USD | [use record](../../raw/notes/trials/2026-11-25-egm-lite-diff-review-skill-router-tree.md) |

## Verdict

No verdict for the repository as a whole: its parts are read from the clone one by one, and the plugin is not installed (it has no hooks or telemetry, so that is a rule of the kit, not a risk found here). One persona is in real use as a fresh reviewer, the form of its standards shaped the kit's card standard, and the other parts are candidates for design and code-review tasks. `main` ahead of that release leaves `egm-lite` as it is, so its use goes on; the reworded `comprehension`, the router and the format modules wait for a release. Revisit when a release after `0.2.0` appears (re-check `comprehension` and `egm-lite` first), or when a design document for a code repo needs a staged review.

## See Also

- [[area-designing-something-new|Designing something new]] ([Designing something new](../topics/area-designing-something-new.md)): area page; brainstorm, draft, staged review
- [[area-writing-code-with-agents|Writing code with agents]] ([Writing code with agents](../topics/area-writing-code-with-agents.md)): area page; drift report, codebase READMEs, small-change loop
- [[area-writing-documents-and-articles|Writing documents and articles]] ([Writing documents and articles](../topics/area-writing-documents-and-articles.md)): area page; review loop with your own standard, style
- [[obra-superpowers|obra/superpowers]] ([obra/superpowers](../references/obra-superpowers.md)): design by interview, the other design method in the seed
- [[fission-ai-openspec|Fission-AI/OpenSpec]] ([Fission-AI/OpenSpec](../references/fission-ai-openspec.md)): living specs when a design must outlive the code

## Sources

- [Desk check: google/elephant-goldfish-model main at b60338c (after 0.2.0)](../../raw/repos/google-elephant-goldfish-model-desk-check-2026-12-25.md): delta from `v0.2.0` to `main`; `egm-lite` unchanged, `comprehension` and other personas take a multi-file scope, new router skill and format modules, OpenSpec CLI calls, no new hooks or telemetry in the Claude plugin.
- [Desk check: google/elephant-goldfish-model 0.2.0](../../raw/repos/google-elephant-goldfish-model-desk-check-2026-12-07.md): delta from the parts read before to `v0.2.0`; personas and standards unchanged, `egm-lite` preamble only, new `egm-in-chat`, no new network call.
- [Desk check: google/elephant-goldfish-model 0.1.1](../../raw/repos/google-elephant-goldfish-model-desk-check-2026-11-21.md): every part read from the clone, freshness through the GitHub API, the kit's use of it.
- [Use record: comprehension persona, reviewing a catalog design document](../../raw/notes/trials/2026-11-21-egm-comprehension-catalog-design-review.md): the real use behind `comprehension` being in use and the Tried row.
- [Use record: egm-lite, one diff-review round on a new timestamp warning](../../raw/notes/trials/2026-12-25-egm-lite-diff-review-okf-date-only.md): 3 findings, 1 P1, all fixed.
- [Use record: egm-lite, two diff-review rounds on an exporter to an open format](../../raw/notes/trials/2026-12-22-egm-lite-diff-review-okf-exporter.md): 16 then 3 findings, privacy leaks in both rounds, all fixed or contested.
- [Use record: egm-lite, one diff-review round on a number normaliser and a root finder](../../raw/notes/trials/2026-12-14-egm-lite-diff-review-decimal-and-root.md): 2 P2 findings, both fixed.
- [Use record summary: egm-lite, 16 more diff reviews on the same private app](../../raw/notes/trials/2026-12-12-egm-lite-private-app-summary.md): totals for 2026-12-08 to 2026-12-12 (27 rounds, 150 findings counted, at least 21 P1).
- [Use record summary: egm-lite, 29 more diff reviews on the same private app](../../raw/notes/trials/2026-12-07-egm-lite-private-app-summary.md): totals for 2026-11-26 to 2026-12-07 (62 rounds, 491 findings) and with the first summary (46 records, 97 rounds, 676 findings).
- [Use record summary: egm-lite, 17 diff reviews on a private native macOS app](../../raw/notes/trials/2026-11-25-egm-lite-private-app-summary.md): totals of the per-change records kept in the owner's private repository; the source of `egm-lite` being in use and of its re-read at `ef27af6`.
- [Use record: egm-lite, two diff-review rounds on a leak check, two hooks and a setup script](../../raw/notes/trials/2026-11-25-egm-lite-diff-review-leak-check-and-setup-script.md): 9 then 2 findings; round 2 caught defects the fixes introduced.
- [Use record: egm-lite, four diff-review rounds on a rule against a rewritten history coming back](../../raw/notes/trials/2026-11-25-egm-lite-diff-review-retired-history-guard.md): 7, 6, 5, then 1 findings; probes on throwaway clones and a real rewrite.
- [Use record: egm-lite, one diff-review round on a skill router turned into a tree](../../raw/notes/trials/2026-11-25-egm-lite-diff-review-skill-router-tree.md): 9 findings, all fixed after triage, cost of the round.
