# FAIR layer for llm-wiki roots: design and build plan

Status: accepted by the owner on 2026-12-08; steps 1–7 built on 2026-12-09, steps 8–10 on 2026-12-11; steps 11 and 12 deferred. Each step below is one session and one commit (or a few), pushed after `leak_check.py`.

The FAIR layer makes a wiki root (a hub topic or a project `.wiki/`) a data product: every file has a stable identifier, a level that says who may read it, a record of how it was made, typed links to what it cites, and a record of what was removed. An export step turns a root into a shareable folder with a terms file, a product card, a citation file and a DCAT 3 catalogue entry. The mechanisms follow a working implementation on another clone of the kit; this document adapts them to llm-wiki and to the kit's scripts.

Every decision carries one of two tags:

- **[owner]**: decided with the owner.
- **[builder]**: this document makes the call; the builder may change it without asking, as long as the decisions tagged [owner] hold.

## Decisions

### Where the files live [owner]

- State files `ids.csv`, `tombstones.csv` and `links.csv` live in `<root>/.audit/fair/` and are committed. llm-wiki lint flags unknown files at a wiki root, in `raw/` and in `wiki/`, but allows `.audit/` and skips it in its checks.
- Consumer files (`TERMS.md`, `DATA_PRODUCT.md`, `CITATION.cff`, `catalog.jsonld`, and root copies of the three CSVs) exist only in an export folder. Nothing is added at a hub root.
- The unit is one wiki root, as for `check_evidence.py`. A run over a whole hub reports identifiers shared across topics as information, not as duplicates.

### Stable identifiers for every file [owner]

- Every `.md` file under `raw/`, `wiki/` and `output/` gets `id:` in frontmatter, except `_index.md` files.
- Forms: `conf:<SPACE>:<page-id>` for a wiki-platform page, `jira:<KEY>` for a tracker issue (a copy outside the canonical folder gets `@<folder>`), `<type>:<sha1(source + "|" + relpath)[:12]>` for other raw files (`type` = the raw category: `notes`, `articles`, `papers`, `repos`, `data`), `wiki:<hash>` for articles, `out:<hash>` for `output/` files. `relpath` is relative to the wiki root.
- An existing `id` is never overwritten. The hash only seeds the first value, so later moves keep the identifier.
- Exporters write the system form themselves, so a re-exported file gets the same identifier back.
- Duplicate identifiers exit 1. Hashing `source` alone collides when one document yields many raw files; one issue in several folders collides without the `@<folder>` suffix.

### Tombstones by diff, not by hooks [owner]

- `fair_stamp.py` regenerates `ids.csv`, compares it with the committed one, and appends a row to `tombstones.csv` for each identifier that is gone (`id, last_path, source, removed, reason`). An identifier that comes back leaves the tombstones.
- A moved file keeps its identifier, so a move changes only the `path` column; the run prints each move so stale `sources:` paths can be fixed.
- A `*.local.md` row whose file is absent is kept unchanged and counted as `local-missing`: a clone without local exports is normal. Only `--retire-local PATH` turns it into a tombstone.
- Why not hooks: file movers, the plugin's compile and retract, and manual git work all remove files; only the diff sees every removal, and it needs no change to the plugin.

### Keep `sensitivity` [owner]

- Scale `internal < confidential`. An article or `output/` file must be at least as strict as the strictest raw file in its `sources:`; `check_evidence.py --strict` makes this an error.
- An unknown value counts as `confidential`. A missing field means `internal`, as before.
- The audience split is done by repository (one repository per audience); a three-level `open | unverified | restricted` field is not adopted. In the export step a file with no explicit field going to a broader audience is "unverified" and needs `--include-unverified`.
- Export maps `internal` to `dct:accessRights` `<org>-internal` and `confidential` to `restricted`.

### `derived_by` values [owner]

| value | when |
|---|---|
| `script:<name>@<kit-commit>` | a converter or exporter wrote the file verbatim |
| `model` | a model wrote it and it passed `check_evidence.py` (compile, ADRs) |
| `human` | the owner's own note |
| `transcribed` | a model retyped it from screenshots or images |
| `transcribed+verified` | as above, and a second independent fetch was compared by script |

