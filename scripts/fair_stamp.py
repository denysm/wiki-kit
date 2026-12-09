#!/usr/bin/env python3
"""Stamp stable identifiers and derived_by into a wiki root and write .audit/fair/ids.csv.

Usage:
  fair_stamp.py ROOT [ROOT ...] [--check] [--dry-run] [--derived-by GLOB=VALUE ...]

ROOT is a wiki root (a hub topic or a project .wiki/). Files in scope: every .md under
raw/, wiki/ and output/ except _index.md and hidden folders (fair_schema.py). Design:
docs/fair-layer.md, step 3.

id, where missing (an existing id is never overwritten; raw files first, then wiki/, then output/):
- an export: conf:<SPACE>:<page-id> from `source: confluence:<SPACE>/pageId=<id>` (or a
  browser snapshot's confluence:<site>/<SPACE>/<kind>=<id>), jira:<KEY> from `source: jira:<KEY>`
  or a `Jira <KEY>: …` title, /att:<name> for an attachment. When that form is already held
  by a file in another folder, this one gets `@<its folder>`; in the same folder it is a duplicate.
- else <prefix>:<sha1(source + "|" + relpath)[:12]>: prefix is the raw category (notes,
  articles, papers, repos, data) for raw/<category>/…, wiki for wiki/, out for output/.

derived_by, where missing: the first --derived-by GLOB=VALUE whose glob matches the path
relative to the root (fnmatch, so * crosses folders: 'raw/notes/*=human'); else `model` for
wiki/ and output/. A raw file no rule matches stays without it and is counted as undecided
(raw_check.py --wiki reports it as an error once the root is stamped). VALUE is one of
model, human, transcribed, transcribed+verified or script:<name>@<commit>.

ids.csv (id, path, source, date, sensitivity; sorted by path): date is source_date, else
updated; sensitivity is the effective level (missing = internal, unknown = confidential).
A row of the previous ids.csv whose *.local.md file is absent is kept (local-missing: a
clone without local exports is normal). A file whose id moved to a new path is printed.

Exit 1 on duplicate identifiers (up to 3 examples; nothing is written), and with --check
when a stamp run would change a file or ids.csv. --dry-run prints what would change and
writes nothing. Several roots: identifiers shared across roots are reported as information.
"""
from __future__ import annotations

import argparse
import csv
import fnmatch
import io
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling import under python3 -I
import fair_schema as fs  # noqa: E402

ORDER = {"raw": 0, "wiki": 1, "output": 2}


def files_of(root: Path) -> list[Path]:
    out = []
    for top in fs.SCOPE:
        d = root / top
        if d.is_dir():
            out += [p for p in d.rglob("*.md") if p.is_file() and fs.in_scope(p.relative_to(root))]
    return sorted(out, key=lambda p: (ORDER[p.relative_to(root).parts[0]], p.relative_to(root).as_posix()))


def read_ids(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("id")]


