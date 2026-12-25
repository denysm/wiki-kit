---
title: "Desk check: google/elephant-goldfish-model main at b60338c (after 0.2.0)"
source: https://github.com/google/elephant-goldfish-model/tree/b60338cdfbccfd2783ada25473513f3b2a20ac5f
type: repos
authors: ["Google LLC"]
source_date: 2026-12-22
ingested: 2026-12-25
repo: google/elephant-goldfish-model
kind: plugin
version: "0.2.0"
licence: Apache-2.0
tags: [catalog, desk-check, kind-plugin, elephant-goldfish-model, egm, design-review, claude-code, skills, agents]
summary: "Delta desk check of main at b60338c, 76 commits after the v0.2.0 tag, with no new release and the version still 0.2.0: skills/egm-lite is unchanged; the comprehension persona and the other review personas now take a multi-file scope; a new router skill egm, three format modules with an OpenSpec Change mode that calls the user's openspec CLI, an input preflight, an OpenCode V2 adapter with guard hooks and a developer evaluation harness that calls a Google Cloud endpoint. No hooks or telemetry in the Claude plugin."
sensitivity: internal
derived_by: "model"
id: "repos:b381192bda26"
---

# Desk check: google/elephant-goldfish-model main after 0.2.0

Read from the read-only clone at `$EXTERNAL/elephant-goldfish-model` with `git diff`, `git show` and `git log`: the delta from `95a088f` (tag `v0.2.0`, read by the [desk check of 2026-12-07](google-elephant-goldfish-model-desk-check-2026-12-07.md)) to `origin/HEAD`, commit `b60338cdfbccfd2783ada25473513f3b2a20ac5f`, committed 2026-12-22T16:43:06-05:00. Nothing was checked out, installed, enabled or run. CI, site, tests and most design documents were not read; developer tools and ports were read only in part. Checked 2026-12-25.

## Repository facts

- `plugin.json` at `b60338c`: `"version": "0.2.0"`; `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json` and `.plugin/plugin.json` say the same.
- Releases: `v0.2.0` (latest), `v0.1.1`, `v0.1.0`. Everything below is on `main` and in no release.
- Parts at `b60338c`: 9 skill folders in `skills/` (new: `egm`), the same 10 personas in `agents/`, the same 5 standards, `resources/execution_instructions.md`, new `resources/formats/`, and `egm-in-chat` in `openai/skills/`.

## What changed in the parts the kit uses

### egm-lite: the skill is unchanged

- `git diff 95a088f b60338c -- skills/egm-lite` is empty: `SKILL.md`, its tests and metadata are the same as in `v0.2.0`.
- Around it: `.windsurf/workflows/egm-lite.md` adds that Goldfish review steps require "fresh-context, read-only subagents that receive zero parent history". The kit does not use the Windsurf port.
- Around it: `docs/claude.md`, which `egm-lite` reads in Claude Code, adds one rule: "Never place scratch briefs, drafts, or reports inside `openspec/`".

### comprehension: changed

- `agents/comprehension.md`, REVIEW mode only. It now audits a scope given as `(ActiveScopeFiles, ReadOnlyContextFiles, RelativeRoot)`; "single-file callers pass a single file and optional line range".
- New in the same paragraph: "Keep zero codebase context and evaluate the combined `ActiveScopeFiles` as one coherent specification".
- The paraphrase step covers the combined files; the two paraphrase headings and the Blocker rule for an unparaphrasable section stay.
- A finding's Affected Scope is now `<repo-relative-path> (lines X-Y, <section>)` and concept term.
- The Claude adapter `.claude-plugin/agents/comprehension.md` is unchanged.

## Changes in other existing parts

- `design_critic`: the same scope tuple; the standard's criteria "may be satisfied across the combined `ActiveScopeFiles` rather than in a single file"; new finding location format.
- `structural`: the same scope tuple and location format.
- `style`: the same, plus a "Structured-Syntax Guard" against rewording machine-parsed specification syntax and decision markers.
- `zoom_out`, `inventive_catalyst`, `implementation_readiness`, `codebase_details`: the same scope tuple and location format.
- `synthesizer` (persona and Claude adapter): takes `ScratchDir`, writes nothing inside format-managed specification folders, drops findings on read-only context, report gets a Summary table by severity.
- `bootstrap_orchestrator`: "Do not execute repository-provided code, including formatters and their configuration."
- `egm-bootstrap`: no longer runs a project formatter; a failed scout is re-run once, then the gap is marked "Documentation incomplete" with the uncovered lines and reported with a rerun command.
- `egm-brainstorm`: ends by resolving a format module; publishing or starting a draft follows that format's artifacts.
- `egm-draft`: templates, headers, indexing and validation moved to the active format module.
- `egm-review`: format modules set the review scopes; input preflight; the consolidated report opens with an "Intent Check", and each Blocker and Major needs a citation or the word unverified.
- `egm-review-loop`: multi-file scope, input preflight, format-specific checks; a non-contestable blocking finding cannot be settled without a fix.
- `egm-resolve`: edits stay inside the active scope; `Status: resolved` only when no non-contestable blocking finding remains.
- `egm-drift-report`: each difference needs design and code evidence, a class (`Missing implementation`, `Intentional deviation`, `Unexplained deviation`), a priority and a proposed action; "Do not edit code or design documents."
- `egm-in-chat`: may share an install link, "human-only link; do not fetch it".
- `execution_instructions.md`: new "Input Preflight & Verification" section (inventory and readability of inputs, stop on a missing one); format modules added to bundled paths; question-gate rules shortened.
- `feature-spec-standard`: a rejection by the document's author is valid without an external link. The other four standards are unchanged.
- `docs/harnesses.md`: new "Question Gates" section and more text on the artifact folder.

