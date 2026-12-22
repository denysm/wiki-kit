---
title: "duckdb/duckdb"
category: reference
kind: library
areas: [knowledge-bases]
repo: duckdb/duckdb
version: "2.0.1"
licence: MIT
desk_checked: 2026-12-22
sources:
  - raw/repos/duckdb-duckdb-desk-check-2026-12-22.md
  - raw/notes/trials/2026-12-22-duckdb-knowledge-base-metadata-as-sql.md
created: 2026-12-22
updated: 2026-12-22
tags: [catalog, card, area-knowledge-bases, kind-library, duckdb, sql, analytics, parquet, python]
confidence: medium
volatility: hot
verified: 2026-12-22
summary: "In-process analytical SQL engine with a Python wheel (MIT, v2.0.1). Tried in a sandbox as a SQL layer over a knowledge base's FAIR tables and frontmatter: 601 files loaded in 0.10 s, the graph script's counts reproduced, drift found; locked to two folders it refused other files, URLs and extension installs. Not in use. 9 of 13 queries need rewriting for Snowflake."
sensitivity: internal
derived_by: "model"
id: "wiki:7be7b22b0a48"
cites: ["notes:a4006b8afdac", "repos:3c536cb26d12"]
---

# duckdb/duckdb

> An in-process SQL database (kind `library`, licence MIT read from `LICENSE`, version `2.0.1` read in a sparse clone and in the wheel): "a high-performance analytical database system". Here it was tried as a SQL layer over a knowledge base's identifier tables (`ids.csv`, `links.csv`) and every file's frontmatter, and as the step that writes Parquet for a warehouse.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Query a knowledge base's frontmatter and identifier tables with SQL: counts, joins, drift between files and tables | Python client `duckdb`, `read_csv`, `json` extension | knowledge-bases |
| Hand a knowledge base's metadata to a data warehouse as Parquet files | `parquet` extension | knowledge-bases |
| Run SQL over local files with no network and no file access outside named folders | Access settings | knowledge-bases |
| Read remote files, Delta or Iceberg tables from SQL | Extensions fetched on demand | knowledge-bases |

## Run it here

- **Clone, read-only, for docs and source only**: `git clone --depth 1 --branch v2.0.1 --filter=blob:none --sparse https://github.com/duckdb/duckdb $EXTERNAL/duckdb`, then `git sparse-checkout set` with only the files to read (README, `LICENSE`, `extension/*/README.md`, `src/include/duckdb/main/settings.hpp`). Never build it. The Python client's source is the separate repository `duckdb/duckdb-python`.
- **Version**: `2.0.1`, the latest release, published 2026-11-20 ("a bug fix release" after v2.0.0). Before relying on this card: `gh api repos/duckdb/duckdb/releases/latest --jq .tag_name`.
- **Trial route**: a throwaway venv in a scratch folder, `pip install duckdb==2.0.1` (no dependencies, Python `>=3.11.0`, about 51 MB), scripts run with the venv's `python -I`. A real install for the kit waits for the user's yes.
- **Sends outward**: a query that needs a known extension that is not bundled downloads it from `extensions.duckdb.org` (or the community, nightly or backup host) by default. No telemetry strings found in the engine or the Python layer.
- **Switch off**, first thing on every connection: `SET autoinstall_known_extensions = false`, `SET autoload_known_extensions = false`, `SET allowed_directories = [...]` (the folders to read and write), `SET enable_external_access = false`, `SET lock_configuration = true`. The trial checked that other files, `https://` paths, unlocking and `INSTALL` are then refused.
- **Do not install**: no global or `--user` pip install, no CLI from a package manager, no `INSTALL` of extensions; the bundled `json` and `parquet` cover CSV, JSON and Parquet.
- **2.0.1 traps**: `fetchone()` on a relation is gone (use a cursor from `execute()`); `QUALIFY` does not combine with `GROUP BY ALL`.

## What's inside