`<kit-commit>` is `git -C <kit> rev-parse --short HEAD`, or `unknown` outside a git checkout.

Record the real origin when a raw file is written, never a convenient default. Every kit converter writes `derived_by` itself (`meeting2md.py` writes no frontmatter; whoever adds it writes `script:meeting2md@<kit-commit>`). A file made in a session without a kit converter names the tool that made the text: `script:<tool>@unknown`, where `<tool>` is the library or program (`script:pypdf@unknown` for a PDF text layer, `script:python-email@unknown` for an .eml read with the `email` module, `script:curl@unknown` for a fetched page). `transcribed` is for text a model retyped or reassembled from images (screenshots, OCR of a scan). `human` is only for text the owner wrote or pasted. If a one-off script is used twice, make it a kit converter. When no session log is left (logs expire after about 30 days), read the converter's fingerprint in the file and confirm it by re-running that tool on the original; a file whose origin cannot be confirmed so is not given that converter.

### Build order [owner]

The source order puts line citations before identifiers. Here identifiers and `derived_by` are stamped first, because stamping adds frontmatter lines and would shift every line number already cited. Tombstones move up, because they need only `ids.csv`.

## Build plan

Tests: each step adds cases to `scripts/test_fair.sh`, which builds a small synthetic wiki root in a temporary folder (the kit itself may not hold `raw/` or `topics/` folders) and checks exit codes and output lines. CI runs it next to the existing checks.

### Step 1. Frontmatter schema and lint [builder]

Built: `scripts/fair_schema.py` (a module), `raw_check.py --wiki`; tests in `scripts/test_fair.sh`. An unstamped root gets one summary warning per root (`fair-not-stamped`) instead of one line per file; `wiki_findings()` is unchanged, so `ll_file.py` does not refuse notes without the new fields.

- New `scripts/fair_schema.py` (or a module imported by the others): required fields after stamping are `id`, `title`, `sensitivity` (may be implicit), `derived_by`; `license` and `language` join at step 9. Field order: new fields are appended at the end of the frontmatter, values JSON-quoted; malformed YAML is read as empty frontmatter, never a crash.
- `raw_check.py --wiki` reports files missing required fields (warning until a root is stamped, error after: a root counts as stamped once `.audit/fair/ids.csv` exists).
- Done when: the test root shows the missing-field report; `raw_check.py --wiki` on an unstamped root still passes.

### Step 2. Redaction keeps the line count [builder]

Built: `raw_check.py` (`redact()` keeps lines; `scan()` finds a key block and an AWS secret on the whole text, so a block is reported once at its first line); tests in `scripts/test_fair.sh`. The new kinds found nothing in the owner's existing wikis.

- `raw_check.py --fix` writes one marker per original line, so a multi-line private-key block keeps its line count.
- New kinds: `aws-secret` (20+ base64-like characters with upper case, lower case and digits within 400 characters of a key id), `url-credential` (URL parameters `key`, `token`, `access_token`, `signature`, `sig`, `api_key` with 16+ letters and digits), `password` with separators (HTML tags, `&nbsp;`, `**`, quotes) before an 8+ character value; placeholders `${…}` and `<…>` skipped.
- Report lines give kind and length only, never the value.
- Done when: a test file with a PEM block has the same line count after `--fix`, and each new kind is caught and redacted.

### Step 3. Identifiers and `ids.csv` [builder]

Built: `scripts/fair_stamp.py`; `derived_by` in `doc2md.py`, `chat2md.py`, `html2md.py`, `mhtml2md.py`, `mail2md.py`, `vtt2md.py`, `xlsx2md.py`, `cowork2md.py`; `id` too in `atlassian_export.py`, `jiracsv2md.py` and `mhtml2md.py` (a Confluence snapshot has a page id); `scaffold_wiki.py`. `meeting2md.py` writes no frontmatter, so it has nothing to stamp. Builder calls made here:

