---
title: "Desk check: google/elephant-goldfish-model 0.2.0 (tag v0.2.0 at 95a088f)"
source: https://github.com/google/elephant-goldfish-model/tree/v0.2.0
type: repos
authors: ["Google LLC"]
source_date: 2026-12-04
ingested: 2026-12-07
repo: google/elephant-goldfish-model
kind: plugin
version: "0.2.0"
licence: Apache-2.0
tags: [catalog, desk-check, kind-plugin, elephant-goldfish-model, egm, design-review, claude-code, skills, agents]
summary: "Delta desk check of the v0.2.0 release against the parts read on 2026-11-21 (main at 70406c4) and the egm-lite re-read at ef27af6: personas, standards, the Claude guide and the privacy note unchanged; egm-lite and the other seven skills change only their Codex/ChatGPT preamble and add a logo field; the omp path note moved to the harness docs; a new ChatGPT-only skill egm-in-chat (same-context review); no hooks, no telemetry, no new network call. The parts in use stay in use at 0.2.0."
sensitivity: internal
id: "repos:0c1702096504"
derived_by: "model"
---

# Desk check: google/elephant-goldfish-model 0.2.0

Read from the read-only clone at `$EXTERNAL/elephant-goldfish-model`, checked out at the annotated tag `v0.2.0` (tag object `7b3598e`, commit `95a088f4348798a1e0053d026d27d9b4b81ec613`, committed 2026-12-04T00:57:41Z). This is a delta check: the full reading of every part is the [desk check of 2026-11-21](google-elephant-goldfish-model-desk-check-2026-11-21.md) at `70406c4`; `egm-lite` was re-read at `ef27af6` (2026-11-23) for the kit's use. Here every change between those commits and `v0.2.0` was read with `git diff`. Nothing was installed or enabled. Checked 2026-12-07. Version read by this desk check: 0.2.0 (tag `v0.2.0`).

## Repository facts

- `plugin.json`: `"version": "0.2.0"`; the same version is in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json` and `.plugin/plugin.json` (`docs/releases.md` requires them to match). The OpenAI section drops `"requires_local_executor": true` and describes a ChatGPT web and desktop package.
- `docs/releases.md`, section "Launch v0.2.0 on OpenAI": the release "includes engineering `egm-lite` (merged in #438) and adds document-first `egm-in-chat`". So `egm-lite` is now in a release; it was only on `main` at `v0.1.1`.
- 21 commits from `ef27af6` to `v0.2.0`: ChatGPT web support (#435, #464), a proposed OpenCode V2 reviewer guard (#585, design only), a proposed context-aware `/egm` router (#474, design doc "Status: Proposed; maintainer scope approval is pending"), ZCode install notes (#541), packaging and install clean-up on failure (#580, #581), logo metadata in skill frontmatter (#588), the omp path note moved out of the core skills (#565), CI workflow changes, docs alignment.
- Parts in `v0.2.0`: the same 8 skill folders in `skills/`, the same 10 personas in `agents/`, the same 5 standards; new `openai/skills/egm-in-chat/` (SKILL.md, a test, scenarios, an icon). No `hooks/` folder, no hook in any manifest, no `commands/` folder.

## What changed in the parts the kit uses

- `agents/` (all 10 personas, `comprehension` among them), `resources/document_standards/`, `docs/claude.md`, `docs/privacy.md`: no change between `70406c4` and `v0.2.0` (`git diff --stat` is empty for them). `.claude-plugin/plugin.json` changes only its version.
- `skills/egm-lite/SKILL.md` (from `ef27af6`): two edits. The frontmatter gets `metadata: logo: assets/icon.svg`. The Codex line becomes "In Codex or ChatGPT, apply [Codex integration](../../docs/codex.md) preflight before each phase. Stop and report if unreadable." The Claude Code line, the phases, the Diff Review Rubric (thread and state safety, boundary conditions, test coverage, YAGNI, contract and tags), the binary LGTM contract and the Section 5 triage (`PROPOSE FIX` / `CONTEST`, `[X] [PY]` numbering) are unchanged.
- The other seven skills get the same two edits; `egm-review` and `egm-bootstrap` also lose their inline omp path note.
- `resources/execution_instructions.md`: the omp bullet is removed; a general line is added: "Pass spawned subagents the resolved absolute paths of their persona file and standard when `<plugin-root>` is known." The kit's practice (a general-purpose subagent told to read `agents/<persona>.md` by absolute path) already does this.

## New part

- `egm-in-chat` (`openai/skills/egm-in-chat/SKILL.md`, in the OpenAI package only): a "lightweight, document-first EGM brainstorm, plan, or proposal review in ChatGPT on web or desktop", which "Requires no shell or independent reviewers". It must end its critique with "Same-context review, not independent." and reply in the order Decision, Blockers, Fix while proceeding, Smallest next step. It is not a Goldfish review; in Claude Code the kit's fresh-subagent reviews do more.

## Network and privacy

- `git diff ef27af6 v0.2.0` over `skills/`, `agents/`, `resources/`, `openai/`, `scripts/` and `adapters/`: no added URL other than the Apache licence link, and no `curl`, `fetch`, `requests`, `urllib`, telemetry or analytics. New network-facing code is in `.github/` (CI workflows and a script that reports pull requests with unsigned CLAs), which runs on GitHub, not on the user's machine.

## Freshness (checked 2026-12-07 through `gh api` and `git fetch`)

- `gh api repos/google/elephant-goldfish-model`: `pushed_at` 2026-12-07T14:12:40Z, licence `Apache-2.0`.
- `gh api repos/google/elephant-goldfish-model/releases/latest`: tag `v0.2.0`, published 2026-12-04T01:28:10Z.
- `main` is at `ca1b27a` (2026-12-07), 33 commits after `95a088f`. Between `v0.2.0` and `main`, `skills/`, `agents/`, `resources/` and `.claude-plugin/` change only in `skills/egm-bootstrap/` (missing scout coverage reported, a worker-return schema, test scenarios); the rest is docs, CI, site dependencies and proposals (Muse session routing in preambles #538, native OpenSpec integration #450). `egm-lite` and the personas are the same on `main` as in `v0.2.0`.

## The kit's use

- `egm-lite`: in use since 2026-11-22, read from the clone and followed by hand with fresh general-purpose subagents as Goldfish reviewers (Section 4 on an existing diff, Section 5 triage). Reviews run while the clone was still at `ef27af6` used the rubric and contract that `v0.2.0` holds, so they stand.
- `comprehension`: in use since 2026-11-21; the persona file is byte-for-byte the one read then.
- Verdict of this check: no re-trial needed; both parts stay `in use` at 0.2.0. `egm-in-chat` is a `candidate` only for a kit user on ChatGPT without a shell.