For a library a part is a module or main entry point. Source: the wheel and the clone's README files.

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| Python client `duckdb` | `connect`, `execute`, cursors; a database file or memory; `read_only` connections. | tried | A venv with the wheel | Try for real when a script must answer SQL questions over a knowledge base's metadata. |
| `read_csv` | Core CSV reader; a glob and `filename = true` read many tables at once. | tried | The wheel | Re-check when the identifier tables change columns. |
| `json` extension | `read_json`, the `JSON` type, `json_keys`; bundled. | tried | The wheel | Re-check with nested frontmatter. |
| `parquet` extension | Parquet read and `COPY ... (FORMAT parquet)` write; bundled. | tried | The wheel | Try a load into a warehouse from the written files. |
| Access settings | `enable_external_access`, `allowed_directories`, `lock_configuration`, extension autoinstall and autoload. | tried | Nothing | Re-check on each minor release: defaults allow downloads. |
| `core_functions` | The functions "bundled with every installation". | listed | The wheel | Read when a function seems missing. |
| `icu` | Collations, time zones and calendars; bundled. | listed | The wheel | Read when dates with time zones must be compared. |
| Extensions fetched on demand | `httpfs`, `delta` and others, downloaded from the extension hosts. | listed | Network; code from outside | Read when a remote or lakehouse source must be read; needs the user's yes. |
| CLI `duckdb` | Standalone shell. | listed | A separate binary | Read when SQL must run without Python. |
| `adbc_driver_duckdb` | Arrow Database Connectivity driver in the wheel. | listed | The wheel | Read when a tool speaks ADBC. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-12-22 | SQL layer over a 601-file knowledge base's FAIR tables and frontmatter; portability to a cloud warehouse | Python client `duckdb`, `read_csv`, `json` extension, `parquet` extension, Access settings | Tried: load 0.10 s, counts equal to `wiki_graph.py stats` (people 62, tags 644, source edges 1254); drift and provenance gaps found; lock-down held; 9 of 13 queries need a Snowflake rewrite, a join-only form over bridge tables gave the same numbers | $3.00 at list prices for the session; no money for the tool | [trial](../../raw/notes/trials/2026-12-22-duckdb-knowledge-base-metadata-as-sql.md) |

## Verdict

DuckDB answers SQL questions over a knowledge base's metadata in milliseconds, with no server, and the bundled extensions cover CSV, JSON and Parquet. It reproduced the graph script's counts and found what the stamp check alone did not: provenance values outside the schema, stale `cites`, internal files citing confidential ones. Its defaults download extensions, so every connection must be locked first. Its SQL is not Snowflake's: lists (`unnest`), `FILTER` and `string_agg` need rewriting, so a warehouse hand-over should ship Parquet with bridge tables and use joins, `count_if` and explicit `GROUP BY`. Not in use: move to `in use` only after the user's yes, with a kit script and the switch-off settings built in. Revisit at the next minor release or on the first warehouse load.

## See Also

- [[area-knowledge-bases|Knowledge bases]] ([Knowledge bases](../topics/area-knowledge-bases.md)): area page; the wikis whose metadata it queries
- [[nvk-llm-wiki|nvk/llm-wiki]] (../references/nvk-llm-wiki.md): the knowledge-base engine whose files were loaded
- [[numpy-numpy|numpy/numpy]] (../references/numpy-numpy.md): the kit's one dependency today; DuckDB would be a second

## Sources

- [Desk check: duckdb/duckdb v2.0.1](../../raw/repos/duckdb-duckdb-desk-check-2026-12-22.md): licence, freshness, bundled extensions, default settings, extension hosts, parts.
- [Trial: DuckDB as a SQL layer over a knowledge base's identifier tables and frontmatter](../../raw/notes/trials/2026-12-22-duckdb-knowledge-base-metadata-as-sql.md): the run, the numbers, the lock-down checks and the Snowflake portability table.