- The stamper does not guess `derived_by` for raw files: `--derived-by GLOB=VALUE` (fnmatch on the path relative to the root, first match wins) decides; `wiki/` and `output/` default to `model`; a raw file no rule matches stays without the field, is counted as undecided and becomes an error in `raw_check.py --wiki` once the root is stamped.
- `@<folder>` is added only when the system form is already held by a file in another folder; two files of one folder with one system form are duplicates.
- Duplicates stop the run before anything is written.
- `jiracsv2md.py` groups that are not one issue get `jira:<PROJECT>/unparented-<group>` and `jira:<PROJECT>/index`; an attachment converted beside its page gets `<page id>/att:<name>`.
- A re-export by `atlassian_export.py` keeps the `id` already in the file it overwrites.
- Step 4 parts needed for a correct `ids.csv` are in already: a row of an absent `*.local.md` is kept (`local-missing`), a move is printed, a removed file is counted as `gone`; `tombstones.csv` waits for step 4.
- A dry run over the owner's hub found real duplicates: one tracker issue exported several times, on different dates, into the same folder. They are resolved at rollout, not by the stamper.

- New `scripts/fair_stamp.py ROOT [--check] [--dry-run]`: assigns `id` and `derived_by` where missing (raw files first, then articles, then outputs), writes `.audit/fair/ids.csv` (`id, path, source, date, sensitivity`; `date` = `source_date`, else `updated`), exits 1 on duplicates with up to 3 examples. `--check` changes nothing and exits 1 when a stamp run would change something. Prints one summary line.
- `atlassian_export.py` and `jiracsv2md.py` write `id` and `derived_by: script:<name>@<commit>`; the other converters (`doc2md.py`, `chat2md.py`, `meeting2md.py`, `html2md.py`, `mhtml2md.py`, `mail2md.py`, `vtt2md.py`, `xlsx2md.py`, `cowork2md.py`) write `derived_by`.
- `scaffold_wiki.py` creates `.audit/fair/` with an empty `ids.csv` header.
- Done when: stamping the test root twice gives the same files; a page exported twice under two names exits 1; a moved file keeps its identifier.

### Step 4. Tombstones [builder]

Built: `fair_stamp.py` (`--reason`, `--retire-local`), `check_evidence.py`, `fair_schema.py` (`read_rows`, `past_paths`); tests in `scripts/test_fair.sh`. Builder calls made here:

- `tombstones.csv` is created at the first tombstone and keeps append order; a run whose identifier is already tombstoned adds no second row. `removed` is the run date.
- The default reason is `no longer in the wiki`; a retired local export gets `local export retired`; `--reason` overrides both for the run. `--retire-local` takes the path relative to the root, or absolute; a path that names no absent local row exits 1 and retires nothing.
- `check_evidence.py` learns the old path of a moved file from the git history of `ids.csv` (`git diff HEAD`, then `git log -p`), so no fourth state file is needed. Outside a git checkout, or before `ids.csv` is first committed, a move stays `source-missing`. `source-moved` is an error, like the `source-missing` it replaces, and the file at the new path is used for grounding. A broken body link to a removed or moved path keeps the rule `broken-link` and says where the file went.

- `fair_stamp.py` diffs against the committed `ids.csv` (read from the file before it is rewritten) and maintains `.audit/fair/tombstones.csv` as decided above; `--reason TEXT` sets the reason for this run's rows (default `no longer in the wiki`); `--retire-local PATH` retires a local export.
- `check_evidence.py`: a cited path found in `tombstones.csv` is reported as `source-removed` (error), and a path that moved (same identifier, new path in `ids.csv`) as `source-moved: <new path>`.
- Done when: deleting, moving and restoring files in the test root gives the expected rows; a root cloned without `*.local.md` files gets no tombstones.

### Step 5. Access rule [builder]

Built: `check_evidence.py`; tests in `scripts/test_fair.sh`. Builder calls made here: the finding sits on line 1 and names the article's level, the strictest level and the source that sets it; an absent `*.local.md` counts at the level of its `ids.csv` row, and one with no row (an unstamped clone) is skipped; outputs are checked only with `--output`, as for the other evidence rules. On the owner's hub the rule finds 38 articles weaker than their sources (warnings until `--strict`), to be fixed in the pilot.

- `check_evidence.py`: `sensitivity-weaker-than-source` for an article or output whose level is below the strictest of its `sources:`; a warning by default, an error under `--strict`. Unknown values count as `confidential`.
- Done when: the test root flags an `internal` article citing a `confidential` raw file, and passes when the article is `confidential`.

