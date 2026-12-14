# FAIR rollout on an existing wiki: runbook

How to put the FAIR layer (`docs/fair-layer.md`) on a wiki root that already has content. Written from rollouts on 17 wiki roots of different kinds: a hub with topics, customer wikis, personal wikis and this kit's catalog. Use it as the brief for one agent per wiki root. A cheap model can do the steps; the main session reviews the report and decides disputed origins.

`K` is the kit's `scripts/` folder. Run every script as `python3 -I $K/<script>`. `ROOT` is one wiki root (the folder with `raw/`, `wiki/`, `output/`). `SCRATCH` is a temporary folder outside every repository.

## Before you start

- Pull the kit and run `bash $K/test_fair.sh` (it must say `all passed`).
- Fetch and pull the wiki's repository before you measure a root's state: it may already be rolled out from another machine.
- Run `python3 -I $K/fair_stamp.py ROOT --dry-run | tail -3`. The last line counts the files, how many `derived_by` values the stamp can set by itself, and how many are undecided. The undecided count tells you how much work the root is.
- Decide for each root: its default sensitivity, whether it gets a product card, and whether it gets a trial export (the table below).

| Kind of wiki | Default `sensitivity` | Product card | Trial export |
|---|---|---|---|
| Work wiki with customer names or commercial terms | `confidential` | yes, `terms_status: draft` | `--audience confidential` |
| Internal work topic | `internal` (raise a file if its sources need it) | yes | `--audience internal` |
| Personal wiki (career, people, private notes) | `confidential` | no | no |
| Public wiki (public repository) | `internal` | yes, with the repository's licence | `--audience internal`; any blocked file matters |

There are two levels only: `internal` < `confidential`. Unknown values (for example `local-only`) count as `confidential`; leave them as they are.

## Rules for the agent

- Commit after every step in the wiki's repository. Stage only the paths you changed (`git add ROOT/raw ROOT/wiki ROOT/output ROOT/.audit`), never `git add -A`: other sessions may have uncommitted work in the same repository. When two agents share one repository, each stages only its own root and retries a commit that fails on the git index lock.
- Do not push. The main session pushes after review, so the pre-push leak check runs once.
- Keep tool output small (`head`, `tail`, `grep`).
- Never edit secrets in `raw/` yourself: report `path:line` and the kind.
- Create no new files in `raw/`.
- When files are added to an already stamped root (by a later step or another session), run `fair_stamp.py ROOT` again, then `fair_stamp.py ROOT --check`.

## Step 1. Explicit sensitivity

Every `.md` under `ROOT/raw`, `ROOT/wiki` and `ROOT/output` gets a `sensitivity:` line in its frontmatter (`_index.md` files are skipped). Where it is missing, add the root's default as the last frontmatter line. Never lower an existing value. Keep `*.local.md` files in scope: they are gitignored, so edit only their frontmatter. A file with no frontmatter at all gets a minimal block with `title` and `sensitivity`, because `raw_check` asks for a title once a block exists.

Commit: `fair: explicit sensitivity on N files (<level>)`.

## Step 2. `derived_by` by real origin, then stamp

The allowed values are `script:<tool>@<commit|unknown>`, `model`, `human`, `transcribed` and `transcribed+verified`. The rules are in `docs/fair-layer.md`, section "`derived_by` values".

Look for evidence in this order:

1. **Session logs.** Run `grep -l '<raw file name>' ~/.claude/projects/*/*.jsonl ~/.claude/projects/*/*/subagents/*.jsonl` and also search the write audit log, if the kit's hook keeps one. Read only the lines around the write, to see what produced the text:
   - a kit converter call;
   - a one-off Bash script (pypdf, openpyxl, python-docx, the email module, urllib with an HTML parser);
   - an MCP connector;
   - the model writing the file with Write or a heredoc.
2. **The converter's fingerprint, confirmed by a re-run.** Logs expire after about 30 days. When they are gone, read the converter's marks in the file. Then re-run that tool on the original into SCRATCH and compare the bodies line by line. Known fingerprints:
   - `doc2md` writes a "Text extracted … Original:" line;
   - `atlassian_export` writes `jql`/`page_version` frontmatter and ATX headings;
   - a Confluence MCP connector gives setext headings;
   - `cowork2md` starts the body with "> Claude Desktop Cowork session";
   - `catalog_parts` writes a parts listing that matches a re-run byte for byte.
3. **The file's own fields**, for files older than the logs that carry no converter fingerprint. If the frontmatter has `source: session` and `authors` lists the assistant, the value is `model`. A listing that a sibling note says came from a one-off client is `script:<that client>@unknown`. Text the owner pasted counts as `human` only when it is verbatim: compare it with the user's messages in the log.
4. **Nothing confirms it.** Give the file no value. Leave it undecided and list it in the report with what you found. Never pick a convenient default.

Rules for the value itself:

