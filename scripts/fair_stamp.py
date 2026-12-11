#!/usr/bin/env python3
"""Stamp stable identifiers and derived_by into a wiki root and write .audit/fair/ids.csv.

Usage:
  fair_stamp.py ROOT [ROOT ...] [--check] [--dry-run] [--derived-by GLOB=VALUE ...]
                [--reason TEXT] [--retire-local PATH ...]

ROOT is a wiki root (a hub topic or a project .wiki/). Files in scope: every .md under
raw/, wiki/ and output/ except _index.md and hidden folders (fair_schema.py). Design:
docs/fair-layer.md, steps 3, 4 and 8.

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
clone without local exports is normal); --retire-local PATH (relative to the root) turns
that row into a tombstone instead. A file whose id moved to a new path is printed.

tombstones.csv (id, last_path, source, removed, reason; append order): the previous ids.csv,
as it is on disk before this run rewrites it, is compared with the new one, and a row is
appended for each identifier that is gone (removed = today; reason = --reason, else `no
longer in the wiki`, or `local export retired` for --retire-local). An identifier that comes
back leaves the file. A moved file keeps its id, so it is never a tombstone. The file is
created at the first tombstone. Commit both files: check_evidence.py reads tombstones.csv
and the git history of ids.csv to report cited paths that were removed or moved.

cites (articles and outputs; step 8): a one-line JSON list of the identifiers the file
cites, sorted and unique, from the paths in `sources:` and from line citations in the body
(raw/<path>.md:<N>, from the root or ../ from the file; fenced blocks skipped, as in
check_evidence.py). Recomputed on every run, so it follows `sources:`; an empty list
removes the field. A path that moved resolves to its id through the git history of
ids.csv; a path in scope with no live id (missing, removed) is counted as unresolved and
left out; a path out of scope (not a .md under raw/, wiki/, output/) is ignored. In-text
citations stay paths. links.csv (from_id, type, to_id; type `cites`; sorted) holds the
same links and is written with ids.csv.

Exit 1 on duplicate identifiers (up to 3 examples; nothing is written), and with --check
when a stamp run would change a file or ids.csv. --dry-run prints what would change and
writes nothing. Several roots: identifiers shared across roots are reported as information.
"""
from __future__ import annotations

import argparse
import csv
import fnmatch
import json
import io
import posixpath
import sys
from collections import defaultdict
import datetime as dt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling import under python3 -I
import fair_schema as fs  # noqa: E402
import check_evidence as ce  # noqa: E402

ORDER = {"raw": 0, "wiki": 1, "output": 2}


def files_of(root: Path) -> list[Path]:
    out = []
    for top in fs.SCOPE:
        d = root / top
        if d.is_dir():
            out += [p for p in d.rglob("*.md") if p.is_file() and fs.in_scope(p.relative_to(root))]
    return sorted(out, key=lambda p: (ORDER[p.relative_to(root).parts[0]], p.relative_to(root).as_posix()))


def csv_text(rows: list[dict], header=fs.IDS_HEADER) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n", extrasaction="ignore")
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


def cited_paths(text: str, rel: str) -> list[str]:
    """Paths (relative to the root) a file cites: its `sources:` and its line citations."""
    fm, body, _ = ce.split_frontmatter(text.replace("\r\n", "\n"))
    srcs = fm.get("sources") or []
    out = [srcs] if isinstance(srcs, str) else list(srcs)
    fenced = ce.fenced_lines(body)
    for i, line in enumerate(body.splitlines(), 1):
        if i not in fenced:
            out += [m.group(1) for m in ce.LINECITE.finditer(line)]
    here = posixpath.dirname(rel)
    return [posixpath.normpath(posixpath.join(here, p) if p.startswith("../") else p)
            for p in out if p]


