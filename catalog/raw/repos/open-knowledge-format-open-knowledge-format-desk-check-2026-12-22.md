---
title: "Desk check: open-knowledge-format/open-knowledge-format, OKF v0.3"
source: https://github.com/open-knowledge-format/open-knowledge-format/blob/527e81aff559/SPEC.md
type: repos
authors: ["Open Knowledge Format contributors"]
source_date: 2026-11-18
ingested: 2026-12-22
repo: open-knowledge-format/open-knowledge-format
kind: pattern
version: "0.3"
licence: Apache-2.0
tags: [catalog, desk-check, kind-pattern, okf, open-knowledge-format, knowledge-base, export-format, frontmatter, provenance]
summary: "Open Knowledge Format v0.3 read at commit 527e81aff559 from a temporary clone, with the v0.3 and v0.2 announcement posts: a directory of Markdown files with YAML frontmatter where type is the only required key; provenance, trust, lifecycle and freshness fields; one path rule (relative to the file, or / from the bundle root); wikilinks are not links; index.md and log.md reserved; x- extension keys. The repository's okf-generate and okf-consume skills and their validate.py and scan.py were read, not installed or run; both scripts need PyYAML."
sensitivity: internal
derived_by: "model"
id: "repos:456dd15c34b9"
---

# Desk check: open-knowledge-format/open-knowledge-format, OKF v0.3

Read from a temporary clone in a session scratch folder, checked out at commit `527e81aff55992be21507e97004286789126f88c` (committed 2026-11-18, "Update SPEC.md"); the clone was deleted after the session. The skills `okf-generate` and `okf-consume` were only read: not installed, and their scripts were not run. The two announcement posts were read through a web page reader on 2026-12-22. Checked 2026-12-22. Version read by this desk check: 0.3.

## Repository facts

- `SPEC.md` opens with "**Version 0.3**" and: "The format is intentionally minimal: a directory of Markdown files with YAML frontmatter. OKF has no schema registry, no central authority, and no required tools." It is 943 lines.
- `LICENSE.md`: the Apache License, Version 2.0. `gh api` reports `Apache-2.0`. Contributions need a Contributor License Agreement (`CONTRIBUTING.md`).
- `README.md`: OKF is a "universal, vendor-neutral format for representing knowledge as plain markdown files with YAML frontmatter"; the reference agent is "a proof of concept demonstrating one way to produce OKF bundles automatically".
- Folders: `SPEC.md`, `skills/` (`okf-generate`, `okf-consume`, plugin manifests for Claude Code, Codex and Antigravity), `src/reference_agent/` (the agent, a static viewer), `bundles/` (`crypto_bitcoin`, `ga4`, `stackoverflow`, `acme_retail`), `samples/`, `connectors/gcp-knowledge-catalog.md`, `tests/`.
- `pyproject.toml` dependencies of the reference agent: `google-adk>=2.0`, `google-cloud-bigquery>=3.20`, `pyyaml>=6.0`, `pydantic>=2.0`, `markdownify>=0.11`. README "Credentials": BigQuery with a billing project ("the caller's project is billed for query bytes") and a Gemini API key or Vertex AI.

## Freshness (checked 2026-12-22 through `gh api` and the clone)

- `gh api repos/open-knowledge-format/open-knowledge-format`: created 2026-10-07T10:56:36Z, `pushed_at` 2026-12-15T17:09:59Z, licence Apache-2.0, not archived.
- Releases: 0. Tags: none.
- Commits touching `SPEC.md`: `527e81aff559` 2026-11-18T17:00:25Z "Update SPEC.md", `f097ae8ef309` 2026-11-18T16:59:25Z "Update SPEC.md", `9506f310ed17` 2026-10-23T22:46:31Z "Update to OKF v0.3: spec, example bundles, and tooling".
- Default branch head on 2026-12-22: `dfef2d1` (2026-12-09, a merged pull request that adds an "OKF + Apache Ossie use case"). `git diff 527e81aff559 origin/HEAD -- SPEC.md skills/` is empty: the spec and the skills did not change after the commit read.

## Announcements

Read through a web page reader, which returned a summary with short quotes; the quotes below were not compared with the pages character by character.