### Step 6. Line citations, checked when present [builder]

- `check_evidence.py` recognises `raw/<path>.md:<N>` and `raw/<path>.md:<N>-<M>` in article bodies. Errors: the file is missing, or the line or range end is past the file. Warnings: a figure (3+ digits, thousands-separated, decimal, percentage) or a quote of 20+ characters in the text before the citation is not on the cited line or range. A run of adjacent citations grounds the text before it jointly. Years, ISO dates, issue keys, ADR numbers and timestamps are not figures. Either line numbering passes (`splitlines()` or `\n` only).
- `--fix-lines` moves a single-line citation to the nearest line of the same file that holds all its figures and quotes; `--locate` lists where a missing figure occurs.
- An article without line citations keeps the per-file check. `agents/wiki-compiler.md` and `agents/COMMON.md` ask new articles to cite lines and to stamp `derived_by: model`. No backfill of old articles.
- Done when: the test root shows each error and warning kind, and `--fix-lines` repairs a shifted citation.
- Part 6a (the check) done 2026-12-09. Choices the text above leaves open: a path is from the root (`raw/…`) or from the article (`../../raw/…`); line 0 and an empty range (`:14-11`) are `line-cite-past-end` errors too; an absent `*.local.md` is a warning, a moved or removed file is named as such; the two warnings (`figure-not-on-line`, `quote-not-on-line`) stay warnings under `--strict`; "the text before" runs back to the previous run of citations on the same line; citations in fenced blocks are skipped, and in `## Sources` and `## See Also` only checked to exist; dotted versions (`v1.20.3`) are not figures either. Part 6b (`--fix-lines`, `--locate`, agent rules) is next.
- Part 6b done 2026-12-09. Choices: `--fix-lines` moves only a run of one single-line citation; two equally near lines that both fit, a range, a run of several citations and a citation with no fitting line are left and printed as `not-fixed` with the reason; the moved article is checked again, so its report shows the state after the fix; with `--json` the output becomes `{findings, fixes}`. `--locate` searches the cited files first, then the article's other existing sources, and lists at most 20 lines (`found at:` under the warning, `where` in JSON).

### Step 7. Export folder and leak check [builder]

- New `scripts/fair_export.py ROOT --to DIR [--audience internal|confidential] [--include-unverified] [--overlay DIR] [--check-only]`: refuses to wipe `DIR` unless it holds `.export-marker`; copies `raw/`, `wiki/` and `output/` files whose level fits the audience; copies the overlay over them; neutralises the copies only (home paths to `~`, machine names to `<host>`); runs the `raw_check.py` secret rules and the `leak_check.py` private-names list over the result; writes `leak_report.md` (per category counts, up to 60 example lines, secrets as `<N chars>`); exits 1 on any blocked file.
- Done when: a planted secret and a planted private name each block the test export; a clean root exports with exit 0.
- Done 2026-12-09 (`scripts/fair_export.py`; tests in `scripts/test_fair.sh`). Choices the text above leaves open: the default audience is `internal`; for it a file with no explicit `sensitivity:` is unverified (as decided above), for `confidential` every level fits; `*.local.md`, `_index.md` and files that are not UTF-8 text are never copied, other text files (csv, json) carry no level and go only with `--include-unverified`; overlay files go whatever their level but are neutralised and checked; home folders become `~` with or without a trailing separator (`/Users/Shared` and `C:\Users\Public` stay), machine names are this host's name and each `--host`; the private names are the `leak_check.py` list unless `--names FILE` (repeatable) replaces it, because that list names the owner's organisation and blocks nearly every hub file (trial on two hub topics: 32 and 80 blocked); a name in a file path blocks too and is shown as `<N chars>`; internal URLs, hosts and infrastructure ids are counted in the report, not blocked; a blocked file is not written, the rest and `leak_report.md` are, exit 1; examples carry only `path:line kind` and a length, never text; refusals (DIR overlaps ROOT, a non-empty DIR without `.export-marker`) exit 2; `--check-only` needs no `--to`, writes nothing and prints the report. No state CSVs are copied yet: their rows name left-out files (step 9).