def csv_text(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fs.IDS_HEADER, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def parse_rules(specs: list[str]) -> list[tuple[str, str]]:
    rules = []
    for s in specs:
        glob, sep, value = s.rpartition("=")
        if not sep or not glob or not fs.valid_derived_by(value):
            raise SystemExit(f"bad --derived-by {s!r}: want GLOB=VALUE, VALUE one of "
                             f"{', '.join(fs.DERIVED_FIXED)} or script:<name>@<commit>")
        rules.append((glob, value))
    return rules


def derived_for(rel: str, rules: list[tuple[str, str]]) -> str | None:
    for glob, value in rules:
        if fnmatch.fnmatchcase(rel, glob):
            return value
    return None if rel.startswith("raw/") else "model"


def stamp(root: Path, rules: list[tuple[str, str]], write: bool, verbose: bool) -> dict:
    """Stamp one root; returns counts and the final id -> path map."""
    files = files_of(root)
    texts, fms, rels = {}, {}, {}
    malformed = []
    for p in files:
        rel = p.relative_to(root).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        rels[p], texts[p] = rel, text
        if fs.state(text) == "malformed":
            malformed.append(rel)
        fms[p] = fs.read(text)

    holders = defaultdict(list)  # id -> [rel]
    for p in files:
        if fms[p].get("id"):
            holders[fms[p]["id"]].append(rels[p])
    changes = {}  # path -> fields to append
    undecided = []
    for p in files:
        if rels[p] in malformed:
            continue
        fm, rel, add = fms[p], rels[p], {}
        if not fm.get("id"):
            relp = Path(rel)
            sid = fs.system_id(fm.get("source", ""), fm.get("title", "")) if relp.parts[0] == "raw" else None
            if sid:
                folder = relp.parent.as_posix()
                held = holders.get(sid, [])
                if held and all(Path(h).parent.as_posix() != folder for h in held):
                    sid = f"{sid}@{folder}"
                new = sid
            else:
                new = fs.hash_id(fs.prefix_for(relp), fm.get("source", ""), rel)
            holders[new].append(rel)
            add["id"] = new
        if not fm.get("derived_by"):
            d = derived_for(rel, rules)
            if d:
                add["derived_by"] = d
            else:
                undecided.append(rel)
        if add:
            changes[p] = add

    dups = {i: ps for i, ps in holders.items() if len(ps) > 1}
    res = {"files": len(files), "ids": sum("id" in a for a in changes.values()),
           "derived": sum("derived_by" in a for a in changes.values()), "undecided": undecided,
           "malformed": malformed, "dups": dups, "moved": [], "local_missing": 0, "gone": 0,
           "csv": "unchanged", "changed": bool(changes), "map": {}}
    if dups:
        return res

    rows = []
    for p in files:
        fm = dict(fms[p], **changes.get(p, {}))
        if not fm.get("id"):
            continue
        date = fm.get("source_date", "")
        if not date or date == "unknown":
            date = fm.get("updated", "")
        rows.append({"id": fm["id"], "path": rels[p], "source": fm.get("source", ""), "date": date,
                     "sensitivity": fs.level(fm.get("sensitivity"))})
        res["map"][fm["id"]] = rels[p]
    ids_path = root / fs.IDS_CSV
    old = read_ids(ids_path)
    for r in old:
        now = res["map"].get(r["id"])
        if now and now != r.get("path"):
            res["moved"].append((r.get("path", ""), now))
        elif not now:
            if r.get("path", "").endswith(".local.md") and not (root / r.get("path", "")).exists():
                rows.append({k: r.get(k, "") for k in fs.IDS_HEADER})
                res["local_missing"] += 1
            else:
                res["gone"] += 1
    rows.sort(key=lambda r: (r["path"], r["id"]))
    new_csv = csv_text(rows)
    old_csv = ids_path.read_text(encoding="utf-8") if ids_path.is_file() else None
    if new_csv != old_csv:
        res["csv"] = "written" if write else "would change"
    if verbose:
        for p, add in list(changes.items())[:20]:
            print(f"  {'stamp' if write else 'would stamp'} {rels[p]}: " + ", ".join(f"{k}={v}" for k, v in add.items()))
        if len(changes) > 20:
            print(f"  … {len(changes) - 20} more")
    if write:
        for p, add in changes.items():
            p.write_text(fs.append(texts[p], add), encoding="utf-8")
        if res["csv"] == "written":
            ids_path.parent.mkdir(parents=True, exist_ok=True)
            ids_path.write_text(new_csv, encoding="utf-8")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roots", nargs="+", type=Path)
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 if a stamp run would change something")
    ap.add_argument("--dry-run", action="store_true", help="print what would change; write nothing")
    ap.add_argument("--derived-by", action="append", default=[], metavar="GLOB=VALUE",
                    help="derived_by for files lacking it whose path matches GLOB (first match wins)")
    args = ap.parse_args()
    rules = parse_rules(args.derived_by)
    write = not (args.check or args.dry_run)
    rc = 0
    seen = defaultdict(list)
    for root in args.roots:
        if not any((root / t).is_dir() for t in fs.SCOPE):
            print(f"{root}: not a wiki root (no raw/, wiki/ or output/)", file=sys.stderr)
            rc = 1
            continue
        r = stamp(root, rules, write, verbose=args.dry_run)
        if r["dups"]:
            print(f"{root}: {len(r['dups'])} duplicate id(s), nothing written:")
            for i, ps in list(r["dups"].items())[:3]:
                print(f"  {i}: {', '.join(ps)}")
            print("  give each file its own id (a copy in another folder: append @<folder>)")
            rc = 1
            continue
        for a, b in r["moved"]:
            print(f"  moved: {a} -> {b}")
        for m in r["malformed"][:3]:
            print(f"  malformed frontmatter, skipped: {m}")
        for u in r["undecided"][:3]:
            print(f"  derived_by undecided: {u}")
        if len(r["undecided"]) > 3:
            print(f"  … {len(r['undecided']) - 3} more undecided (give --derived-by GLOB=VALUE)")
        verb = "stamped" if write else "to stamp"
        print(f"{root}: {r['files']} files; {verb} id {r['ids']}, derived_by {r['derived']}; "
              f"undecided {len(r['undecided'])}, malformed {len(r['malformed'])}, moved {len(r['moved'])}, "
              f"local-missing {r['local_missing']}, gone {r['gone']}; ids.csv {r['csv']}")
        if args.check and (r["changed"] or r["csv"] != "unchanged"):
            rc = 1
        for i in r["map"]:
            seen[i].append(str(root))
    shared = {i: rs for i, rs in seen.items() if len(rs) > 1}
    if shared:
        ex = "; ".join(f"{i} in {', '.join(rs)}" for i, rs in list(shared.items())[:3])
        print(f"info: {len(shared)} id(s) shared across roots (not duplicates): {ex}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
