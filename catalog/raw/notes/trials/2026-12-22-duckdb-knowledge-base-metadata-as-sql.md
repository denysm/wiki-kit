---
title: "Trial: DuckDB as a SQL layer over a knowledge base's identifier tables and frontmatter"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-22
ingested: 2026-12-22
repo: duckdb/duckdb
part: "Python client duckdb, read_csv, json extension, parquet extension, access settings"
version: "2.0.1"
status: tried
tags: [catalog, trial, kind-library, duckdb, sql, fair, parquet, knowledge-base]
summary: "DuckDB 2.0.1 in a throwaway venv loaded a 601-file knowledge-base hub (frontmatter, ids.csv, links.csv) in 0.10 s and reproduced the graph script's counts exactly; it found stale identifier tables, provenance values outside the schema and internal files citing confidential ones. Locked to two folders, it refused other files, URLs, unlocking and extension installs. 9 of 13 queries need rewriting for Snowflake; a join-only form over bridge tables gave the same numbers."
sensitivity: internal
derived_by: "model"
id: "notes:a4006b8afdac"
---

# Trial: DuckDB as a SQL layer over a knowledge base's identifier tables and frontmatter

- **Tool and part**: duckdb/duckdb `2.0.1`, Python wheel on Python 3.15.2; parts: the Python client, `read_csv`, the `json` extension (`read_json`, `JSON`, `json_keys`), the `parquet` extension (`COPY ... (FORMAT parquet)`), the access settings. Desk check: `../../repos/duckdb-duckdb-desk-check-2026-12-22.md`.
- **Task, by kind**: test whether a knowledge base's FAIR tables (`ids.csv`, `links.csv` per topic, written by `fair_stamp.py`) and every file's frontmatter work as an analytical layer: counts, joins, drift between files and tables, and whether the same SQL would move to a cloud warehouse.
- **Data**: an organisation-internal knowledge-base hub of 5 topic wikis, 601 Markdown files; `wiki_graph.py stats`: 1307 nodes, 6324 edges (author 627, link 1888, source 1254, supersedes 1, tag 2554), people 62, tags 644. The FAIR tables held 573 rows (`ids.csv`) and 1126 rows (`links.csv`).
- **Sandbox**: `python3 -m venv` in a session scratch folder, `pip install duckdb==2.0.1`; database, NDJSON and Parquet files in the same folder; the hub was only read. Nothing installed outside the venv.
- **Kind of record**: sandbox trial, not real use.

## How it was run

- A trial script extracted each file's frontmatter with `wiki_graph.py`'s own parser (so counts compare with `stats`) into one NDJSON line per file: topic, kind, path, id, `derived_by`, `sensitivity` as written and effective (`fair_schema.level`), category, tags, authors, sources resolved to hub paths, `cites`, and the whole frontmatter as a `JSON` column.
- Before loading, the connection was locked: `autoinstall_known_extensions` and `autoload_known_extensions` false, `allowed_directories` set to the hub and the scratch folder, `enable_external_access` false, `lock_configuration` true. Then `read_json` (explicit column types) and `read_csv` over `topics/*/.audit/fair/*.csv` with `filename = true`.
- `fair_stamp.py --check` ran first on all 5 topics (read-only): 4 clean; one topic had 25 ids to stamp, 6 `derived_by` to stamp and 14 undecided, so its tables were stale.

## Result

- **Speed**: extract 601 files 0.08 s, load 0.02 s; each of 13 queries took 0.6 to 5.0 ms; the whole process 0.26 s wall, 136609792 bytes maximum resident memory. Database file 1585152 bytes.
- **Reconciliation with `wiki_graph.py stats`**: files per topic and kind, people 62, author edges 627, tags 644, tag edges 2554 and source edges 1254 matched exactly (1 source path unresolved: it points outside the hub, into another wiki). Body links (1888) and supersedes (1) were not reproduced: the trial loaded frontmatter only.
- **Drift found by SQL, matching `fair_stamp.py --check`**: in the stale topic, 25 files with no id, 3 ids missing from `ids.csv`, 20 files with no `derived_by` (14 undecided plus 6 to stamp); 0 rows of `ids.csv` pointing at a missing file; 0 sensitivity mismatches between `ids.csv` and frontmatter.
- **Findings beyond `fair_stamp.py --check`** (`raw_check.py` was not run): 5 raw files carry free text in `derived_by`, outside the schema's values; 309 `script:` values end in `@unknown` against 11 with a pinned commit; 103 article-to-source pairs are in `sources:` but not in `cites` (101 of them in 17 files of the stale topic); 2 outputs marked internal cite confidential files (3 citations), a risk for an internal export; one id is shared by 4 topics (the same relative path with no source), so an id is unique per topic only and every join keys on topic and id.
- **`links.csv`**: all 1126 rows resolve through `ids.csv` to a file.
- **JSON column**: `json_keys(fm)` counted the frontmatter keys in use (`title` in 601 files, `tags` 598, `derived_by` 581, `id` 576).
- **Parquet**: `COPY ... (FORMAT parquet)` wrote `files` 345218 bytes, `ids` 38061, `links` 11176, and three bridge tables `file_sources` 34449, `file_tags` 71707, `file_authors` 19401.
- **Lock-down**: refused, each with an error: reading a file outside the allowed folders ("file system operations are disabled by configuration"), a `https://` path (same error), `SET enable_external_access = true` ("Cannot change configuration option"), and `INSTALL httpfs` (permission error on `~/.duckdb/extensions/v2.0.1/osx_arm64`).
- **Two 2.0.1 surprises**: `fetchone()` on a relation is gone (use a cursor from `execute()`); "Combining QUALIFY with GROUP BY ALL is not supported yet", so a QUALIFY query needs an explicit `GROUP BY`.

