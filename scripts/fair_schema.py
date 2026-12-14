"""FAIR frontmatter schema for llm-wiki roots, shared by raw_check.py, fair_stamp.py and the converters.

Not a command. Design: docs/fair-layer.md.

- Files in scope: every .md under raw/, wiki/ and output/ of a wiki root, except _index.md
  and anything under a hidden folder.
- Required after stamping: id, title, derived_by. sensitivity may be implicit (missing
  means internal); an unknown value counts as confidential. license and language are
  product-level (.audit/fair/product.json, fair_product.py); a file may state its own.
- State files in <root>/.audit/fair/: ids.csv (written by fair_stamp.py), tombstones.csv
  (identifiers that are gone; check_evidence.py reads both, and the git history of ids.csv)
  and links.csv (from_id, type, to_id: what each article and output cites).
- A root counts as stamped once <root>/.audit/fair/ids.csv exists: missing fields are then
  errors instead of warnings.
- New fields are appended at the end of the frontmatter with JSON-quoted values. Malformed
  frontmatter (an opening --- with no closing one) reads as empty, never a crash.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

REQUIRED = ("id", "title", "derived_by")
SCOPE = ("raw", "wiki", "output")
IDS_CSV = Path(".audit/fair/ids.csv")
IDS_HEADER = ("id", "path", "source", "date", "sensitivity")
TOMBS_CSV = Path(".audit/fair/tombstones.csv")
TOMBS_HEADER = ("id", "last_path", "source", "removed", "reason")
LINKS_CSV = Path(".audit/fair/links.csv")
LINKS_HEADER = ("from_id", "type", "to_id")
LEVELS = ("internal", "confidential")  # ordered: later is stricter
DERIVED_FIXED = ("model", "human", "transcribed", "transcribed+verified")
DERIVED_SCRIPT = re.compile(r"^script:[A-Za-z0-9_.-]+@[0-9a-f]{4,40}$|^script:[A-Za-z0-9_.-]+@unknown$")
ID_RE = re.compile(r"^[a-z][a-z0-9-]*:\S+$")
KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):[ \t]*(.*)$")
KIT = Path(__file__).resolve().parent.parent


# --- frontmatter -----------------------------------------------------------

def _bounds(lines: list[str]):
    """(start, end) line indexes of the opening and closing ---, None if there is no
    frontmatter, or "malformed" when it opens and never closes."""
    if not lines or lines[0].lstrip("﻿").strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return 0, i
    return "malformed"


def state(text: str) -> str:
    """'ok', 'none' (no frontmatter) or 'malformed'."""
    b = _bounds(text.splitlines())
    return "none" if b is None else "malformed" if b == "malformed" else "ok"


def unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        try:
            out = json.loads(v)
            return out if isinstance(out, str) else v
        except ValueError:
            return v[1:-1]
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def read(text: str) -> dict:
    """Top-level scalar fields of the frontmatter; {} when it is missing or malformed."""
    lines = text.splitlines()
    b = _bounds(lines)
    if not isinstance(b, tuple):
        return {}
    fm = {}
    for line in lines[1:b[1]]:
        m = KEY_RE.match(line)
        if m:
            fm[m.group(1)] = unquote(m.group(2))
    return fm


def append(text: str, fields: dict) -> str:
    """Append `key: "value"` lines at the end of the frontmatter (a new block when there is
    none). Raises ValueError on malformed frontmatter. Keeps the file's line endings."""
    if not fields:
        return text
    nl = "\r\n" if "\r\n" in text else "\n"
    new = [f"{k}: {json.dumps(str(v), ensure_ascii=False)}" for k, v in fields.items()]
    lines = text.splitlines(keepends=True)
    b = _bounds([l.rstrip("\r\n") for l in lines])
    if b == "malformed":
        raise ValueError("malformed frontmatter")
    if b is None:
        return nl.join(["---", *new, "---"]) + nl + text
    end = b[1]
    return "".join(lines[:end]) + "".join(l + nl for l in new) + "".join(lines[end:])


def put(text: str, key: str, raw: str | None) -> str:
    """Set a top-level field to `key: <raw>` (raw is written as given, e.g. a JSON list),
    replacing the old line and any indented or `- ` lines under it; raw None removes the
    field. A missing field is appended at the end of the frontmatter. Raises ValueError on
    malformed frontmatter. Keeps the file's line endings."""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    b = _bounds([l.rstrip("\r\n") for l in lines])
    if b == "malformed":
        raise ValueError("malformed frontmatter")
    if b is None:
        return text if raw is None else nl.join(["---", f"{key}: {raw}", "---"]) + nl + text
    end = b[1]
    for i in range(1, end):
        m = KEY_RE.match(lines[i].rstrip("\r\n"))
        if m and m.group(1) == key:
            j = i + 1
            while j < end and (lines[j][:1] in (" ", "\t") or lines[j].startswith("- ")):
                j += 1
            new = [] if raw is None else [f"{key}: {raw}{nl}"]
            return "".join(lines[:i] + new + lines[j:])
    if raw is None:
        return text
    return "".join(lines[:end]) + f"{key}: {raw}{nl}" + "".join(lines[end:])


def fm_lines(fields: dict) -> list[str]:
    """The same `key: "value"` lines, for converters that build their frontmatter as a list."""
    return [f"{k}: {json.dumps(str(v), ensure_ascii=False)}" for k, v in fields.items() if v]


# --- values ----------------------------------------------------------------

def level(value: str | None) -> str:
    """Effective sensitivity: missing means internal, an unknown value confidential."""
    if not value:
        return "internal"
    return value if value in LEVELS else "confidential"


def valid_derived_by(value: str) -> bool:
    return value in DERIVED_FIXED or bool(DERIVED_SCRIPT.match(value))


