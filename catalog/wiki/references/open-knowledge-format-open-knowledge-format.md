---
title: "open-knowledge-format/open-knowledge-format (OKF)"
category: reference
kind: pattern
areas: [knowledge-bases]
repo: open-knowledge-format/open-knowledge-format
version: "0.3"
licence: Apache-2.0
desk_checked: 2026-12-22
sources:
  - raw/repos/open-knowledge-format-open-knowledge-format-desk-check-2026-12-22.md
created: 2026-12-22
updated: 2026-12-22
tags: [catalog, card, area-knowledge-bases, kind-pattern, okf, open-knowledge-format, knowledge-base, export-format, frontmatter, provenance]
confidence: medium
volatility: hot
verified: 2026-12-22
summary: "Open Knowledge Format v0.3 (Apache-2.0): a knowledge bundle is a folder of Markdown files with YAML frontmatter, type is the only required key, with fields for provenance, trust, lifecycle and freshness, one path rule and x- extension keys. A candidate export format for the kit's wikis, not a storage format. The repository's skills okf-generate and okf-consume were read, not installed; their scripts need PyYAML."
sensitivity: internal
derived_by: "model"
id: "wiki:f3f470c6e208"
cites: ["repos:456dd15c34b9"]
---

# open-knowledge-format/open-knowledge-format (OKF)

> A format specification (kind `pattern`, licence Apache-2.0 read from `LICENSE.md`, spec version `0.3` read at commit `527e81aff559`): "a directory of Markdown files with YAML frontmatter" with "no schema registry, no central authority, and no required tools". The repository also holds two agent skills, a reference agent that writes bundles from BigQuery and web pages, a viewer and sample bundles. For the kit it is a candidate format to export a wiki topic to, so other tools can read it; the wikis keep their own format.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Hand a knowledge-base topic to another tool or team as plain Markdown in a declared format | bundle and concepts, index files and bundle metadata | knowledge-bases |
| Say where each file came from and who or what wrote it, in fields any reader can parse | provenance, trust, actors | knowledge-bases |
| Mark replaced decisions so readers of current knowledge skip them | lifecycle | knowledge-bases |
| Keep a wiki's own metadata through an export without clashing with the format | extension keys | knowledge-bases |
| Check a bundle against the format before sharing it | conformance, `validate.py` | knowledge-bases |
| Answer questions from a bundle and report trust and freshness | `okf-consume` skill, `scan.py` | knowledge-bases |
| Document data tables and metrics with sanctioned queries an agent may only parameterise | attested computations, reference agent | knowledge-bases |

## Run it here

- **Clone, read-only**: `git clone https://github.com/open-knowledge-format/open-knowledge-format $EXTERNAL/open-knowledge-format`, then `git checkout 527e81aff559`. Never install from it.
- **Version**: spec `0.3`; the repository has no releases and no tags, so freshness is the last commit of `SPEC.md`: `gh api 'repos/open-knowledge-format/open-knowledge-format/commits?path=SPEC.md&per_page=1' --jq '.[0].sha'`. Before 1.0 a minor version may break.
- **Read first**: `SPEC.md` sections 3 to 9 and 11; then `skills/okf-generate/references/frontmatter.md`.
- **Switch off**: nothing for the spec and the two scripts (no network calls found in `skills/`). The reference agent calls a hosted model and BigQuery, which bills the caller's project.
- **Do not install**: the `okf` plugin (it adds both skills to every session), the reference agent's packages, PyYAML for the scripts. Real installation waits for the user's yes.

## What's inside

