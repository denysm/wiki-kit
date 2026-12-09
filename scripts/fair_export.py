#!/usr/bin/env python3
"""Export a wiki root to a shareable folder, neutralise the copies and check them for leaks.

Usage:
  fair_export.py ROOT --to DIR [--audience internal|confidential] [--include-unverified]
                 [--overlay DIR] [--names FILE ...] [--patterns FILE] [--host NAME ...]
  fair_export.py ROOT --check-only [same options, no --to]

Design: docs/fair-layer.md, step 7. The source root is only read; every change is made
to the copies.

What is copied (paths kept, relative to ROOT):
- every .md under raw/, wiki/ and output/ (fair_schema.py scope: no _index.md, no hidden
  folders) whose level fits the audience: `internal` takes files at level internal,
  `confidential` takes both levels (missing sensitivity = internal, unknown = confidential).
  The default audience is internal, the narrower export.
- for --audience internal, a file with no explicit `sensitivity:` is unverified: its level
  was never decided. It is left out unless --include-unverified.
- never: *.local.md (copies of corporate systems never leave the machine), _index.md
  (it lists files that were left out), files that are not UTF-8 text (they cannot be
  checked). Other text files (csv, json, ...) carry no level: they count as unverified.
- --overlay DIR: every file of DIR is copied over the selection at the same relative
  path, whatever its level (the owner chose it); it is neutralised and checked like the rest.

Neutralising (copies only, one line stays one line, so line citations hold):
- home folders /Users/<name>, /home/<name> and C:\\Users\\<name> become ~ (the rest of the
  path is kept; /Users/Shared and C:\\Users\\Public are no one's home and stay);
- machine names become <host>: this machine's host name (without .local) and each --host.

Checks over the neutralised copies, as leak_check.py does for the kit:
- secrets: the raw_check.py secret rules (raw_check.py --patterns FILE adds internal
  hosts); internal URLs, hosts and infrastructure ids are counted, not blocked;
- private names: each line of each --names FILE is a case-insensitive regex (default
  ~/.config/wiki-kit/private-names.txt, the kit's list; for an export that may name the
  owner's organisation, give a list made for that audience). File paths are checked too.
A file with a secret or a private name is blocked: it is not written. The export folder
gets leak_report.md: counts per category, up to 60 example lines as `path:line kind`
(a secret or a name shown only as <N chars>; a name in a path as <N chars> too).

DIR safety: DIR may not be ROOT, lie inside ROOT, or contain ROOT. An existing non-empty
DIR is wiped only when it holds .export-marker (written by this script); otherwise the
run refuses. --check-only writes nothing and prints the report.

Exit 0 clean, 1 when a file is blocked, 2 on a refusal or bad arguments.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
import socket
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # sibling import under python3 -I
import fair_schema as fs  # noqa: E402

MARKER = ".export-marker"
REPORT = "leak_report.md"
EXAMPLES = 60
NAMES = Path.home() / ".config/wiki-kit/private-names.txt"
_END = r"(?=[/\\\s\"'`)\]>,;:]|$)"  # a home folder ends at a separator or the end of the path
HOME_RX = [  # /Users/Shared is no one's home
    (re.compile(r"/Users/(?!Shared" + _END + r")[^/\s\"'`)\]>,;:]+" + _END), "~"),
    (re.compile(r"/home/[^/\s\"'`)\]>,;:]+" + _END), "~"),
    (re.compile(r"(?i)\b[A-Z]:\\Users\\(?!Public" + _END + r")[^\\\s\"'`)\]>,;:]+" + _END), "~"),
]


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def host_names(extra: list[str]) -> list[str]:
    names = set(extra)
    try:
        h = socket.gethostname()
    except OSError:
        h = ""
    for n in (h, h.split(".")[0]):
        n = re.sub(r"\.local$", "", n, flags=re.I)
        if n:
            names.add(n)
    return sorted((n for n in names if len(n) >= 3), key=len, reverse=True)


def host_rx(names: list[str]) -> re.Pattern | None:
    if not names:
        return None
    alt = "|".join(re.escape(n) for n in names)
    return re.compile(r"(?<![\w-])(?:" + alt + r")(?:\.local)?(?![\w-])", re.I)


def neutralise(text: str, hosts: re.Pattern | None, counts: Counter) -> tuple[str, list[tuple[int, str]]]:
    """The text with home paths and machine names replaced, and (line, kind) of each change."""
    out, where = [], []
    for n, line in enumerate(text.split("\n"), 1):
        for rx, repl in HOME_RX:
            line, k = rx.subn(repl, line)
            if k:
                counts["home-path"] += k
                where.append((n, "home-path"))
        if hosts:
            line, k = hosts.subn("<host>", line)
            if k:
                counts["machine-name"] += k
                where.append((n, "machine-name"))
        out.append(line)
    return "\n".join(out), where


class Checker:
    def __init__(self, rc, names: list[re.Pattern], extra: list[re.Pattern]) -> None:
        self.rc, self.names, self.extra = rc, names, extra

    def mask(self, s: str) -> str:
        for p in self.names:
            s = p.sub(lambda m: f"<{len(m.group(0))} chars>", s)
        return s

    def path_hits(self, rel: str) -> int:
        return sum(len(p.findall(rel)) for p in self.names)

    def scan(self, text: str) -> list[tuple[int, str, str, int]]:
        """(line, category, kind, length) for every hit; category secret, name or internal."""
        rc = self.rc
        hits = []

        def line_of(pos: int) -> int:
            return text.count("\n", 0, pos) + 1
        for kind, rx, _ in rc.SECRET_PATTERNS:
            if kind == "private-key":
                hits += [(line_of(m.start()), "secret", kind, len(m.group(0))) for m in rx.finditer(text)]
        hits += [(line_of(s), "secret", "aws-secret", e - s) for s, e in rc.aws_secret_spans(text)]
        mark = len(rc.MARK)
        for n, line in enumerate(text.splitlines(), 1):
            red, c = rc.redact(line, self.extra, skip=rc.WHOLE_TEXT_KINDS)
            if c:
                removed = len(line) - len(red) + mark * sum(c.values())
                for kind, k in sorted(c.items()):
                    cat = "internal" if kind in rc.INTERNAL_KINDS else "secret"
                    hits += [(n, cat, kind, removed)] * k
            for p in self.names:
                hits += [(n, "name", "private-name", len(m.group(0))) for m in p.finditer(line)]
        return sorted(hits)


def is_text(data: bytes) -> str | None:
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def select(root: Path, audience: str, unverified: bool, counts: Counter) -> list[tuple[str, Path]]:
    """(relative path, source file) for the files that fit the audience."""
    want = fs.LEVELS.index(audience)
    out = []
    for top in fs.SCOPE:
        d = root / top
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if not p.is_file() or p.is_symlink():
                continue
            rel = p.relative_to(root)
            if any(x.startswith(".") for x in rel.parts):
                continue
            if p.name.endswith(".local.md"):
                counts["skipped: local export"] += 1
                continue
            if p.name == "_index.md":
                counts["skipped: _index.md"] += 1
                continue
            data = p.read_bytes()
            text = is_text(data)
            if text is None:
                counts["skipped: not UTF-8 text"] += 1
                continue
            if p.suffix != ".md":
                if not unverified:
                    counts["skipped: unverified (no level)"] += 1
                    continue
            else:
                fm = fs.read(text)
                if fs.LEVELS.index(fs.level(fm.get("sensitivity"))) > want:
                    counts["skipped: level above the audience"] += 1
                    continue
                if audience == "internal" and "sensitivity" not in fm and not unverified:
                    counts["skipped: unverified (no sensitivity)"] += 1
                    continue
            out.append((rel.as_posix(), p))
    return out


def overlay_files(d: Path) -> list[tuple[str, Path]]:
    return [(p.relative_to(d).as_posix(), p) for p in sorted(d.rglob("*")) if p.is_file() and not p.is_symlink()]


def inside(a: Path, b: Path) -> bool:
    """a is b or lies inside it."""
    return a == b or b in a.parents


def prepare(dest: Path, root: Path) -> str | None:
    """None when dest may be (re)written, else the reason to refuse."""
    if inside(dest, root) or inside(root, dest):
        return f"{dest} overlaps the source root"
    if dest.exists() and not dest.is_dir():
        return f"{dest} is not a folder"
    if dest.is_dir() and any(dest.iterdir()) and not (dest / MARKER).is_file():
        return f"{dest} is not empty and holds no {MARKER}: refusing to wipe it"
    return None


def wipe(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for p in dest.iterdir():
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p)
        else:
            p.unlink()


def report_text(chk: Checker, root: Path, audience: str, counts: Counter, kinds: Counter,
                examples: list[str], blocked: list[str], written: int) -> str:
    lines = ["# Leak report", "",
             f"- root: {chk.mask(root.name)}",
             f"- audience: {audience}",
             f"- files written: {written}",
             f"- files blocked: {len(blocked)}", "",
             "| category | count |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in sorted(counts.items())]
    lines += [f"| {k} | {v} |" for k, v in sorted(kinds.items())]
    if blocked:
        lines += ["", "## Blocked files", ""] + [f"- {b}" for b in blocked]
    if examples:
        lines += ["", f"## Examples (first {EXAMPLES})", ""] + [f"- {e}" for e in examples[:EXAMPLES]]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--to", type=Path, help="export folder")
    ap.add_argument("--audience", choices=fs.LEVELS, default="internal")
    ap.add_argument("--include-unverified", action="store_true",
                    help="also export files whose level was never decided")
    ap.add_argument("--overlay", type=Path, help="folder copied over the selection")
    ap.add_argument("--check-only", action="store_true", help="write nothing, print the report")
    ap.add_argument("--names", type=Path, action="append",
                    help=f"private-names list, one regex per line (repeatable; default {NAMES})")
    ap.add_argument("--patterns", type=Path, help="internal hosts, as raw_check.py --patterns")
    ap.add_argument("--host", action="append", default=[], help="another machine name to neutralise")
    args = ap.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        print(f"fair_export: {args.root} is not a folder", file=sys.stderr)
        return 2
    if not args.check_only and not args.to:
        print("fair_export: --to DIR is required (or --check-only)", file=sys.stderr)
        return 2
    if args.overlay and not args.overlay.is_dir():
        print(f"fair_export: overlay {args.overlay} is not a folder", file=sys.stderr)
        return 2
    dest = args.to.resolve() if args.to else None
    if dest is not None and not args.check_only:
        why = prepare(dest, root)
        if why:
            print(f"fair_export: {why}", file=sys.stderr)
            return 2

    rc, lc = load("raw_check"), load("leak_check")
    name_files = args.names or [NAMES]
    names = []
    for f in name_files:
        if f.is_file():
            names += lc.load_names(f)
        elif args.names:
            print(f"fair_export: names list {f} not found", file=sys.stderr)
            return 2
    if not names:
        print(f"warning: no private names list at {NAMES}; names not checked", file=sys.stderr)
    chk = Checker(rc, names, rc.load_patterns(args.patterns))
    hosts = host_rx(host_names(args.host))

    counts: Counter = Counter()
    files = dict(select(root, args.audience, args.include_unverified, counts))
    if args.overlay:
        over = overlay_files(args.overlay)
        counts["overlay files"] += len(over)
        files.update(over)

    kinds: Counter = Counter()
    examples, blocked, out = [], [], {}
    for rel, src in sorted(files.items()):
        text = is_text(src.read_bytes())
        if text is None:  # an overlay file that is not text
            counts["skipped: not UTF-8 text"] += 1
            continue
        text, changed = neutralise(text, hosts, counts)
        examples += [f"{chk.mask(rel)}:{n} {k}" for n, k in changed]
        hits = chk.scan(text)
        block = False
        if chk.path_hits(rel):
            kinds["name private-name in a path"] += 1
            examples.append(f"{chk.mask(rel)} private-name in the path")
            block = True
        for n, cat, kind, length in hits:
            kinds[f"{cat} {kind}"] += 1
            shown = f" <{length} chars>" if cat in ("secret", "name") else ""
            examples.append(f"{chk.mask(rel)}:{n} {kind}{shown}")
            block = block or cat in ("secret", "name")
        if block:
            blocked.append(chk.mask(rel))
        else:
            out[rel] = text

    report = report_text(chk, root, args.audience, counts, kinds, examples, blocked,
                         0 if args.check_only else len(out))
    if args.check_only:
        sys.stdout.write(report)
    else:
        wipe(dest)
        (dest / MARKER).write_text("written by fair_export.py; this folder is wiped on the next export\n",
                                   encoding="utf-8")
        for rel, text in out.items():
            p = dest / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("w", encoding="utf-8", newline="") as f:
                f.write(text)
        (dest / REPORT).write_text(report, encoding="utf-8")
        print(f"fair_export: {len(out)} files written to {dest}, {len(blocked)} blocked; report {dest / REPORT}")
    for b in blocked:
        print(f"blocked: {b}", file=sys.stderr)
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