_COMMIT: list[str] = []


def kit_commit() -> str:
    if not _COMMIT:
        try:
            r = subprocess.run(["git", "-C", str(KIT), "rev-parse", "--short", "HEAD"],
                               capture_output=True, text=True, timeout=10)
            _COMMIT.append(r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else "unknown")
        except (OSError, subprocess.SubprocessError):
            _COMMIT.append("unknown")
    return _COMMIT[0]


def derived_by_script(script: str) -> str:
    """`script:<name>@<kit-commit>` for a converter, from its __file__ or name."""
    return f"script:{Path(script).stem}@{kit_commit()}"


# --- identifiers -----------------------------------------------------------

def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "x"


CONF_API = re.compile(r"^confluence:([^/\s]+)/pageId=(\d+)(?:/attachment/(.+))?$")
CONF_SNAP = re.compile(r"^confluence:[^/\s]+/([^/\s]+)/[a-z]+=(\d+)(?:/attachment/(.+))?$")
JIRA_KEY = re.compile(r"^jira:([A-Z][A-Z0-9_]*-\d+)\b(?:.*?/attachment/(.+))?")
JIRA_TITLE = re.compile(r"^Jira ([A-Z][A-Z0-9_]*-\d+):")
JIRA_UNPARENTED = re.compile(r"^Jira ([A-Z][A-Z0-9_]*) unparented issues: (.+)$")
JIRA_INDEX = re.compile(r"^Jira ([A-Z][A-Z0-9_]*) index:")


def system_id(source: str, title: str = "") -> str | None:
    """The system form of an exported raw file, or None: conf:<SPACE>:<page-id>,
    jira:<KEY>, with /att:<name> for an attachment converted beside its page."""
    source, title = (source or "").strip(), (title or "").strip()
    for rx in (CONF_API, CONF_SNAP):
        m = rx.match(source)
        if m:
            return f"conf:{m.group(1)}:{m.group(2)}" + (f"/att:{_slug(m.group(3))}" if m.group(3) else "")
    m = JIRA_KEY.match(source)
    if m:
        return f"jira:{m.group(1)}" + (f"/att:{_slug(m.group(2))}" if m.group(2) else "")
    if source.startswith("jira:"):  # one CSV export behind many files: the title names the group
        m = JIRA_TITLE.match(title)
        if m:
            return f"jira:{m.group(1)}"
        m = JIRA_UNPARENTED.match(title)
        if m:
            return f"jira:{m.group(1)}/unparented-{_slug(m.group(2))}"
        m = JIRA_INDEX.match(title)
        if m:
            return f"jira:{m.group(1)}/index"
    return None


def hash_id(prefix: str, source: str, relpath: str) -> str:
    return f"{prefix}:{hashlib.sha1((source + '|' + relpath).encode('utf-8')).hexdigest()[:12]}"


def prefix_for(rel: Path) -> str:
    """raw/<category>/… gives the category (notes, articles, papers, repos, data); wiki/ gives
    wiki, output/ gives out."""
    top = rel.parts[0]
    if top == "wiki":
        return "wiki"
    if top == "output":
        return "out"
    return _slug(rel.parts[1]) if len(rel.parts) > 2 else "raw"


# --- roots -----------------------------------------------------------------

def in_scope(rel: Path) -> bool:
    return (len(rel.parts) >= 2 and rel.parts[0] in SCOPE and rel.suffix == ".md"
            and rel.name != "_index.md" and not any(p.startswith(".") for p in rel.parts))


def root_of(path: Path) -> Path | None:
    """The wiki root a file belongs to: the parent of its nearest raw/, wiki/ or output/
    folder that looks like a root (has _index.md, config.md or .audit/), else the parent
    of the nearest such folder that has raw/. So a repository folder that happens to be
    called wiki/ does not make the folder above it a root."""
    path = path.resolve()
    fallback = None
    for d in path.parents:
        if d.name in SCOPE:
            r = d.parent
            if (r / "_index.md").exists() or (r / "config.md").exists() or (r / ".audit").is_dir():
                return r
            if (r / "raw").is_dir():
                fallback = fallback or r
    return fallback


def stamped(root: Path) -> bool:
    return (root / IDS_CSV).is_file()


def read_rows(path: Path) -> list[dict]:
    """Rows of a state CSV (ids.csv, tombstones.csv) that have an id; [] when the file is absent."""
    path = Path(path)
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("id")]


def past_paths(root: Path) -> dict:
    """{path: id} for every path an identifier held in the git history of
    <root>/.audit/fair/ids.csv, uncommitted changes included; the newest holder of a path
    wins. {} outside a git checkout or when ids.csv was never committed."""
    out: dict = {}
    # the working tree against HEAD first, then each commit, newest first
    for cmd in (["diff", "HEAD"], ["log", "--format=", "-p"]):
        try:
            r = subprocess.run(["git", "-C", str(root), *cmd, "--no-color", "--no-ext-diff", "--",
                                IDS_CSV.as_posix()], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return out
        if r.returncode != 0:
            continue
        added: list = []
        removed: list = []
        for line in r.stdout.splitlines() + ["diff end"]:
            if line.startswith("diff "):  # one commit's diff ends: its added rows are newer
                for row in added + removed:
                    out.setdefault(row[1], row[0])
                added, removed = [], []
            elif line[:1] in "+-" and not line.startswith(("+++", "---")):
                row = next(csv.reader([line[1:]]), [])
                if len(row) >= 2 and row[0] != "id":
                    (added if line[0] == "+" else removed).append(row)
    return out


def missing(fm: dict) -> list[str]:
    """Required fields a file in scope lacks."""
    return [k for k in REQUIRED if not fm.get(k)]