def stamp(root: Path, rules: list[tuple[str, str]], write: bool, verbose: bool,
          reason: str | None = None, retire: frozenset = frozenset()) -> dict:
    """Stamp one root; returns counts and the final id -> path map. retire: paths (relative
    to the root) of absent *.local.md rows to tombstone instead of keeping."""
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
           "retired": [], "revived": 0, "csv": "unchanged", "tombs": "unchanged",
           "changed": bool(changes), "map": {}, "new_tombs": [], "cites": 0, "links": 0,
           "unresolved": [], "links_csv": "unchanged"}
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
    old = fs.read_rows(ids_path)
    today = dt.date.today().isoformat()
    gone_rows = []
    for r in old:
        path = r.get("path", "")
        now = res["map"].get(r["id"])
        if now and now != path:
            res["moved"].append((path, now))
        elif not now:
            local_absent = path.endswith(".local.md") and not (root / path).exists()
            if local_absent and path not in retire:
                rows.append({k: r.get(k, "") for k in fs.IDS_HEADER})
                res["local_missing"] += 1
                continue
            if local_absent:
                res["retired"].append(path)
            else:
                res["gone"] += 1
            why = reason or ("local export retired" if local_absent else "no longer in the wiki")
            gone_rows.append({"id": r["id"], "last_path": path, "source": r.get("source", ""),
                              "removed": today, "reason": why})
    rows.sort(key=lambda r: (r["path"], r["id"]))
    new_csv = csv_text(rows)
    old_csv = ids_path.read_text(encoding="utf-8") if ids_path.is_file() else None
    if new_csv != old_csv:
        res["csv"] = "written" if write else "would change"

    # tombstones: kept rows whose id is still gone, then this run's new ones
    tombs_path = root / fs.TOMBS_CSV
    old_tombs = fs.read_rows(tombs_path)
    kept = [t for t in old_tombs if t["id"] not in res["map"]]
    res["revived"] = len(old_tombs) - len(kept)
    known = {t["id"] for t in kept}
    res["new_tombs"] = [g for g in gone_rows if g["id"] not in known]
    all_tombs = kept + res["new_tombs"]
    new_tcsv = csv_text(all_tombs, fs.TOMBS_HEADER)
    old_tcsv = tombs_path.read_text(encoding="utf-8") if tombs_path.is_file() else None
    if new_tcsv != old_tcsv and (all_tombs or old_tcsv is not None):
        res["tombs"] = "written" if write else "would change"
    # cites and links.csv: articles and outputs, against the final id map (kept local rows too)
    by_path = {r["path"]: r["id"] for r in rows}
    past = None
    links = set()
    new_texts = {}
    notes = {p: [f"{k}={v}" for k, v in add.items()] for p, add in changes.items()}
    for p in files:
        rel = rels[p]
        if rel in malformed or rel.startswith("raw/"):
            continue
        own = fms[p].get("id") or changes.get(p, {}).get("id")
        cited = set()
        for c in cited_paths(texts[p], rel):
            to = by_path.get(c)
            if not to and fs.in_scope(Path(c)):
                if past is None:
                    past = fs.past_paths(root)
                to = past.get(c) if past.get(c) in res["map"] else None
                if not to:
                    res["unresolved"].append(f"{rel}: {c}")
            if to and to != own:
                cited.add(to)
        ids_sorted = sorted(cited)
        text = fs.append(texts[p], changes.get(p, {}))
        text = fs.put(text, "cites", json.dumps(ids_sorted, ensure_ascii=False) if ids_sorted else None)
        if text != fs.append(texts[p], changes.get(p, {})):
            res["cites"] += 1
            notes.setdefault(p, []).append(f"cites={len(ids_sorted)}")
        if text != texts[p]:
            new_texts[p] = text
        links |= {(own, "cites", t) for t in ids_sorted}
    res["links"] = len(links)
    res["changed"] = bool(new_texts) or bool(changes)
    links_path = root / fs.LINKS_CSV
    new_lcsv = csv_text([dict(zip(fs.LINKS_HEADER, l)) for l in sorted(links)], fs.LINKS_HEADER)
    old_lcsv = links_path.read_text(encoding="utf-8") if links_path.is_file() else None
    if new_lcsv != old_lcsv:
        res["links_csv"] = "written" if write else "would change"
    for p in changes:
        new_texts.setdefault(p, fs.append(texts[p], changes[p]))
    if verbose:
        items = [(p, notes[p]) for p in files if p in notes]
        for p, what in items[:20]:
            print(f"  {'stamp' if write else 'would stamp'} {rels[p]}: " + ", ".join(what))
        if len(items) > 20:
            print(f"  … {len(items) - 20} more")
        for t in res["new_tombs"]:
            print(f"  would tombstone {t['id']} ({t['last_path']}): {t['reason']}")
    if write:
        for p, text in new_texts.items():
            p.write_text(text, encoding="utf-8")
        if res["csv"] == "written":
            ids_path.parent.mkdir(parents=True, exist_ok=True)
            ids_path.write_text(new_csv, encoding="utf-8")
        if res["tombs"] == "written":
            tombs_path.parent.mkdir(parents=True, exist_ok=True)
            tombs_path.write_text(new_tcsv, encoding="utf-8")
        if res["links_csv"] == "written":
            links_path.parent.mkdir(parents=True, exist_ok=True)
            links_path.write_text(new_lcsv, encoding="utf-8")
    return res