- Names lists by audience (2026-12-11). The kit's `~/.config/wiki-kit/private-names.txt` guards what leaves for the public (the kit repository): it names the owner's organisation and its internal projects, so it blocks nearly every hub file and does not suit an internal export. Two lists sit beside it, local and never committed: `names-internal.txt` holds only customer names (taken from the kit list; a new customer goes into both), for `--audience internal`; `names-confidential.txt` is empty on purpose, for `--audience confidential`, whose readers are cleared for customer names, and secrets are still blocked by the `raw_check.py` rules. Give the list with `--names`; an empty list warns that names were not checked and exports. `DATA_PRODUCT.md` counts the `*.local.md` files left out ("Not in this export"), so a reader knows the cited corporate exports exist and where to read them. (2026-12-12) It counts them by kind, read from each file's `source`: a system (Confluence page, Jira issue, SharePoint file, Teams chat or meeting), else the original's file type (`.pdf extract`), else `other`; it no longer names Confluence, Jira and SharePoint for PDF or calendar extracts.

### Step 8. `cites` and `links.csv` [builder]

- `fair_stamp.py` writes `cites: [<id>, …]` in each article and output (sorted, unique; from line citations and from `sources:`) and `.audit/fair/links.csv` (`from_id, type, to_id`; type `cites`). In-text citations stay paths.
- `wiki_graph.py` may read `links.csv` later; not required here.
- Done when: the test root's `links.csv` matches its citations.
- Done 2026-12-11 (`scripts/fair_stamp.py`, `fair_schema.put`; tests in `scripts/test_fair.sh`). Choices the text above leaves open: `cites` is one line, a JSON list (valid YAML); it is recomputed on every run, so it follows `sources:`, and an empty list removes the field (a hand-written block list is replaced); line citations are found as `check_evidence.py` finds them (its own regex and fence rule: fenced blocks skipped, code spans not), from the root or `../` from the file; a cited path that moved resolves to its live id through the git history of `ids.csv`; a path in scope with no live id is counted and printed as `cites unresolved` and left out (`check_evidence.py` reports it anyway); a path out of scope (a `.csv`, a folder) is ignored; a file never cites itself; raw files get no `cites`; `links.csv` is sorted by `from_id, to_id` and written with `ids.csv` even when it holds only the header; `--check` fails on a stale `cites` or `links.csv`. Dry run on the owner's hub (five topics, nothing written): `cites` for 128 articles and outputs, 1092 links, 0 unresolved.

### Step 9. `license`, `TERMS.md`, `DATA_PRODUCT.md`, `CITATION.cff` [builder]

- `license: <license-id>` and `language` stamped from `<root>/.audit/fair/product.json` (product id `urn:<org>:<program>:<repo>`, title, description, audience, license id, owner and contact point default `TBD`, authors). The file holds no secrets and no names beyond what the owner puts in it.
- `fair_export.py` generates `TERMS.md` (marked DRAFT until the owner confirms), `DATA_PRODUCT.md` (product table, document and level counts, collection table, quality guarantees, how to use) and `CITATION.cff` (CFF 1.2.0) in the export folder.
- Done when: the test export contains the three files, and `CITATION.cff` passes a schema check if `cffconvert` is available (skipped otherwise).
- Done 2026-12-11 (`scripts/fair_product.py`, `scripts/fair_export.py`; tests in `scripts/test_fair.sh`; `cffconvert` not installed, so the schema check is skipped). Choices: `license` and `language` are not stamped into every file, against the first bullet: a line added to a raw file's frontmatter shifts every line citation of it (step 6), and one value per product says the same; they live in the card, and a file that states its own keeps it and is counted in `DATA_PRODUCT.md`. `fair_export.py --init-product` writes a template card (the only write to the source root); without a card every field reads as `TBD` with a warning, and the product id falls back to `urn:org:wiki:<title slug>`. `terms_status: confirmed` in the card drops the DRAFT mark. The access level in the terms is the org part of the product id plus `-internal`, or `restricted`. `CITATION.cff` writes strings as JSON scalars, names authors as entities (`name:`; the owner when the list is empty), carries the product id as an `other` identifier, leaves `license` out while it is `TBD` (CFF wants an SPDX id), and dates the release on the export day. `DATA_PRODUCT.md` takes the last modified date from the newest `updated`, `source_date` or `ingested` of the exported files, and runs `check_evidence.py --json --no-coverage` on the source root for its error and warning counts. The copies of `ids.csv` and `links.csv` keep the rows of exported files (both ends, for links); `tombstones.csv` is not copied, because `last_path` names removed files. Generated files are neutralised and checked like the rest, so a private name in the card blocks the file that carries it; a file of the same name in the overlay replaces the generated one (a confirmed `TERMS.md` can come that way).