## Portability to Snowflake

Snowflake support was read from its documentation on 2026-12-22 (pages below); DuckDB support was run in the venv. Nothing was run on Snowflake: no account was used.

| Construct used | DuckDB 2.0.1 | Snowflake (docs) |
|----------------|--------------|------------------|
| `read_csv(..., filename = true)`, `read_json` | runs | different: a stage, `COPY INTO`, `METADATA$FILENAME` (docs.snowflake.com/en/user-guide/querying-metadata) |
| `SET allowed_directories`, `enable_external_access`, `lock_configuration` | runs | no counterpart checked |
| `GROUP BY ALL` | runs; not with QUALIFY | supported (docs.snowflake.com/en/sql-reference/constructs/group-by) |
| `QUALIFY row_number() OVER (...)` | runs | supported (docs.snowflake.com/en/sql-reference/constructs/qualify) |
| `SELECT * EXCLUDE (col)` | runs | supported (docs.snowflake.com/en/sql-reference/sql/select) |
| `count(*) FILTER (WHERE ...)` | runs | no FILTER clause documented; `COUNT_IF` (docs.snowflake.com/en/sql-reference/functions/count_if) |
| `count_if(...)` | runs | supported |
| `unnest(list)`, `FROM t, unnest(t.col) AS u(x)` | runs | not documented; `LATERAL FLATTEN(INPUT => ...)` and `value` (docs.snowflake.com/en/sql-reference/functions/flatten) |
| `LATERAL FLATTEN` | fails: no table function `flatten` | supported |
| `VARCHAR[]` columns | runs | structured `ARRAY(VARCHAR)` or semi-structured `ARRAY` (docs.snowflake.com/en/sql-reference/data-types-structured; page read truncated) |
| `JSON` column, `json_keys(fm)` | runs | `VARIANT` with `col:key::string` (docs.snowflake.com/en/user-guide/querying-semistructured); a `json_keys` counterpart not checked |
| `regexp_extract(s, p, 1)` | runs | different: `REGEXP_SUBSTR(s, p, 1, 1, 'e', 1)` (docs.snowflake.com/en/sql-reference/functions/regexp_substr) |
| `REGEXP_SUBSTR` | fails: no such scalar function | supported |
| `string_agg(DISTINCT x, ' ; ')` | runs | not documented; `LISTAGG` (docs.snowflake.com/en/sql-reference/functions/listagg) |
| `listagg(x, ',')` | runs; `WITHIN GROUP` fails | supported; order unpredictable without `WITHIN GROUP` |
| `ARRAY_CONTAINS(value, array)` | fails (cast error) | supported, value first, `VARIANT` cast for strings (docs.snowflake.com/en/sql-reference/functions/array_contains) |
| `IFF` | fails: no such function | not checked |
| `EXCEPT` | runs | not checked |
| Parquet as the hand-over format | `COPY ... (FORMAT parquet)` runs | `INFER_SCHEMA` reads Parquet (docs.snowflake.com/en/sql-reference/functions/infer_schema); `COPY INTO ... MATCH_BY_COLUMN_NAME` for Parquet from a truncated page read (docs.snowflake.com/en/sql-reference/sql/copy-into-table) |

- Of the 13 analysis queries, 4 use only constructs documented in both (plain aggregates, `CASE`, `GROUP BY ALL`, subqueries); 9 need rewriting (`unnest`, `FILTER`, `string_agg`, `json_keys`). The loader is DuckDB-only.
- A join-only form avoids most rewrites: lists unrolled at load time into bridge tables (`file_sources`, `file_tags`, `file_authors`), `count_if` instead of `FILTER`, an explicit `GROUP BY` with `QUALIFY`. Four queries rewritten this way gave the same numbers in DuckDB: 62, 627, 644, 2554; 1254 and 1; 2 files and 3 citations; the same top 3. Not run on Snowflake.

## Cost

One Claude Code session on Opus with one documentation-reading agent on Sonnet: $3.00 at list prices up to the writing of this record (`claude_usage.py`), agent $0.59. No money for the tool; about 51 MB of disk for the wheel in the venv.