- "Introducing OKF v0.3", Google Cloud blog, dated November 19, 2026, by two Google Cloud tech leads. It calls OKF "an open specification that provides plain markdown and YAML to give agents the context they need." New in v0.3, as the post lists it: a conformance section with RFC 2119 keywords; YAML 1.2, CommonMark with GFM tables and footnotes, RFC 3339 timestamps; a `.md` file with no `type` is skipped; only current verifications count; actor forms `<producer>/<version>` and `<scheme>:<id>` with `team:`; bundle metadata (`okf_version`, `title`, `description`, `license`) in the root `index.md`; `superseded_by`; paths relative to the containing file; `x-` keys. Quotes: "`type` is still the only required field, and your existing bundles keep working."; "Future OKF versions will never define keys that start with x-"; "Before 1.0, minor versions may include breaking changes". The post says OKF moves from the Google Cloud Platform organisation to the standalone `open-knowledge-format/open-knowledge-format`.
- "OKF v0.2 adds trust signals", Google Cloud blog, dated July 25, 2026, same authors: `sources`, `generated`, `verified`, `status`, `stale_after`, the Attested Computation type; "`timestamp` is superseded by `generated.at`"; "OKF records the signals, not a credibility score."
- Neither post states a licence for the specification text; the repository licence is Apache-2.0.

## Main ideas of the specification (the parts of this pattern)

- **Bundle and concepts** (sections 2, 3): a bundle is a directory tree; a concept is a `.md` file that is not reserved and "has frontmatter with a non-empty `type`". A `.md` file without frontmatter or `type` "is not a concept. Consumers skip it. It does not affect conformance. Validators SHOULD warn about it." A file whose name does not end in `.md` is an asset. Names starting with `.` are not part of the bundle; symbolic links out of the root are not followed. The concept ID is the path without `.md`.
- **Frontmatter syntax** (section 4): "The frontmatter MUST parse as a YAML 1.2 mapping with the core schema." "Producers MUST NOT write duplicate keys." Producers should quote values that look like numbers or booleans, for example `okf_version: "0.3"`.
- **Core fields** (section 4.1): "`type` is the only key that is always required." Optional `title`, `description` (one sentence), `resource` (canonical URI of the asset), `tags` (a list). Consumers must accept unknown types.
- **Extension keys** (section 4.1): producers may add keys at any level; consumers must not reject them; "Future OKF versions will not define keys that start with `x-`. Producers SHOULD name their own keys `x-<producer>-<name>`".
- **Provenance** (section 5.1): `sources` entries with a required `resource` (an absolute URL, a path in the bundle, or a scope descriptor such as `all queries in BigQuery project X`), optional `id`, `title`, and the signals `author`, `usage_count`, `last_modified`; `usage_window`. Claims cite sources by footnotes whose label is a `sources[].id`.
- **Trust** (sections 5.2, 5.3): `generated` (`by` required, `at` = last meaningful change) and `verified` events (`by` and `at`). A verification counts only when its `at` is not earlier than `generated.at`; only a `human:` actor gives the human-reviewed tier. "Producers SHOULD use the date-time form for `generated.at` and `verified[].at`".
- **Lifecycle** (section 5.4): `status` is `draft`, `stable` or `deprecated`; "When `status` is absent, the value is `stable`. A value that is not in this list is not `stable`." `superseded_by`, one path, "has a meaning only with `status: deprecated`".
- **Freshness** (section 5.5): `stale_after`, an absolute instant; an unparsable value is never fresh.
- **Links and paths** (section 6): a value with a URI scheme is a URL; a value starting with `/` "resolves from the bundle root"; "Any other value resolves from the directory of the file that contains it." A value resolving outside the root is external and is not read from disk. Spaces must be percent-encoded; paths are case-sensitive. "Other syntaxes, for example `[[wikilinks]]`, are not links in OKF." "Consumers MUST accept broken links." Path fields: `resource`, `sources[].resource`, `computation`, `executor.resource`, `attester.resource`, `superseded_by`.
- **Actors** (section 7): `<producer>/<version>` for agents and tools, `<scheme>:<id>` for others, with `human:`, `team:`, `process:`; "Consumers MUST accept other schemes and treat them as non-human."
- **Index files** (section 8): `index.md` may sit in any folder and lists its entries under headings, `* [Title](url) - description`; "An index file in a subdirectory has no frontmatter." The root `index.md` may carry `okf_version`, `title`, `description`, `license` (SPDX or a path); "Producers SHOULD put a bundle-root `index.md` with `okf_version` in each bundle."
- **Log files** (section 9): `log.md`, dated `YYYY-MM-DD` headings, newest first, no frontmatter.
- **Attested computations** (section 10): a concept `type: Attested Computation` with `runtime`, `parameters`, `computation`, `executor`, `attester`; the agent may only fill parameters.
- **Conformance** (section 11): a bundle conforms when every frontmatter block parses as a YAML mapping and `index.md` and `log.md` follow sections 8 and 9; consumers must not reject a bundle for missing optional fields, unknown types or keys, broken links or missing `index.md` files.
- **Versioning** (sections 12, 13): before 1.0 a minor version may break; v0.3 lists two breaking changes against v0.2 (paths relative to the file; only current verifications count), each with a fallback.