### Step 10. `catalog.jsonld` [builder]

- `fair_export.py` writes one DCAT 3 node (`dcat:Dataset`; `dct:title`, `dct:description`, `dct:audience`, `dct:license`, `dct:accessRights`, `dct:modified`, `dct:language`, `dct:publisher`, `dcat:contactPoint`, `prov:wasGeneratedBy` with `prov:used`, `prov:wasAssociatedWith` and `prov:endedAtTime`, `dcat:distribution`) and one child `dcat:Dataset` per collection (`raw/<category>`, `wiki/<area>`), with `void:entities` for the count instead of the non-core `dcat:recordCount`.
- Done when: the output parses as JSON-LD (`json.loads`, and `pyld` expansion when available).
- Done 2026-12-11 (`scripts/fair_product.py`, `scripts/fair_export.py`; tests in `scripts/test_fair.sh`; `pyld` not installed, so expansion is skipped). Choices: the node's `@id` is the product id and children are `<product id>/<collection>`, joined by `dct:hasPart` and `dct:isPartOf`; collections are `raw/<category>`, `wiki/<area>` and `output` (a file directly under `raw/` or `wiki/` counts as `raw` or `wiki`); the parent carries `void:entities` too; `dct:license` is the SPDX URL of the card's licence, or the literal `TBD`; `dct:accessRights` and `dct:audience` are literals, as the access decision above names them; `dct:modified` is the newest file date, as in `DATA_PRODUCT.md`; `dcat:contactPoint` is a `vcard:Kind` with `vcard:hasEmail` when the contact looks like an address; `prov:used` names the source only by its git commit (`git:<short sha>` or `git:unknown`), never by path; `prov:wasAssociatedWith` is `fair_export.py@<kit commit>`; `prov:endedAtTime` is the export time in UTC; `dcat:distribution` describes the folder (`text/markdown`) without a URL, since the folder has none until the owner publishes it; `dcat:keyword` and `dcat:version` only when the card has them.

### Step 11. SKOS glossary [builder]

- `fair_export.py --glossary ARTICLE` reads a glossary article (a Markdown table: term, expansion, meaning, kind, status) and writes `glossary.skos.jsonld`: a `skos:ConceptScheme` and one `skos:Concept` per term (`prefLabel`, `altLabel`, `definition`, `scopeNote`, `note`, `inScheme`), merged by lower-case key and sorted by `@id`.
- Waits until a wiki has a glossary article to feed it.

### Step 12. Search evaluation [builder]

- `search.py eval` gains: the leak guard (a hit chunk containing the first 10 words of the question is dropped), the decision rule fixed before measuring (hybrid becomes the default only if gained minus lost is at least 3 at @5 against keywords), `--write-config` storing the decision in the index folder, a report of question numbers and expected identifiers only, and median query time.
- A harvest script collects questions colleagues asked in tracker comments into a candidates TSV (`question, author, date, ticket, cite`) kept outside git; a human labels the expected document.
- Can start any time after step 3.

## Rollout [owner]

Step-by-step runbook for an existing wiki, usable as an agent brief: `docs/fair-rollout.md`.

1. The kit: steps above, each pushed after `leak_check.py`.
2. One small hub topic as the pilot: stamp, fix what `check_evidence.py --strict` flags, commit the state files.
3. The other hub topics, then the project wikis in their own repositories.
4. New wikis start with the layer: `scaffold_wiki.py` creates `.audit/fair/`.

## Still open

- Citations by `id#L<N>` instead of path, with `ids.csv` resolving paths meanwhile.
- Per-document JSON-LD.
- Link types other than `cites` (`supersedes`, `contradicts`, `summarises`); `wiki_graph.py` already finds superseded decisions.
- Registration in an enterprise data catalogue.
- Owner, contact point and licence sign-off before any export leaves its audience.