## New parts

- `egm` (`skills/egm/SKILL.md`): router skill, "Start or resume EGM from the user's task, project context, and available tools."; picks one existing skill, keeps its approval pauses. Its frontmatter sets `disable-model-invocation: true`.
- Format resolver (`resources/formats/resolver.md`): picks `classic` or `openspec` from the target path, the user's words or repo folders; only the two built-in modules may load.
- `classic` module (`resources/formats/classic.md`): the single design file under `docs/designs/` flow, the default; "requires zero external CLIs".
- `openspec` module (`resources/formats/openspec.md`): OpenSpec Change bundles (`lite`, `full`), with the `openspec` CLI, `>=1.2.0, <2.0.0`, and deterministic checks on delta specs.
- OpenCode V2 adapter (`adapters/opencode/plugin/index.ts`, `install.py --interface v2`, `docs/opencode_v2.md`): experimental; a guard plugin that registers the reviewers and checks their dispatch and required reads.
- Windsurf workflow (`.windsurf/workflows/egm.md`): routes to `skills/egm/SKILL.md`.
- Managed Agents evaluation harness (`tools/managed_agents_eval/`): developer tool that runs behavioral scenarios "through Google Cloud Managed Agents"; not in the runtime packaging list.
- `scripts/score_review_evals.py`: "Offline reproducible eval fixture parser, scorer, and dataset recall report."
- `scripts/bump_version.py`: "Set every versioned plugin manifest to the version in a release tag."
- Packaging: `scripts/pack_plugin.py` now ships `resources/formats/*.md` and the `egm` skill, and checks that manifest fields are JSON objects.

## Network and privacy

- Delta searched for `http`, `urlopen`, `urllib`, `requests`, `telemetry`, `curl`, `pip install`, `npm install`, `hooks`.
- At run time, OpenSpec mode only: the parent session runs the user's installed `openspec` with `OPENSPEC_TELEMETRY=0`; `docs/privacy.md` says EGM relies on that flag "rather than sandboxing third-party CLI network calls itself". `classic` mode and `egm-drift-report` never call it.
- New install step, suggested to the user when the CLI is missing: `npm install -g @fission-ai/openspec@^1.2.0`.
- `https://egm.dev/install` is printed on unsupported-harness stops, to be shared and not fetched.
- Developer tool only: `tools/managed_agents_eval/` calls `https://claude.googleapis.com` and the GCE metadata server, reads Google Cloud access tokens and can upload `report.json` to a storage bucket. Live runs need a project, a workspace and a zero-data-retention attestation.
- Hooks: none added to the Claude plugin or its manifests. The OpenCode V2 adapter's plugin uses session, tool and permission hooks; its imports are `node:fs` and `node:path`.
- `docs/privacy.md`: "EGM's runtime declares no MCP server and installs no permission-approval hook."
- Other new `pip install` and `npm ci` lines are in CI workflows.

## Freshness (checked 2026-12-25 through `gh api`)

- `gh api repos/google/elephant-goldfish-model`: `pushed_at` 2026-12-22T21:46:05Z, `archived` false, licence `Apache-2.0`.
- `gh api repos/google/elephant-goldfish-model/releases/latest`: tag `v0.2.0`, published 2026-12-04T01:28:10Z.
- `compare/95a088f...b60338c`: `ahead_by` 76, `behind_by` 0.

## The kit's use

- `egm-lite`: in use; the skill the kit follows is byte-for-byte the `v0.2.0` one, so no re-trial is needed. The only new rule it meets in Claude Code concerns repositories with `openspec/`.
- `comprehension`: in use from the clone at `v0.2.0`. On `main` the persona's REVIEW wording and finding location format changed; a single-file caller still passes one file. Read the new persona once on a real review before moving the card to it.
- The card keeps `v0.2.0` as the version it describes until a release appears; this file describes `main` ahead of that release. On `main`, the card's note that `egm-bootstrap` may run a project's formatter no longer holds.
