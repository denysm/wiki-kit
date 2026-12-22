---
title: "Desk check: duckdb/duckdb v2.0.1"
source: https://github.com/duckdb/duckdb/tree/v2.0.1
type: repos
authors: ["Stichting DuckDB Foundation"]
source_date: 2026-11-20
ingested: 2026-12-22
repo: duckdb/duckdb
kind: library
version: "2.0.1"
licence: MIT
tags: [catalog, desk-check, kind-library, duckdb, sql, analytics, parquet, python]
summary: "duckdb/duckdb v2.0.1 read from a sparse read-only clone and from the Python wheel in a throwaway venv: in-process analytical SQL engine, MIT; the wheel links core_functions, icu, json and parquet statically; known extensions install and load themselves from four extension hosts unless switched off; no telemetry strings found; the settings that lock it to named folders."
sensitivity: internal
derived_by: "model"
id: "repos:3c536cb26d12"
---

# Desk check: duckdb/duckdb v2.0.1

Read from a sparse, blob-less clone of tag `v2.0.1` (commit `8d78114e90a53823803660bf821f6073ac87da8c`, committed 2026-11-19) at `$EXTERNAL/duckdb`, and from the Python wheel `duckdb==2.0.1` installed into a throwaway venv in a session scratch folder. The clone holds only the files named below; it was not built or modified. Checked 2026-12-22. Version read by this desk check: 2.0.1.

## Repository facts

- README: "DuckDB is a high-performance analytical database system." It has "a rich SQL dialect with support far beyond basic SQL": "arbitrary and nested correlated subqueries, window functions, collations, complex types (arrays, structs, maps)". Clients: "a standalone CLI application" and clients for Python, R, Java, Wasm and others. Data import: "For CSV files and Parquet files, data import is as simple as referencing the file in the FROM clause".
- `LICENSE`: "Copyright 2018-2026 Stichting DuckDB Foundation", an MIT text. `gh api` reports `MIT`.
- The Python client lives in its own repository: the wheel's `METADATA` names "Source, https://github.com/duckdb/duckdb-python", summary "DuckDB in-process database", `Requires-Python: >=3.11.0`; `pip show` lists no dependencies.
- Wheel contents: `duckdb/` (Python layer, type stubs), `_duckdb.abi3.so` (50961296 bytes, the engine) and `adbc_driver_duckdb`.

## Freshness (checked 2026-12-22 through `gh api`)

- `gh api repos/duckdb/duckdb`: `pushed_at` 2026-12-22T12:06:56Z, licence MIT, not archived.
- `gh api repos/duckdb/duckdb/releases/latest`: tag `v2.0.1`, published 2026-11-20T13:34:16Z. `duckdb/duckdb-python` latest release: `v2.0.1`, published 2026-11-20T13:39:35Z.
- Release notes of v2.0.1: "This is a bug fix release for various issues discovered after we released v2.0.0."

## Network and safety

- Extensions bundled in the wheel, from `duckdb_extensions()` in the venv: `core_functions`, `icu`, `json`, `parquet`, each `STATICALLY_LINKED`. So CSV, JSON and Parquet work with no download.
- Defaults read from `duckdb_settings()` in the venv: `autoinstall_known_extensions` true, `autoload_known_extensions` true, `enable_external_access` true, `allow_community_extensions` true, `lock_configuration` false.
- `src/include/duckdb/main/settings.hpp`: autoinstall is "Whether known extensions are allowed to be automatically installed when a query depends on them."; `enable_external_access`: "Allow the database to access external state, e.g. through loading/installing modules, COPY TO/FROM, CSV readers, pandas replacement scans, etc."; `allowed_directories`: "List of directories, and directory prefixes, that are ALWAYS allowed to be queried, even when enable_external_access is false."; `lock_configuration`: "Whether configurations can be altered."
- Hosts compiled into `_duckdb.abi3.so` (`strings`): `http://extensions.duckdb.org`, `http://community-extensions.duckdb.org`, `http://nightly-extensions.duckdb.org`, `http://community-extensions.duckdb-backup.org`. A query that needs a known extension that is not bundled downloads it from there by default.
- Telemetry: `strings` on the engine found no "telemetry", "posthog" or "segment.io"; the "analytics" hits are words of the compression dictionary embedded in the binary, not endpoints. The Python layer (`duckdb/`, `adbc_driver_duckdb/`) has no `urlopen`, `requests.` or `http.client`. Not traced further.

## Parts

For a library a part is a module or main entry point. Read: the README, `LICENSE`, the extension READMEs named, `settings.hpp` (the settings above), `.github/config/in_tree_extensions.cmake` (it includes `core.cmake` and `cloud.cmake`, not checked out), and the wheel.

- **Python client `duckdb`** (`connect`, `execute`, `sql`): the wheel. In 2.0.1 a relation keeps no result: `fetchone()` on a relation raises "Relations no longer have fetchone(): a relation keeps no result between calls, so every call runs it again." Use a cursor from `connect().execute()`.
- **`read_csv`**: core CSV reader (README, data import).
- **`json` extension**: `read_json`, the `JSON` type; bundled.
- **`parquet` extension**: Parquet read and `COPY ... (FORMAT parquet)`; bundled.
- **`core_functions`**: README: "the set of functions that is included in the core system. These functions are bundled with every installation of DuckDB."
- **`icu`**: README: "the collations, time zones and calendar systems that DuckDB needs for its date and time functions".
- **Access settings** (`enable_external_access`, `allowed_directories`, `lock_configuration`, `autoinstall_known_extensions`, `autoload_known_extensions`): quoted above.
- **Extensions fetched on demand** (for example `httpfs`, `delta`): `extension/delta/README.md`: "This in-tree Delta extension source is now maintained in https://github.com/duckdb/duckdb-delta/." Not read further.
- **CLI `duckdb`**: named in the README; not installed.
- **`adbc_driver_duckdb`**: present in the wheel; not read.

## Cost of this desk check

Part of one session that also ran the trial; the session cost is in the trial record.
