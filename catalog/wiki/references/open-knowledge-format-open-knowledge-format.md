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
  - raw/notes/trials/2026-12-22-okf-export-of-a-knowledge-base-topic.md
  - raw/notes/trials/2026-12-25-okf-validate-and-scan-on-an-exported-bundle.md
  - raw/notes/trials/2026-12-25-okf-export-of-a-private-project-wiki.md
created: 2026-12-22
updated: 2026-12-26
tags: [catalog, card, area-knowledge-bases, kind-pattern, okf, open-knowledge-format, knowledge-base, export-format, frontmatter, provenance]
confidence: medium
volatility: hot
verified: 2026-12-26
summary: "Open Knowledge Format v0.3 (Apache-2.0): a knowledge bundle is a folder of Markdown files with YAML frontmatter, type is the only required key, with fields for provenance, trust, lifecycle and freshness, one path rule and x- extension keys. Tried as an export format for the kit's wikis, not a storage format: scripts/okf_export.py exported the 183-file catalog in 0.36 s with 0 check errors; local and confidential files stay out. The format's own validate.py found the bundle conformant with 0 findings, and scan.py read it as intended. A first real private wiki (190 concepts) also passed both checks, for its owner only and not handed over. Not in use. The skills were read, not installed."
sensitivity: internal
derived_by: "model"
id: "wiki:f3f470c6e208"
cites: ["notes:200ed95107e6", "notes:43c7084efbb9", "notes:9006863a98e4", "repos:456dd15c34b9"]
---

# open-knowledge-format/open-knowledge-format (OKF)

> A format specification (kind `pattern`, licence Apache-2.0 read from `LICENSE.md`, spec version `0.3` read at commit `527e81aff559`): "a directory of Markdown files with YAML frontmatter" with "no schema registry, no central authority, and no required tools". The repository also holds two agent skills, a reference agent that writes bundles from BigQuery and web pages, a viewer and sample bundles. For the kit it is an export format, tried through the kit's own `scripts/okf_export.py`, so other tools can read a wiki topic; the wikis keep their own format.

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
- **Kit route, tried, not in use**: `python3 -I scripts/okf_export.py export <topic root> --to <new folder>` writes the bundle and runs `check`; `--include-local`, `--include-confidential`, `--with-log`, `--license`, `--human-id`, `--model-actor` as its help says. The topic is only read; a bundle that would name a left-out file is not written.
- **Switch off**: nothing for the spec and the two scripts (no network calls found in `skills/`). The reference agent calls a hosted model and BigQuery, which bills the caller's project.
- **The format's own scripts, tried**: in a throwaway venv with only PyYAML, run `validate.py --strict <bundle>` and `scan.py <bundle>` from the clone with the venv's `python -I`.
- **Do not install**: the `okf` plugin (it adds both skills to every session), the reference agent's packages, PyYAML for the scripts. Real installation waits for the user's yes.

## What's inside