## Tools in the repository

- **`okf-generate` skill** (`skills/okf-generate/`, `metadata.version` "0.1.0", `license: Apache-2.0`): writes, migrates and validates bundles. Rules read: "Write only what a source supports."; "Do not claim a verification that did not occur."; `generated.by` is `<tool>/<model>`; links in the body relative to the file; path fields with a leading `/` (the spec allows both forms); no frontmatter in an `index.md` below the root or in `log.md`. References: `frontmatter.md`, `templates.md`, `migration.md`, `attested-computations.md`.
- **`validate.py`** (in `okf-generate`, 605 lines): errors `E002` to `E007` and warnings and infos by section, for example `W115` "link target ... is not in the bundle", `W116` for a path field, `W120` for a `.md` file that is not a concept, `W125` for a missing root `okf_version`. It stops with "validate.py needs PyYAML. Install it with: pip install pyyaml" when PyYAML is missing.
- **`okf-consume` skill** (`skills/okf-consume/`, `metadata.version` "0.1.0"): answers from a bundle and reports trust tier, status, freshness and attestation; "This skill only reads a bundle."
- **`scan.py`** (in `okf-consume`, 346 lines): lists concepts with trust and freshness from frontmatter; also needs PyYAML.
- **Plugin manifest** `skills/.claude-plugin/plugin.json`: name `okf`, version `0.1.0`. README install route: `/plugin marketplace add open-knowledge-format/open-knowledge-format` then `/plugin install okf@open-knowledge-format`. Not used.
- **Reference agent** (`src/reference_agent/`): produces bundles from BigQuery datasets and web pages with a Gemini model; not read beyond the README.
- **Viewer** (`src/reference_agent/viewer/`): a static graph view of a bundle (`viz.html`); not read beyond the README.
- **Knowledge Catalog connector** (`connectors/gcp-knowledge-catalog.md`): pushes a bundle into a Google Cloud Knowledge Catalog entry group and pulls it back with `kcmd`; first lines only.
- **Sample bundles** (`bundles/`): four bundles; file names listed, contents not read.

## Network and safety

- `grep` for `urlopen`, `requests.`, `http.client` and `telemetry` in `skills/` found nothing: the two scripts read local files only.
- The reference agent calls a hosted model and BigQuery and needs credentials and a billing project.
- Installing the plugin would add both skills to every session; not done.

## Notes for an exporter from an llm-wiki topic

- llm-wiki articles link with `[[slug|Title]]`; OKF does not count these as links, so an export must turn them into Markdown links.
- llm-wiki `sources:` paths are written from the topic root (`raw/...`); under v0.3 a path without a leading `/` resolves from the folder of the file, so an export writes either `/raw/...` or a path relative to the file.
- The plugin's `verified: <date>` names no actor, so it cannot become an OKF `verified` event; a `status` outside `draft`, `stable`, `deprecated` would read as "not current".
- `_index.md` files list every file, including ones an export leaves out; a subfolder `index.md` must carry no frontmatter.

## Cost of this desk check

Part of one session that also built and ran the exporter; the session cost is in the trial record.