For a pattern a part is one of its main ideas; the repository's tools follow. Source: `SPEC.md`, the skills and the README.

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| bundle and concepts | A folder tree; a concept is a `.md` with a non-empty `type`; other `.md` files are skipped, other files are assets; dot-paths are outside. | candidate | Nothing | Try by exporting a wiki topic and checking every file has a type. |
| frontmatter syntax | YAML 1.2 mapping, no duplicate keys, number-like values quoted. | candidate | A YAML or JSON writer | Try with the export. |
| core fields | `type` required; `title`, `description`, `resource`, `tags` optional. | candidate | Nothing | Try by mapping the plugin's category, summary and tags. |
| extension keys | Keys at any level; `x-<producer>-<name>` never clashes with a future version. | candidate | Nothing | Try by carrying the FAIR fields as `x-` keys. |
| provenance | `sources` entries with `resource`, `id`, `title` and credibility signals; footnotes cite by `id`. | candidate | Nothing | Try by mapping article `sources:` paths. |
| trust | `generated` (`by`, `at`) and `verified` events; tiers from current events only. | candidate | Nothing | Try by mapping `derived_by` and `updated`. |
| lifecycle | `status` draft, stable, deprecated; `superseded_by` with deprecated. | candidate | Nothing | Try on ADR statuses. |
| freshness | `stale_after`, an absolute instant. | candidate | A known review date | Try when a wiki records review cycles. |
| links and paths | URL, `/` from the bundle root, else from the file's folder; case-sensitive; `[[wikilinks]]` are not links. | candidate | Nothing | Try by converting wikilinks and checking every link resolves. |
| actors | `<producer>/<version>` or `<scheme>:<id>`; only `human:` gives human-reviewed. | candidate | Nothing | Try with the `derived_by` values. |
| index files and bundle metadata | `index.md` per folder, no frontmatter below the root; root keys `okf_version`, `title`, `description`, `license`. | candidate | Nothing | Try by writing indexes from the exported files. |
| log files | `log.md`, dated headings, newest first, no frontmatter. | candidate | Nothing | Try with a topic log. |
| attested computations | A concept that holds a sanctioned query, its parameters, executor and attester. | candidate | A data warehouse and its credentials | Try when a wiki documents metrics with approved queries. |
| conformance | What makes a bundle conformant and what consumers must accept. | candidate | Nothing | Try with a checker on an export. |
| versioning | Breaking changes allowed before 1.0, listed with fallbacks. | candidate | Nothing | Read again at the next spec version. |
| `okf-generate` skill | Writes, migrates and validates bundles; honest `generated.by`, no invented verification. | candidate | Read from the clone; as a skill, a plugin install | Try its rules on an export; never install without the user's yes. |
| `validate.py` | Conformance errors and warnings by spec section. | candidate | PyYAML in a throwaway venv | Try on an exported bundle. |
| `okf-consume` skill | Answers from a bundle with trust tier, status, freshness and attestation. | candidate | Read from the clone; as a skill, a plugin install | Try by asking questions of an exported bundle. |
| `scan.py` | Lists concepts with trust and freshness from frontmatter. | candidate | PyYAML in a throwaway venv | Try on an exported bundle. |
| reference agent | Writes bundles from BigQuery datasets and web pages with a hosted model. | listed | A venv, a model API key, a billed cloud project; data leaves the machine | Read when bundles must be generated from a warehouse. |
| viewer | Static graph view of a bundle. | listed | The reference agent's package | Read when a bundle needs a browsable graph. |
| Knowledge Catalog connector | Pushes a bundle into a cloud data catalog and pulls it back. | listed | A cloud project and its tool | Read when a bundle must land in that catalog. |
| sample bundles | Four example bundles, three generated and one written by hand. | listed | Nothing | Read when writing a bundle by hand. |

## Tried

None yet.

## Verdict

OKF asks little: a `type` per file, and everything else optional. That makes it a cheap export target for the kit's wikis, which already carry title, summary, tags, sources, `derived_by` and dates. The gaps are mechanical: wikilinks must become Markdown links, topic-root paths must become paths from the file or from `/`, the plugin's `verified` date and non-ADR statuses have no OKF meaning, and `_index.md` files cannot be copied as they are. Storage stays in the wiki format. Revisit at the next spec version or when someone asks for a bundle.

## See Also

- [[area-knowledge-bases|Knowledge bases]] ([Knowledge bases](../topics/area-knowledge-bases.md)): area page
- [[nvk-llm-wiki|nvk/llm-wiki]] (../references/nvk-llm-wiki.md): the wiki engine whose topics would be exported
- [[karpathy-llm-wiki-gist|karpathy LLM Wiki gist]] (../references/karpathy-llm-wiki-gist.md): the pattern behind those wikis

## Sources

- [Desk check: open-knowledge-format/open-knowledge-format, OKF v0.3](../../raw/repos/open-knowledge-format-open-knowledge-format-desk-check-2026-12-22.md): spec sections, repository facts, freshness, announcements, the skills and their scripts, network.