- Lessons notes (`*-ll-*`) and model-written session records are `model`.
- Use a concrete commit only when a log or the file itself shows which commit wrote the text. When only today's re-run confirms the tool, write `@unknown`, not today's kit commit.
- Name a one-off script after its library or tool (`script:pypdf@unknown`, `script:textutil@unknown`, `script:whisper-cli@unknown`). Use the same name across wikis.
- An existing free-text `derived_by:` is replaced on the same line, so no line is added or removed.

Then run `fair_stamp.py ROOT --dry-run --derived-by 'GLOB=VALUE' ...`. Globs are relative to ROOT and use fnmatch, so `*` crosses folders, and the first match wins: put the specific globs first. Check the summary line, then run the same command without `--dry-run`.

Commit: `fair: stamp ids, derived_by (<short origin summary>), cites, ids.csv, links.csv`, with `ROOT/.audit/` included.

## Step 3. Product card (only where the table says so)

Run `fair_export.py ROOT --init-product`, then fill in `ROOT/.audit/fair/product.json`:

- `id`: `urn:<org>:<program>:<repo>`;
- a title and a one-sentence description taken from the wiki's main articles;
- `audience`;
- `license`: an SPDX id, `LicenseRef-<Org>-Internal`, or `TBD`;
- `language`;
- `owner`, `authors` and `contact_point`;
- 3–6 lowercase keywords;
- `terms_status: draft`.

Use role labels (for example `wiki owner`), never personal names or handles, in every field, `id`, `license` and `contact_point` included.

Only the owner sets `confirmed`, and only before a real export leaves.

Run `leak_check.py` before you commit the card. It reads a committed tree, not the working copy, so stage the card and pass it the staged tree: `leak_check.py --repo REPO --rev "$(git -C REPO write-tree)"` (add `--private-repo` for a private repository with `raw/`). Keep names out of the commit message too: `.leak-allow` cannot allow a private name, in a message or in a diff.

Commit: `fair: product card <id> (terms_status draft)`.

## Step 4. Evidence check (never skipped)

`check_evidence.py --strict --output --generalised-names ROOT` must give 0 errors. Warnings do not block, but report their count.

Fix errors only from the raw files:

- Copy quotes and numbers exactly as the cited raw file writes them (for example `1,419`, not `1 419`).
- Add a missing source to `sources:`. Generated output files often have no `sources:` at all; give them the raw files they were built from.
- Raise an article to `confidential` when the check says its level is weaker than a source's, then rerun `fair_stamp.py`, because `ids.csv` keeps the level.
- A translated quote is not a quote. Use the original wording, or rephrase it without quote marks.
- If a figure or other value is grounded by no raw file, rephrase without it or list it in the report. Never invent one, and never add a raw file to ground it.

Some lines hold estimates that are the document's own: effort guesses or budgets derived in an `output/` document. Mark such a line `<!-- own-figures -->` and its numbers become a warning. This works only in `output/`, never in `wiki/`.

Raw files that no article cites go on `ROOT/wiki/references/uncompiled-source-coverage.md`. Create that page if it is missing, then rerun `fair_stamp.py` and the check. There is one exception: when a source is left uncited on purpose, so that nothing links to it, leave it off the page and report it.

Commit: `compile: --strict fixes (<n>) and uncompiled-source-coverage; restamp`.

## Step 5. Trial export and final checks

- Where the table says so, run `fair_export.py ROOT --to SCRATCH/exp-<name> --audience <level> [--names FILE]`. It must report 0 blocked. If a file is blocked, read `SCRATCH/exp-<name>/leak_report.md` and report the hits; do not fix them.
- Always run `fair_stamp.py ROOT --check` (it must be clean) and `raw_check.py --wiki ROOT | tail -5` (report the count of FAIR errors).
- In a public repository, also run `leak_check.py` from the repository root.

## Report (under 40 lines)

- the commits (hash and subject);
- the `derived_by` counts per value, each with its evidence: a session id, or a fingerprint plus the re-run result;
- the undecided files, with what was found for each;
- the check_evidence errors and warnings before and after, and the kinds of errors fixed;
- the export result (files written, files blocked) and the raw_check FAIR error count;
- anything odd, especially the scripts that regenerate pages (see below).

## Review in the main session

- Rerun the gate yourself before you accept a report: `fair_stamp.py --check`, `check_evidence.py --strict`, `raw_check.py --wiki`. An agent may have read "skip step 3" as "skip steps 3 to 5".
- Check every `@<commit>` against the logs. If it is the commit of the day of the rollout, it is almost always wrong.
- Decide the undecided files from the evidence in the report. Where it is thin, read the head of the file.
- Push every repository you committed to, in a separate command, so the pre-push leak check runs.

## Generators keep the layer only if they carry it over

A script that rewrites wiki pages from scratch drops `sensitivity`, `id`, `derived_by` and `cites`. `catalog_index.py` therefore copies these lines from the page on disk (`keep_stamp`). Any other generator needs the same treatment, or a stamp run after it. A generator that prints computed numbers (counts, totals) fails `--strict`. It must leave those numbers out, or mark the lines `<!-- own-figures -->` in `output/`. Fixing the generated file by hand lasts only until the next rebuild.