For a pattern a part is one of its main ideas; the repository's tools follow. Source: `SPEC.md`, the skills and the README.

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| bundle and concepts | A folder tree; a concept is a `.md` with a non-empty `type`; other `.md` files are skipped, other files are assets; dot-paths are outside. | tried | Nothing | Use when a team or tool asks for a wiki topic as a bundle. |
| frontmatter syntax | YAML 1.2 mapping, no duplicate keys, number-like values quoted. | tried | A JSON writer: JSON values are YAML 1.2 | Use with the first real export. |
| core fields | `type` required; `title`, `description`, `resource`, `tags` optional. | tried | Nothing | Use with the first real export; `resource` is not written yet. |
| extension keys | Keys at any level; `x-<producer>-<name>` never clashes with a future version. | tried | Nothing | Use with the first real export. |
| provenance | `sources` entries with `resource`, `id`, `title` and credibility signals; footnotes cite by `id`. | tried | Nothing | Use with the first real export; footnotes and signals are not written. |
| trust | `generated` (`by`, `at`) and `verified` events; tiers from current events only. | tried | Nothing | Use with the first real export; `verified` waits for a review that names its reviewer. |
| lifecycle | `status` draft, stable, deprecated; `superseded_by` with deprecated. | tried | Nothing | Use on the first export of a wiki that holds ADRs. |
| freshness | `stale_after`, an absolute instant. | candidate | A known review date | Try when a wiki records review cycles. |
| links and paths | URL, `/` from the bundle root, else from the file's folder; case-sensitive; `[[wikilinks]]` are not links. | tried | Nothing | Use with the first real export. |
| actors | `<producer>/<version>` or `<scheme>:<id>`; only `human:` gives human-reviewed. | tried | Nothing | Use with the first real export; name the model in `--model-actor` when it is known. |
| index files and bundle metadata | `index.md` per folder, no frontmatter below the root; root keys `okf_version`, `title`, `description`, `license`. | tried | Nothing | Use with the first real export. |
| log files | `log.md`, dated headings, newest first, no frontmatter. | tried | Nothing | Use when a bundle's readers want the history; read the log for names first. |
| attested computations | A concept that holds a sanctioned query, its parameters, executor and attester. | candidate | A data warehouse and its credentials | Try when a wiki documents metrics with approved queries. |
| conformance | What makes a bundle conformant and what consumers must accept. | tried | Nothing | Use the kit's check on every real export. |
| versioning | Breaking changes allowed before 1.0, listed with fallbacks. | candidate | Nothing | Read again at the next spec version. |
| `okf-generate` skill | Writes, migrates and validates bundles; honest `generated.by`, no invented verification. | method taken | Read from the clone; as a skill, a plugin install | Read again at the next spec version; the kit's exporter follows its authorship and verification rules. |
| `validate.py` | Conformance errors and warnings by spec section. | tried | PyYAML in a throwaway venv | Run on the first real export before it is shared. |
| `okf-consume` skill | Answers from a bundle with trust tier, status, freshness and attestation. | candidate | Read from the clone; as a skill, a plugin install | Try by asking questions of an exported bundle. |
| `scan.py` | Lists concepts with trust and freshness from frontmatter. | tried | PyYAML in a throwaway venv | Use when a bundle's readers need trust and status at a glance. |
| reference agent | Writes bundles from BigQuery datasets and web pages with a hosted model. | listed | A venv, a model API key, a billed cloud project; data leaves the machine | Read when bundles must be generated from a warehouse. |
| viewer | Static graph view of a bundle. | listed | The reference agent's package | Read when a bundle needs a browsable graph. |
| Knowledge Catalog connector | Pushes a bundle into a cloud data catalog and pulls it back. | listed | A cloud project and its tool | Read when a bundle must land in that catalog. |
| sample bundles | Four example bundles, three generated and one written by hand. | listed | Nothing | Read when writing a bundle by hand. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-12-22 | Export of an agent-maintained Markdown knowledge base (the kit's own catalog) as a bundle, and a check against the spec; exclusion and leak blocking on a synthetic topic | bundle and concepts, frontmatter syntax, core fields, extension keys, provenance, trust, lifecycle, links and paths, actors, index files and bundle metadata, log files, conformance | Tried: 183 concepts in 0.36 s, source unchanged; 426 wikilinks converted; 0 errors and 0 warnings in 2687 links and 477 path fields; a second YAML parser agreed on all 184 frontmatter blocks; no content of a left-out file reached the bundle; two review rounds found 16 and 3 defects, all fixed or contested | $10.82 at list prices for the session; no money for the format | [trial](../../raw/notes/trials/2026-12-22-okf-export-of-a-knowledge-base-topic.md) |
| 2026-12-25 | The format's own validator and consumer script on a bundle exported from the catalog, and on a synthetic topic of ADRs; the validator against the kit's check on deliberate defects | `validate.py`, `scan.py` | Tried: 195 files, 0 errors, 0 warnings, 0 info, also with `--strict`; 185 concepts read as unverified, stable and current, the ADR statuses as intended; of 13 defects both found 9, the validator alone 1 (now also in the kit's check), the kit's check alone 3 | About $5 at list prices for the run; no money for the tools | [trial](../../raw/notes/trials/2026-12-25-okf-validate-and-scan-on-an-exported-bundle.md) |
| 2026-12-25 | Export of a real private project wiki for its owner, with a leak check before and a reading for names after | bundle and concepts, index files and bundle metadata, conformance, `validate.py`, `scan.py` | Tried: the first run wrote nothing, because a note named a confidential file; from a copy without that name, 190 concepts in 196 files, 0 errors and 0 warnings in both checks, 2 confidential files left out, source unchanged; not handed over | $1.89 at list prices for the session; no money for the format | [trial](../../raw/notes/trials/2026-12-25-okf-export-of-a-private-project-wiki.md) |

## Verdict

OKF asks little: a `type` per file, and everything else optional. That makes it a cheap export target for the kit's wikis, which already carry title, summary, tags, sources, `derived_by` and dates, and the trial confirmed it: the whole catalog went through with no check error and no change to the source. The work was in the mechanical gaps (wikilinks, topic-root paths, the plugin's `verified` date and non-ADR statuses, `_index.md` files that list left-out files) and above all in keeping left-out files out, where both review rounds found leaks the first tests missed. Storage stays in the wiki format. The format's own validator then found the bundle conformant with no finding, and its consumer read the trust, status and replacements as intended; it also taught the kit's check one warning. A first real private wiki then passed both checks, after the final scan had stopped a run in which a note named a confidential file; the owner kept that bundle as a trial. Not in use: move to `in use` with the first bundle really handed to a tool or a person, checked by both the kit's check and `validate.py`; revisit at the next spec version.

## See Also

- [[area-knowledge-bases|Knowledge bases]] ([Knowledge bases](../topics/area-knowledge-bases.md)): area page
- [[nvk-llm-wiki|nvk/llm-wiki]] (../references/nvk-llm-wiki.md): the wiki engine whose topics would be exported
- [[karpathy-llm-wiki-gist|karpathy LLM Wiki gist]] (../references/karpathy-llm-wiki-gist.md): the pattern behind those wikis

## Sources

- [Trial: a first real private wiki exported as an OKF v0.3 bundle for its owner](../../raw/notes/trials/2026-12-25-okf-export-of-a-private-project-wiki.md): the blocked first run, the way round it, both checks, the reading for names, a mismatch between the exporter's help and its code.
- [Desk check: open-knowledge-format/open-knowledge-format, OKF v0.3](../../raw/repos/open-knowledge-format-open-knowledge-format-desk-check-2026-12-22.md): spec sections, repository facts, freshness, announcements, the skills and their scripts, network.
- [Trial: the OKF repository's validate.py and scan.py on an exported bundle](../../raw/notes/trials/2026-12-25-okf-validate-and-scan-on-an-exported-bundle.md): validator and consumer results, the defect comparison, the fix to the kit's check.
- [Trial: exporting a knowledge-base topic as an OKF v0.3 bundle and checking it](../../raw/notes/trials/2026-12-22-okf-export-of-a-knowledge-base-topic.md): the mapping, the catalog run, the synthetic topic, the review, the statuses after it.