def rel_to(root: Path, spec: str) -> str:
    """A --retire-local PATH as a path relative to root: given relative to the root, or
    absolute or prefixed with the root."""
    p = Path(spec)
    for base in (root.resolve(), root):
        try:
            return (p.resolve() if p.is_absolute() else p).relative_to(base).as_posix()
        except ValueError:
            pass
    return p.as_posix()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roots", nargs="+", type=Path)
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 if a stamp run would change something")
    ap.add_argument("--dry-run", action="store_true", help="print what would change; write nothing")
    ap.add_argument("--derived-by", action="append", default=[], metavar="GLOB=VALUE",
                    help="derived_by for files lacking it whose path matches GLOB (first match wins)")
    ap.add_argument("--reason", help="reason for this run's tombstones (default: no longer in the wiki)")
    ap.add_argument("--retire-local", action="append", default=[], metavar="PATH",
                    help="tombstone the row of this absent *.local.md instead of keeping it")
    args = ap.parse_args()
    rules = parse_rules(args.derived_by)
    write = not (args.check or args.dry_run)
    rc = 0
    seen = defaultdict(list)
    retired = set()
    for root in args.roots:
        if not any((root / t).is_dir() for t in fs.SCOPE):
            print(f"{root}: not a wiki root (no raw/, wiki/ or output/)", file=sys.stderr)
            rc = 1
            continue
        retire = {rel_to(root, s): s for s in args.retire_local}
        r = stamp(root, rules, write, verbose=args.dry_run, reason=args.reason, retire=frozenset(retire))
        retired |= {retire[p] for p in r["retired"]}
        if r["dups"]:
            print(f"{root}: {len(r['dups'])} duplicate id(s), nothing written:")
            for i, ps in list(r["dups"].items())[:3]:
                print(f"  {i}: {', '.join(ps)}")
            print("  give each file its own id (a copy in another folder: append @<folder>)")
            rc = 1
            continue
        for a, b in r["moved"]:
            print(f"  moved: {a} -> {b}")
        for t in r["new_tombs"][:3]:
            print(f"  tombstone: {t['id']} ({t['last_path']})")
        if len(r["new_tombs"]) > 3:
            print(f"  … {len(r['new_tombs']) - 3} more tombstones")
        for m in r["malformed"][:3]:
            print(f"  malformed frontmatter, skipped: {m}")
        for u in r["unresolved"][:3]:
            print(f"  cites unresolved: {u}")
        if len(r["unresolved"]) > 3:
            print(f"  … {len(r['unresolved']) - 3} more unresolved")
        for u in r["undecided"][:3]:
            print(f"  derived_by undecided: {u}")
        if len(r["undecided"]) > 3:
            print(f"  … {len(r['undecided']) - 3} more undecided (give --derived-by GLOB=VALUE)")
        verb = "stamped" if write else "to stamp"
        print(f"{root}: {r['files']} files; {verb} id {r['ids']}, derived_by {r['derived']}; "
              f"undecided {len(r['undecided'])}, malformed {len(r['malformed'])}, moved {len(r['moved'])}, "
              f"local-missing {r['local_missing']}, gone {r['gone']}, retired {len(r['retired'])}, "
              f"revived {r['revived']}; ids.csv {r['csv']}, tombstones.csv {r['tombs']}, "
              f"links.csv {r['links_csv']}; cites {'updated' if write else 'to update'} in {r['cites']}, "
              f"links {r['links']}, unresolved {len(r['unresolved'])}")
        if args.check and (r["changed"] or r["csv"] != "unchanged" or r["tombs"] != "unchanged"
                           or r["links_csv"] != "unchanged"):
            rc = 1
        for i in r["map"]:
            seen[i].append(str(root))
    for s in args.retire_local:
        if s not in retired:
            print(f"--retire-local {s}: no row of an absent *.local.md at that path; nothing retired",
                  file=sys.stderr)
            rc = 1
    shared = {i: rs for i, rs in seen.items() if len(rs) > 1}
    if shared:
        ex = "; ".join(f"{i} in {', '.join(rs)}" for i, rs in list(shared.items())[:3])
        print(f"info: {len(shared)} id(s) shared across roots (not duplicates): {ex}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
