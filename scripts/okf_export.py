#!/usr/bin/env python3
"""Export an llm-wiki topic as an Open Knowledge Format (OKF) v0.3 bundle, and check a bundle.

Usage:
  okf_export.py export ROOT --to DIR [--license SPDX] [--include-local] [--include-confidential]
                [--with-log] [--human-id ID] [--model-actor ACTOR]
  okf_export.py check BUNDLE [--json]

OKF is an export format here, not a storage format: ROOT (a hub topic or a project .wiki/)
is only read, and the bundle is written to DIR. Spec: OKF v0.3 SPEC.md (Apache-2.0); card:
catalog/wiki/references/open-knowledge-format-open-knowledge-format.md.

What goes into the bundle (paths kept relative to ROOT, so relative links still resolve):
- every .md under raw/, wiki/ and output/ (fair_schema.py scope: no _index.md, no hidden
  folders), except *.local.md and files whose effective sensitivity is confidential
  (missing = internal, unknown = confidential; a frontmatter that never closes or a
  sensitivity that cannot be read also counts as confidential); --include-local and
  --include-confidential take them too. Files named index.md or log.md are skipped: the
  names are reserved in OKF.
- Nothing of a left-out file is written: a link, reference definition or HTML href to it
  becomes text (a wikilink without alias becomes "(a file left out of this export)"), its
  sources[] entry gets a generic id, carried values that name it become "withheld". At the
  end every bundle file is searched for the paths, file names, ids and specific file stems
  (a hyphen or digit, 8+ characters) of left-out files, except names an exported file shares;
  a hit, like a file that could not be mapped, is an error: nothing is written, DIR stays as
  it was, exit 1.
- an index.md in every folder, written from the exported files (title and description of
  each), never copied from _index.md, which also lists files that were left out. The root
  index.md has okf_version "0.3", title, description and license from
  .audit/fair/product.json, else from config.md; --license overrides; a licence that is not
  known is left out, never guessed.
- log.md only with --with-log: the topic log regrouped by date, newest first (spec section 9).
  It may name files that were left out: read it before sharing.

Frontmatter mapping (every value is written as JSON, which is valid YAML 1.2):
  category, else type        -> type; a file with neither gets source, article or output
  title, summary, tags        -> title, description, tags
  sources (raw paths)         -> sources[]: id (the raw file's id, else its file stem),
                                 resource (path relative to the file: section 6, rule 3),
                                 title; a source that is not in the bundle keeps only an id
                                 and a scope descriptor, never its path
  source: <URL> of a raw file -> one more sources[] entry with id "origin"
  updated (raw: ingested)     -> generated.at, as a date-time at 00:00 UTC
  derived_by                  -> generated.by: script:<name>@<commit> -> <name>/<commit>;
                                 human -> human:<--human-id, default owner>; model ->
                                 --model-actor (default model:unknown); transcribed and
                                 transcribed+verified -> model:transcribed[+verified]
  status of an ADR (adr-*)    -> proposed: draft, accepted: stable, superseded, rejected,
                                 deprecated: deprecated; superseded_by is the target of the
                                 ADR's own "superseded by" link, else a newer ADR's
                                 "supersedes" link, as a path relative to the file
  any other status            -> x-wikikit-status only (an OKF status outside draft, stable
                                 and deprecated would hide the file from current knowledge)
  sensitivity, confidence, volatility, id and every other key -> x-wikikit-<key> (the
  plugin's `verified: <date>` too: it names no actor, so it is not an OKF verification);
  derived_by and an ADR status are also kept as x-wikikit-derived-by and x-wikikit-status.
Body: [[slug|Title]] becomes [Title](relative/path.md); links to _index.md point to
index.md; a link whose target is not in the bundle (left out, missing, or outside ROOT)
becomes its plain text. Code spans and fenced blocks are not touched.

check BUNDLE: the spec rules a producer can test (sections 3.2, 4, 5, 6, 7, 8, 9, 11): every
.md that is not index.md or log.md has frontmatter with a non-empty type (the spec only warns;
here it is an error); frontmatter parses (the checker reads the JSON subset of YAML 1.2 that
export writes, plus plain scalars and block lists) with no duplicate keys; index.md below the
root and log.md have no frontmatter; the root index.md has okf_version "0.3"; log.md date
headings are YYYY-MM-DD; every link and path field resolves from the folder of its file (a
leading / from the bundle root), stays inside the bundle and matches the case of the file
on disk; no [[wikilink]] is left; generated.by and the other actors have the actor form;
timestamps are RFC 3339 (a date alone in generated.at or verified[].at is a warning: the spec
asks for a date-time there). A value with a literal space in sources[].resource is a scope
descriptor, not a path (a path must percent-encode spaces). export runs check at the end.

DIR safety: DIR may not be ROOT, lie inside ROOT, or contain ROOT. An existing non-empty DIR
is replaced only when it holds .okf-export-marker (written by this script); otherwise the run
refuses. The bundle is built in .<DIR name>.okf-tmp beside DIR and swapped in at the end, so
a failed run keeps the previous bundle. Exit 0 clean, 1 when check or the export finds an
error, 2 on a refusal or bad arguments.
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shutil
import sys
import urllib.parse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # sibling import under python3 -I
import fair_schema as fs  # noqa: E402

OKF_VERSION = "0.3"
MARKER = ".okf-export-marker"
X = "x-wikikit-"
ADR_STATUS = {"proposed": "draft", "accepted": "stable", "superseded": "deprecated",
              "rejected": "deprecated", "deprecated": "deprecated"}
OKF_STATUS = ("draft", "stable", "deprecated")
KNOWN_KEYS = frozenset({
    "type", "title", "description", "resource", "tags", "sources", "usage_window",
    "generated", "verified", "status", "superseded_by", "stale_after", "runtime",
    "parameters", "computation", "executor", "attester", "timestamp"})
ROOT_INDEX_KEYS = frozenset({"okf_version", "title", "description", "license"})
PATH_FIELDS = ("resource", "superseded_by", "computation")

KEY_LINE = re.compile(r"^([A-Za-z_][\w-]*):(?:[ \t]+(.*?))?[ \t]*$")
QKEY_LINE = re.compile(r"""^(["'])([A-Za-z_][\w-]*)\1:(?:[ \t]+(.*?))?[ \t]*$""")
SENS_KEY = re.compile(r"""(?im)^[ \t{,]*["']?sensitivity["']?[ \t]*:""")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
MDLINK = re.compile(r"(!?)\[((?:\\.|[^\]\\])*)\]\(\s*(<[^>]*>|[^)\s]+)(\s+\"[^\"]*\")?\s*\)")
REFDEF = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
WIKILINK = re.compile(r"(!?)\[\[([^\]\n]+?)\]\]")
HTMLREF = re.compile(r"""(\b(?:href|src)\s*=\s*)(["'])(.*?)\2""", re.I)
CODESPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
FOOTNOTE = re.compile(r"\[\^([^\]\s]+)\](?!:)")
ATX = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
DATETIME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})[Tt](\d{2}):(\d{2}):(\d{2})(\.\d+)?([Zz]|[+-](\d{2}):(\d{2}))\Z")
PLACEHOLDER = "(a file left out of this export)"
ACTOR_RE = re.compile(r"^([^\s/:]+/\S+|[A-Za-z][A-Za-z0-9+.-]*:\S+)$")
SPDX_RE = re.compile(r"^\(?[A-Za-z0-9.+-]+(\s+(AND|OR|WITH)\s+\(?[A-Za-z0-9.+-]+\)?)*\)?$")
LOG_ENTRY = re.compile(r"^##\s+\[(\d{4}-\d{2}-\d{2})\]\s*([^|]*?)\s*\|\s*(.*)$")
SUPERSEDED_BY = re.compile(r"\bsuperseded[ _-]by\b", re.I)
SUPERSEDES = re.compile(r"\bsupersedes\b", re.I)
NEGATION = re.compile(r"\b(no|not|never|nor)\b", re.I)


# --- reading the source frontmatter ------------------------------------------

def split_flow(inner: str) -> list:
    """Items of a YAML flow list body `a, "b, c", 'd'` as strings."""
    items, cur, quote, i = [], [], None, 0
    while i < len(inner):
        ch = inner[i]
        if quote:
            cur.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(inner):
                cur.append(inner[i + 1])
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur.append(ch)
        elif ch == ",":
            items.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    items.append("".join(cur))
    return [fs.unquote(s) for s in (x.strip() for x in items) if s]


def scalar(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        try:
            v = json.loads(raw)
            if isinstance(v, list):
                return [x if isinstance(x, str) else json.dumps(x) for x in v]
        except ValueError:
            pass
        return split_flow(raw[1:-1])
    if raw.startswith("{") and raw.endswith("}"):
        try:
            v = json.loads(raw)
            if isinstance(v, dict):
                return v
        except ValueError:
            pass
    return fs.unquote(raw)


def read_source(text: str):
    """(frontmatter dict, body, state) of a wiki file: state is ok, none or malformed.
    Reads top-level scalars, flow and block lists, block scalars and one level of nesting,
    which is what llm-wiki and the kit write."""
    text = text.lstrip("\ufeff")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text, "none"
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}, text, "malformed"
    fm: dict = {}
    key = None
    block = None  # (key, folded) while reading a | or > scalar
    quoted = None  # [key, parts] while a quoted scalar runs over several lines
    plain = None  # key whose plain scalar may continue on indented lines
    for raw in lines[1:end]:
        line = raw.rstrip("\r\n")
        if quoted:
            quoted[1].append(line.strip())
            joined = " ".join(quoted[1])
            if closed(joined):
                fm[quoted[0]] = scalar(joined)
                quoted = None
            continue
        if plain and line[:1] in (" ", "\t") and line.strip() and not line.strip().startswith("- "):
            fm[plain] = f"{fm[plain]} {line.strip()}"
            continue
        plain = None
        if block:
            if line[:1] in (" ", "\t") or not line.strip():
                fm[block[0]].append(line.strip())
                continue
            sep = " " if block[1] else "\n"
            fm[block[0]] = sep.join(fm[block[0]]).strip()
            block = None
        m = KEY_LINE.match(line)
        q = None if m else QKEY_LINE.match(line)
        if m or q:
            key, val = (m.group(1), m.group(2) or "") if m else (q.group(2), q.group(3) or "")
            if val in ("|", ">", "|-", ">-", "|+", ">+"):
                fm[key] = []
                block = (key, val.startswith(">"))
            elif val and val[0] in "\"'" and not closed(val):
                quoted = [key, [val]]
            elif val:
                fm[key] = scalar(val)
                plain = key if isinstance(fm[key], str) and val[:1] not in "\"'" else None
            else:
                fm[key] = None
            continue
        s = line.strip()
        if key is None or not s or s.startswith("#"):
            continue
        if s.startswith("- ") or s == "-":
            if not isinstance(fm.get(key), list):
                fm[key] = []
            fm[key].append(scalar(s[1:]))
        elif line[:1] in (" ", "\t"):
            n = KEY_LINE.match(s)
            if n:
                if not isinstance(fm.get(key), dict):
                    fm[key] = {}
                fm[key][n.group(1)] = scalar(n.group(2) or "")
            elif fm.get(key) is None:
                if s[:1] in "\"'" and not closed(s):
                    quoted = [key, [s]]
                else:
                    fm[key] = scalar(s)
                    plain = key if isinstance(fm[key], str) and s[:1] not in "\"'" else None
    if block:
        sep = " " if block[1] else "\n"
        fm[block[0]] = sep.join(fm[block[0]]).strip()
    if quoted:
        fm[quoted[0]] = " ".join(quoted[1])
    return fm, "".join(lines[end + 1:]), "ok"


def closed(val: str) -> bool:
    """A quoted scalar that ends on this text: the closing quote is not escaped."""
    v = val.rstrip()
    if len(v) < 2 or v[-1] != v[0]:
        return False
    if v[0] == "'":
        return True
    tail = len(v) - 1
    while tail > 0 and v[tail - 1] == "\\":
        tail -= 1
    return (len(v) - 1 - tail) % 2 == 0


def valid_stamp(v) -> bool:
    """An RFC 3339 date-time with an offset, or a full date, with real calendar values."""
    if not isinstance(v, str):
        return False
    m = DATETIME_RE.match(v)
    d = m.group(1) if m else v if DATE_RE.match(v) else None
    if d is None:
        return False
    try:
        date.fromisoformat(d)
    except ValueError:
        return False
    if m:
        hh, mm, ss = int(m.group(2)), int(m.group(3)), int(m.group(4))
        oh, om = int(m.group(7) or 0), int(m.group(8) or 0)
        return hh < 24 and mm < 60 and ss <= 60 and oh < 24 and om < 60
    return True


def as_list(v) -> list:
    if v is None or v == "":
        return []
    return v if isinstance(v, list) else [v]


def text_of(v) -> str:
    if isinstance(v, str):
        return v
    return "" if v is None else json.dumps(v, ensure_ascii=False)


# --- body: code-aware link rewriting -----------------------------------------

def code_ranges(line: str) -> list:
    return [m.span() for m in CODESPAN.finditer(line)]


def in_ranges(pos: int, ranges: list) -> bool:
    return any(a <= pos < b for a, b in ranges)


def prose_lines(body: str):
    """(index, line, in_code) for each line; fenced blocks are code."""
    fence = None
    for i, line in enumerate(body.split("\n")):
        m = FENCE.match(line)
        if fence:
            yield i, line, True
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line.strip()[len(m.group(1)):].strip():
                fence = None
            continue
        if m:
            fence = m.group(1)
            yield i, line, True
            continue
        yield i, line, False


def anchor(heading: str) -> str:
    h = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return re.sub(r" ", "-", h)


def enc(path: str) -> str:
    return urllib.parse.quote(path, safe="/._-~!$&'*+,;=:@")


def link_text(label: str) -> str:
    return label.replace("[", "\\[").replace("]", "\\]")


class Exporter:
    def __init__(self, root: Path, out: Path, args):
        self.root, self.out, self.args = root, out, args
        self.stats = Counter()
        self.all: dict = {}        # rel path -> (fm, body, state)
        self.exported: set = set()  # rel paths (posix) that go into the bundle
        self.left_out: set = set()
        self.stems = defaultdict(list)
        self.dirs: set = set()
        self.reserved: set = set()
        self.errors: list = []
        self.n_withheld = 0

    # -- selection --
    def collect(self):
        for kind in fs.SCOPE:
            base = self.root / kind
            if not base.is_dir():
                continue
            for dirpath, dirs, names in os.walk(base):
                dirs[:] = sorted(d for d in dirs if not d.startswith("."))
                for n in sorted(names):
                    if not n.endswith(".md") or n.startswith("_index") or n.startswith("."):
                        continue
                    p = Path(dirpath) / n
                    if n in ("index.md", "log.md"):
                        self.stats["skipped: reserved name index.md or log.md (rename to export)"] += 1
                        self.reserved.add(p.relative_to(self.root).as_posix())
                        continue
                    if p.is_symlink():
                        self.stats["skipped symlink"] += 1
                        continue
                    rel = p.relative_to(self.root).as_posix()
                    try:
                        text = p.read_text(encoding="utf-8")
                    except (UnicodeDecodeError, OSError):
                        self.stats["skipped unreadable"] += 1
                        continue
                    fm, body, state = read_source(text)
                    self.all[rel] = (fm, body, state)
                    stem = n[:-3]
                    self.stems[stem].append(rel)
                    if stem.endswith(".local"):
                        self.stems[stem[:-6]].append(rel)
                    local = n.endswith(".local.md")
                    sens = fm.get("sensitivity")
                    head = "\n".join(text.lstrip("\ufeff").splitlines()[:60])
                    if state == "malformed":
                        why = "left out: malformed frontmatter (counts as confidential)"
                    elif "sensitivity" in fm and not (isinstance(sens, str) and sens.strip()):
                        why = "left out: sensitivity not readable (counts as confidential)"
                    elif "sensitivity" not in fm and SENS_KEY.search(head):
                        why = "left out: sensitivity not readable (counts as confidential)"
                    elif fs.level(text_of(sens) or None) == "confidential":
                        why = "left out: confidential"
                    else:
                        why = None
                    if local and not self.args.include_local:
                        self.left_out.add(rel)
                        self.stats["left out: *.local.md"] += 1
                    elif why and not self.args.include_confidential:
                        self.left_out.add(rel)
                        self.stats[why] += 1
                    else:
                        self.exported.add(rel)
        for rel in self.exported:
            parent = posixpath.dirname(rel)
            while parent:
                self.dirs.add(parent)
                parent = posixpath.dirname(parent)

    # -- resolution --
    def resolve_rel(self, src_rel: str, target: str):
        """Topic-relative posix path a link target names, or None when it leaves ROOT."""
        clean = urllib.parse.unquote(target).replace("\\", "/")
        base = "" if clean.startswith("/") else posixpath.dirname(src_rel)
        joined = posixpath.normpath(posixpath.join(base, clean.lstrip("/")))
        if joined == ".":
            return ""
        if joined == ".." or joined.startswith("../") or joined.startswith("/"):
            return None
        return joined

    def in_bundle(self, rel: str):
        """The bundle path a topic path maps to, or None."""
        if rel in self.exported:
            return rel
        d, name = posixpath.split(rel)
        if name.startswith("_index") and name.endswith(".md"):
            if d == "" or d in self.dirs:
                return posixpath.join(d, "index.md")
        if rel == "" or rel in self.dirs:
            return rel
        return None

    def relpath(self, src_rel: str, dst_rel: str) -> str:
        return posixpath.relpath(dst_rel or ".", posixpath.dirname(src_rel) or ".")

    def find_slug(self, src_rel: str, slug: str):
        slug = slug.strip()
        if slug.endswith(".md"):
            slug = slug[:-3]
        if "/" in slug:
            for cand in (self.resolve_rel(src_rel, slug + ".md"), slug.lstrip("/") + ".md",
                         "wiki/" + slug.lstrip("/") + ".md"):
                if cand and cand in self.all:
                    return cand
            slug = posixpath.basename(slug)
        cands = self.stems.get(slug, [])
        order = {"wiki": 0, "output": 1, "raw": 2}
        cands = sorted(cands, key=lambda r: (r not in self.exported, order.get(r.split("/")[0], 3), r))
        return cands[0] if cands else None

    # -- body rewriting --
    def rewrite_line(self, src_rel: str, line: str) -> str:
        spans = code_ranges(line)

        def wiki(m):
            if in_ranges(m.start(), spans):
                return m.group(0)
            bang = m.group(1)
            inner = m.group(2).replace("\\|", "|")
            target, _, alias = inner.partition("|")
            target, _, frag = target.partition("#")
            label = (alias or target).strip()
            rel = self.find_slug(src_rel, target)
            dst = self.in_bundle(rel) if rel is not None else None
            if dst is None:
                if rel in self.left_out and not alias:
                    self.stats["wikilink -> placeholder (target left out)"] += 1
                    return PLACEHOLDER
                self.stats["wikilink -> text (target not in bundle)"] += 1
                return link_text(label) if alias else label
            self.stats["wikilink -> link"] += 1
            href = enc(self.relpath(src_rel, dst)) + ("#" + anchor(frag) if frag else "")
            return f"{bang}[{link_text(label)}]({href})"

        def md(m):
            if in_ranges(m.start(), spans):
                return m.group(0)
            bang, label, target, title = m.group(1), m.group(2), m.group(3), m.group(4) or ""
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            if SCHEME.match(target) or target.startswith("#") or target.startswith("//"):
                return m.group(0)
            path, sep, frag = target.partition("#")
            path = path.split("?", 1)[0]
            rel = self.resolve_rel(src_rel, path)
            dst = self.in_bundle(rel) if rel is not None else None
            if dst is None:
                why = self.why_not(rel)
                self.stats[f"link -> text ({why})"] += 1
                return label
            if dst != rel:
                self.stats["link to _index.md -> index.md"] += 1
                href = enc(self.relpath(src_rel, dst)) + (sep + frag if sep else "")
                return f"{bang}[{label}]({href}{title})"
            if " " in target:
                return f"{bang}[{label}]({enc(path)}{sep}{frag}{title})"
            return m.group(0)

        line = WIKILINK.sub(wiki, line)
        spans = code_ranges(line)
        return MDLINK.sub(md, line)

    def why_not(self, rel) -> str:
        if rel is None:
            return "outside the topic"
        if rel in self.left_out:
            return "left out"
        return "not a .md file in scope" if (self.root / rel).exists() else "missing"

    def keep_target(self, src_rel: str, target: str):
        """The target to write for a reference definition or an HTML attribute: unchanged,
        pointed at index.md, or None when it names nothing in the bundle."""
        if SCHEME.match(target) or target.startswith("#") or target.startswith("//"):
            return target
        path, sep, frag = target.partition("#")
        rel = self.resolve_rel(src_rel, path.split("?", 1)[0])
        dst = self.in_bundle(rel) if rel is not None else None
        if dst is None:
            self.stats[f"reference or HTML link dropped ({self.why_not(rel)})"] += 1
            return None
        return target if dst == rel else enc(self.relpath(src_rel, dst)) + sep + frag

    def rewrite_body(self, src_rel: str, body: str) -> str:
        out = body.split("\n")
        for i, line, code in prose_lines(body):
            if code:
                continue
            d = REFDEF.match(line)
            if d:
                t = d.group(1)
                inner = t[1:-1] if t.startswith("<") and t.endswith(">") else t
                kept = self.keep_target(src_rel, inner)
                out[i] = "" if kept is None else line if kept == inner else line[:d.start(1)] + kept + line[d.end(1):]
                continue
            line = self.rewrite_line(src_rel, line)
            spans = code_ranges(line)

            def html(m):
                if in_ranges(m.start(), spans):
                    return m.group(0)
                kept = self.keep_target(src_rel, m.group(3))
                return m.group(1) + m.group(2) + ("#" if kept is None else kept) + m.group(2)

            out[i] = HTMLREF.sub(html, line)
        return "\n".join(out)

    # -- frontmatter mapping --
    def actor(self, derived: str):
        if not derived:
            return None
        if derived.startswith("script:") and fs.DERIVED_SCRIPT.match(derived):
            name, _, commit = derived[len("script:"):].rpartition("@")
            return f"{name}/{commit}"
        if derived == "human":
            return f"human:{self.args.human_id}"
        if derived == "model":
            return self.args.model_actor
        if derived in ("transcribed", "transcribed+verified"):
            return f"model:{derived}"
        return None

    def when(self, fm: dict):
        for k in ("updated", "ingested"):
            v = text_of(fm.get(k)).strip()
            if DATE_RE.match(v):
                try:
                    date.fromisoformat(v)
                    return k, v + "T00:00:00Z"
                except ValueError:
                    continue
            if DATETIME_RE.match(v):
                return k, v
        return None, None

    def is_adr(self, rel: str, fm: dict) -> bool:
        return Path(rel).name.startswith("adr-") or "adr" in [str(t).lower() for t in as_list(fm.get("tags"))]

    def link_targets(self, src_rel: str, line: str) -> list:
        spans, found = code_ranges(line), []
        for m in WIKILINK.finditer(line):
            if not in_ranges(m.start(), spans):
                t = m.group(2).replace("\\|", "|").partition("|")[0].partition("#")[0]
                r = self.find_slug(src_rel, t)
                if r:
                    found.append(r)
        for m in MDLINK.finditer(line):
            if not in_ranges(m.start(), spans):
                t = m.group(3).strip("<>").partition("#")[0]
                if t and not SCHEME.match(t):
                    r = self.resolve_rel(src_rel, t)
                    if r:
                        found.append(r)
        return found

    def superseded_by(self, rel: str, fm: dict, body: str):
        for k in ("superseded_by", "superseded-by"):
            v = text_of(fm.get(k)).strip()
            if v:
                v = v[2:-2].partition("|")[0] if v.startswith("[[") else v
                r = self.find_slug(rel, v) or self.resolve_rel(rel, v)
                if r:
                    return r
        for _, line, code in prose_lines(body):
            plain = CODESPAN.sub(" ", line) if not code else ""
            if plain and SUPERSEDED_BY.search(plain) and not NEGATION.search(plain):
                for t in self.link_targets(rel, line):
                    if t != rel and self.is_adr(t, self.all.get(t, ({},))[0]):
                        return t
        for other, (ofm, obody, _) in sorted(self.all.items()):
            if other == rel or not self.is_adr(other, ofm):
                continue
            for _, line, code in prose_lines(obody):
                plain = CODESPAN.sub(" ", line) if not code else ""
                if plain and SUPERSEDES.search(plain) and not NEGATION.search(plain) and rel in self.link_targets(other, line):
                    return other
        return None

    def map_frontmatter(self, rel: str, fm: dict, body: str):
        out, used = {}, set()
        kind = rel.split("/")[0]
        typ = text_of(fm.get("category")).strip() or text_of(fm.get("type")).strip()
        used.add("category" if text_of(fm.get("category")).strip() else "type")
        if not typ:
            typ = {"raw": "source", "wiki": "article", "output": "output"}.get(kind, "document")
            self.stats["type from folder (no category or type)"] += 1
        out["type"] = typ
        title = text_of(fm.get("title")).strip()
        if not title:
            h = next((ATX.match(l) for _, l, c in prose_lines(body) if not c and ATX.match(l)), None)
            title = h.group(2) if h else Path(rel).stem
        out["title"] = " ".join(title.split())
        used.add("title")
        if text_of(fm.get("summary")).strip():
            out["description"] = " ".join(text_of(fm["summary"]).split())
            used.add("summary")
        tags = [str(t) for t in as_list(fm.get("tags")) if str(t).strip()]
        if tags:
            out["tags"] = tags
        used.add("tags")
        sources, ids = [], set()
        for s in as_list(fm.get("sources")):
            s = text_of(s).strip()
            if not s:
                continue
            r = self.resolve_rel("", s)
            dst = self.in_bundle(r) if r else None
            sfm = self.all.get(r, ({},))[0] if r else {}
            sid = text_of(sfm.get("id")).strip() or Path(s).stem
            if dst:
                entry = {"id": sid, "resource": enc(self.relpath(rel, dst))}
                if text_of(sfm.get("title")).strip():
                    entry["title"] = text_of(sfm["title"]).strip()
                self.stats["sources[] entry with a path"] += 1
            elif r in self.left_out:
                self.n_withheld += 1
                entry = {"id": f"withheld-{self.n_withheld}", "resource": "withheld: left out of this export (local or confidential)"}
                self.stats["sources[] entry withheld"] += 1
            else:
                entry = {"id": sid, "resource": f"not found in the source wiki: {s}"}
                self.stats["sources[] entry not found"] += 1
            base, n = entry["id"], 2
            while entry["id"] in ids:
                entry["id"] = f"{base}-{n}"
                n += 1
            ids.add(entry["id"])
            sources.append(entry)
        used.add("sources")
        origin = text_of(fm.get("source")).strip()
        if kind == "raw" and SCHEME.match(origin) and "://" in origin:
            sources.append({"id": "origin" if "origin" not in ids else "origin-2", "resource": origin})
            self.stats["sources[] origin URL of a raw file"] += 1
        if sources:
            out["sources"] = sources
        derived = text_of(fm.get("derived_by")).strip()
        by = self.actor(derived)
        when_key, at = self.when(fm)
        if by:
            out["generated"] = {"by": by, **({"at": at} if at else {})}
            if when_key:
                used.add(when_key)
            self.stats["generated.by"] += 1
        else:
            self.stats["no generated (derived_by missing or outside the schema)"] += 1
        word = re.match(r"[A-Za-z]+", text_of(fm.get("status")).strip())
        status = word.group(0).lower() if word else ""
        if status and self.is_adr(rel, fm):
            okf = ADR_STATUS.get(status)
            if okf:
                out["status"] = okf
                self.stats[f"ADR status {status} -> {okf}"] += 1
                if status == "superseded":
                    t = self.superseded_by(rel, fm, body)
                    dst = self.in_bundle(t) if t else None
                    if dst:
                        out["superseded_by"] = enc(self.relpath(rel, dst))
                        self.stats["superseded_by"] += 1
                    else:
                        self.stats["superseded ADR without a target in the bundle"] += 1
            else:
                self.stats["ADR status not mapped (kept as x-wikikit-status)"] += 1
        for k, v in fm.items():
            if k in used or k in ("superseded_by", "superseded-by") and "superseded_by" in out:
                continue
            name = k if k.startswith("x-") else X + k.replace("_", "-").lower()
            base, n = name, 2
            while name in out:
                name = f"{base}-{n}"
                n += 1
            out[name] = self.scrub(v if isinstance(v, (list, dict)) else text_of(v))
        return out

    def left_out_tokens(self):
        """(paths and file names, stems and ids) that name a left-out file."""
        if not hasattr(self, "_tokens"):
            kept_names, kept_words = set(), set()
            for rel in self.exported:
                name = posixpath.basename(rel)
                kept_names.add(name)
                kept_words.update({name[:-3], text_of(self.all[rel][0].get("id")).strip()})
            tokens = set()
            for rel in self.left_out:
                name = posixpath.basename(rel)
                stem = name[:-3]
                bare = stem[:-6] if stem.endswith(".local") else stem
                fid = text_of(self.all.get(rel, ({},))[0].get("id")).strip()
                tokens.add(rel)
                if name not in kept_names:
                    tokens.add(name)
                # a stem counts only when it is specific (a hyphen or digit, 8+ characters);
                # an id always does; neither when an exported file has the same one
                for w in (stem, bare):
                    if len(w) >= 8 and re.search(r"[-\d]", w) and w not in kept_words:
                        tokens.add(w)
                if fid and fid not in kept_words:
                    tokens.add(fid)
            self._tokens = [re.compile(r"(?<![\w.-])" + re.escape(t) + r"(?![\w-])") for t in sorted(tokens)]
        return self._tokens

    def names_left_out(self, text: str) -> bool:
        return any(rx.search(text) for rx in self.left_out_tokens())

    def scrub(self, v):
        """A carried value with every item or text that names a left-out file withheld."""
        if not self.left_out:
            return v
        if isinstance(v, list):
            kept = [x for x in v if not self.names_left_out(text_of(x))]
            if len(kept) != len(v):
                self.stats["x-wikikit list items withheld (named a left-out file)"] += len(v) - len(kept)
            return kept
        if isinstance(v, dict):
            return {k: self.scrub(x) for k, x in v.items()}
        if self.names_left_out(text_of(v)):
            self.stats["x-wikikit values withheld (named a left-out file)"] += 1
            return "withheld"
        return v

    # -- writing --
    def write_file(self, rel: str, fm: dict, body: str):
        lines = ["---"]
        for k, v in fm.items():
            if k == "sources":
                lines.append("sources:")
                lines.extend("  - " + json.dumps(e, ensure_ascii=False) for e in v)
            else:
                lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
        lines.append("---")
        text = "\n".join(lines) + "\n" + body
        if not text.endswith("\n"):
            text += "\n"
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def bundle_meta(self) -> dict:
        meta = {"okf_version": OKF_VERSION}
        prod, cfg = {}, {}
        pj = self.root / ".audit" / "fair" / "product.json"
        if pj.is_file():
            try:
                prod = json.loads(pj.read_text(encoding="utf-8"))
            except ValueError:
                prod = {}
        cm = self.root / "config.md"
        if cm.is_file():
            cfg = read_source(cm.read_text(encoding="utf-8", errors="replace"))[0]
        for k in ("title", "description"):
            v = text_of(prod.get(k)).strip() or text_of(cfg.get(k)).strip()
            if v and v != "TBD":
                meta[k] = " ".join(v.split())
        lic = self.args.license or text_of(prod.get("license")).strip()
        if lic and lic != "TBD":
            meta["license"] = lic
        else:
            self.stats["no licence known: root index.md has no license"] += 1
        meta[X + "exported-by"] = f"okf_export/{fs.kit_commit()}"
        return meta

    def write_indexes(self, titles: dict):
        folders = sorted(self.dirs | {""})
        for d in folders:
            concepts = sorted(r for r in self.exported if Path(r).parent.as_posix() == (d or "."))
            subs = sorted(x for x in self.dirs if Path(x).parent.as_posix() == (d or "."))
            parts = []
            if concepts:
                parts.append("# Concepts\n")
                for r in concepts:
                    t, desc = titles[r]
                    entry = f"* [{link_text(t)}]({enc(Path(r).name)})"
                    parts.append(entry + (f" - {desc}" if desc else ""))
                parts.append("")
            if subs:
                parts.append("# Folders\n")
                for s in subs:
                    n = sum(1 for r in self.exported if r.startswith(s + "/"))
                    parts.append(f"* [{Path(s).name}/]({enc(Path(s).name)}/index.md) - {n} concept{'s' if n != 1 else ''}")
                parts.append("")
            if d == "" and (self.out / "log.md").is_file():
                parts += ["# History\n", "* [log.md](log.md) - changes to the topic by date, newest first", ""]
            body = "\n".join(parts)
            if d == "":
                meta = self.bundle_meta()
                head = "---\n" + "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in meta.items()) + "---\n\n"
                intro = f"# {meta.get('title', 'Bundle')}\n\n" + (meta.get("description", "") + "\n\n" if meta.get("description") else "")
                text = head + intro + body
            else:
                text = body
            (self.out / d / "index.md").write_text(text, encoding="utf-8")
            self.stats["index.md written"] += 1

    def write_log(self):
        src = self.root / "log.md"
        if not src.is_file():
            self.stats["no log.md in the topic"] += 1
            return
        groups, order, cur = defaultdict(list), [], None
        for line in src.read_text(encoding="utf-8", errors="replace").splitlines():
            m = LOG_ENTRY.match(line)
            if m:
                day, op, text = m.groups()
                if day not in groups:
                    order.append(day)
                cur = [op.strip(), text.strip()]
                groups[day].append(cur)
            elif cur is not None and line.strip() and not line.startswith("#"):
                cur[1] += " " + line.strip()
            elif line.startswith("## "):
                cur = None
                self.stats["log heading not in the [date] op | text form: skipped"] += 1
        lines = ["# Log", ""]
        for day in sorted(groups, reverse=True):
            lines += [f"## {day}"]
            for op, text in groups[day]:
                text = self.rewrite_line("log.md", text)
                lines.append(f"* **{op}**: {text}" if op else f"* {text}")
            lines.append("")
        (self.out / "log.md").write_text("\n".join(lines), encoding="utf-8")
        self.stats["log entries"] += sum(len(v) for v in groups.values())

    def run(self):
        self.collect()
        titles = {}
        for rel in sorted(self.exported):
            fm, body, state = self.all[rel]
            try:
                okf = self.map_frontmatter(rel, fm, body)
                text = self.rewrite_body(rel, body)
            except Exception as e:  # one odd file must not stop the export
                self.errors.append(f"{rel}: skipped, {type(e).__name__}: {e}")
                continue
            if state == "malformed":
                self.stats["malformed frontmatter: read as body"] += 1
            titles[rel] = (okf["title"], okf.get("description", ""))
            self.write_file(rel, okf, text)
            self.stats["concepts written"] += 1
        self.exported = set(titles)
        if self.args.with_log:
            self.write_log()
        self.write_indexes(titles)
        if self.left_out:
            for p in sorted(self.out.rglob("*.md")):
                rel = p.relative_to(self.out).as_posix()
                if self.names_left_out(p.read_text(encoding="utf-8")):
                    self.errors.append(f"{rel}: names a left-out file (a path, file name or id); "
                                       "edit the source or leave this file out before sharing")


# --- check --------------------------------------------------------------------

def parse_okf_frontmatter(text: str):
    """(fm, body, body_line, problems) for a bundle file; fm None when there is no block.
    Reads `key: <JSON>`, `key: <plain scalar>` and `key:` with `- <item>` lines."""
    text = text.lstrip("\ufeff")
    lines = text.split("\n")
    if not lines or lines[0].rstrip("\r") != "---":
        return None, text, 1, []
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip("\r") == "---"), None)
    if end is None:
        return None, text, 1, [(1, "frontmatter opens with --- and never closes")]
    fm, problems, key = {}, [], None
    for n, raw in enumerate(lines[1:end], start=2):
        line = raw.rstrip("\r")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = KEY_LINE.match(line)
        if m:
            key, val = m.group(1), m.group(2)
            if key in fm:
                problems.append((n, f"duplicate key {key!r}"))
            if val is None or val == "":
                fm[key] = []
                continue
            v = parse_value(val)
            if v is _BAD:
                problems.append((n, f"value of {key!r} does not parse: {val[:60]}"))
                fm[key] = None
            else:
                fm[key] = v
            continue
        s = line.strip()
        if key is not None and (s.startswith("- ") or s == "-") and line[:1] in (" ", "\t", "-"):
            v = parse_value(s[1:].strip()) if s != "-" else None
            if v is _BAD:
                problems.append((n, f"list item of {key!r} does not parse: {s[:60]}"))
            elif isinstance(fm.get(key), list):
                fm[key].append(v)
            else:
                problems.append((n, f"list item under {key!r}, which already has a value"))
            continue
        problems.append((n, f"line not read (the checker reads the JSON subset of YAML 1.2): {s[:60]}"))
    for k, v in list(fm.items()):
        if v == []:
            fm[k] = None
    return fm, "\n".join(lines[end + 1:]), end + 2, problems


_BAD = object()


def parse_value(val: str):
    val = val.strip()
    if not val:
        return None
    if val[0] in "\"[{":
        try:
            return json.loads(val)
        except ValueError:
            if val[0] == "[" and val.endswith("]") and '"' not in val:
                return [x.strip() for x in val[1:-1].split(",") if x.strip()]
            return _BAD
    if val[0] == "'":
        return val[1:-1].replace("''", "'") if val.endswith("'") and len(val) > 1 else _BAD
    if val[0] in "|>&*!%@`":
        return _BAD
    if " #" in val:
        val = val.split(" #", 1)[0].rstrip()
    if val in ("null", "~"):
        return None
    if val in ("true", "false"):
        return val == "true"
    if re.match(r"^[-+]?\d+$", val):
        return int(val)
    if re.match(r"^[-+]?(\.\d+|\d+\.\d*)([eE][-+]?\d+)?$", val):
        return float(val)
    return val


class Checker:
    def __init__(self, bundle: Path):
        self.bundle = bundle.resolve()
        self.findings = []
        self.count = Counter()
        self.types = Counter()
        self._ls: dict = {}

    def add(self, path: Path, line, level: str, rule: str, msg: str):
        rel = path.relative_to(self.bundle).as_posix() if path != self.bundle else "."
        self.findings.append({"path": rel, "line": line, "level": level, "rule": rule, "message": msg})

    def exact(self, p: Path) -> bool:
        """p exists with this exact case for every component under the bundle."""
        try:
            parts = p.relative_to(self.bundle).parts
        except ValueError:
            return False
        cur = self.bundle
        for part in parts:
            if cur not in self._ls:
                try:
                    self._ls[cur] = set(os.listdir(cur))
                except OSError:
                    self._ls[cur] = set()
            if part not in self._ls[cur]:
                return False
            cur = cur / part
        return True

    def resolve(self, src: Path, target: str):
        if SCHEME.match(target) or target.startswith("//"):
            return "url", None
        clean = urllib.parse.unquote(target.split("#", 1)[0].split("?", 1)[0])
        if not clean:
            return "found", src
        base = self.bundle if clean.startswith("/") else src.parent
        cand = Path(os.path.normpath(base / clean.lstrip("/")))
        if cand != self.bundle and self.bundle not in cand.parents:
            return "outside", cand
        if any(part.startswith(".") for part in cand.relative_to(self.bundle).parts):
            return "hidden", cand
        if not cand.exists():
            return "missing", cand
        if not self.exact(cand):
            return "case", cand
        return "found", cand

    def path_field(self, src: Path, field: str, value, scope_ok: bool = False):
        if not isinstance(value, str) or not value:
            self.add(src, 1, "error", "okf-path-field", f"{field} is not a string")
            return
        if scope_ok and " " in value and not SCHEME.match(value):
            self.count["scope descriptors"] += 1
            return
        self.count["path fields"] += 1
        kind, _ = self.resolve(src, value)
        if kind == "url":
            self.count["path fields: URLs"] += 1
        elif kind != "found":
            self.add(src, 1, "error", f"okf-path-{kind}", f"{field} {value!r} {self.why(kind)}")

    @staticmethod
    def why(kind: str) -> str:
        return {"missing": "does not resolve to a file in the bundle (section 6)",
                "outside": "resolves outside the bundle root (section 6)",
                "hidden": "resolves into a dot-path, which is not part of the bundle (section 3.2)",
                "case": "differs in case from the file on disk (paths are case-sensitive, section 6)"}[kind]

    def body(self, path: Path, body: str, first: int, source_ids):
        for i, line, code in prose_lines(body):
            if code:
                continue
            n = first + i
            spans = code_ranges(line)
            for m in WIKILINK.finditer(line):
                if not in_ranges(m.start(), spans):
                    self.add(path, n, "error", "okf-wikilink", f"{m.group(0)[:60]} is not a link in OKF (section 6.1)")
            targets = [(m.start(), m.group(3)) for m in MDLINK.finditer(line)]
            d = REFDEF.match(line)
            if d:
                targets.append((d.start(1), d.group(1)))
            for pos, t in targets:
                if in_ranges(pos, spans):
                    continue
                t = t[1:-1] if t.startswith("<") and t.endswith(">") else t
                if t.startswith("#"):
                    continue
                self.count["links"] += 1
                kind, _ = self.resolve(path, t)
                if kind == "url":
                    self.count["links: URLs"] += 1
                elif kind != "found":
                    self.add(path, n, "error", f"okf-link-{kind}", f"link target {t!r} {self.why(kind)}")
            if source_ids is not None:
                for label in FOOTNOTE.findall(line):
                    if not in_ranges(line.find("[^" + label), spans) and label not in source_ids:
                        self.add(path, n, "warning", "okf-footnote", f"footnote [^{label}] has no sources entry with that id (section 5.1)")

    def actor(self, path, field, v):
        if not isinstance(v, str) or not ACTOR_RE.match(v):
            self.add(path, 1, "error", "okf-actor", f"{field} {v!r} is not <producer>/<version> or <scheme>:<id> (section 7)")

    def stamp(self, path, field, v, level="error"):
        if valid_stamp(v):
            return
        self.add(path, 1, level, "okf-timestamp", f"{field} {v!r} is not an RFC 3339 date-time with an offset or a date (section 5)")

    def date_only(self, path, field, v):
        if valid_stamp(v) and DATE_RE.match(v):
            self.add(path, 1, "warning", "okf-date-only", f"{field} {v!r} is a date; write a date-time, because consumers compare generated.at with verified[].at (section 5)")

    def concept(self, path: Path, fm: dict, body: str, first: int):
        typ = fm.get("type")
        if not isinstance(typ, str) or not typ.strip():
            self.add(path, 1, "error", "okf-no-type", "frontmatter has no non-empty type, so the file is not a concept (section 3.2)")
            self.body(path, body, first, None)
            return
        self.count["concepts"] += 1
        self.types[typ] += 1
        for k in fm:
            if k not in KNOWN_KEYS and not k.startswith("x-"):
                self.add(path, 1, "warning", "okf-key-no-x-prefix", f"key {k!r} is not defined by OKF and has no x- prefix (section 4.1)")
        for k in ("title", "description"):
            if fm.get(k) is not None and not isinstance(fm[k], str):
                self.add(path, 1, "warning", "okf-not-string", f"{k} is not a string")
        tags = fm.get("tags")
        if tags is not None and not (isinstance(tags, list) and all(isinstance(t, str) for t in tags)):
            self.add(path, 1, "warning", "okf-tags", "tags is not a list of strings (sections 4.1, 11.2)")
        for k in PATH_FIELDS:
            if fm.get(k) is not None:
                self.path_field(path, k, fm[k])
        g = fm.get("generated")
        if g is not None:
            if not isinstance(g, dict) or "by" not in g:
                self.add(path, 1, "error", "okf-generated", "generated is a mapping with a by field (section 5.2)")
            else:
                self.actor(path, "generated.by", g["by"])
                if g.get("at") is not None:
                    self.stamp(path, "generated.at", g["at"])
                    self.date_only(path, "generated.at", g["at"])
        ver = fm.get("verified")
        for e in ([ver] if isinstance(ver, dict) else ver or []):
            if not isinstance(e, dict) or "by" not in e or "at" not in e:
                self.add(path, 1, "warning", "okf-verified", "a verified event needs by and at (section 5.2)")
            else:
                self.actor(path, "verified[].by", e["by"])
                self.stamp(path, "verified[].at", e["at"])
                self.date_only(path, "verified[].at", e["at"])
        st = fm.get("status")
        if st is not None and st not in OKF_STATUS:
            self.add(path, 1, "warning", "okf-status", f"status {st!r} is not draft, stable or deprecated; consumers treat it as not current (section 5.4)")
        if fm.get("superseded_by") is not None and st != "deprecated":
            self.add(path, 1, "warning", "okf-superseded-by", "superseded_by has a meaning only with status: deprecated (section 5.4)")
        if fm.get("stale_after") is not None:
            self.stamp(path, "stale_after", fm["stale_after"])
        ids = set()
        srcs = fm.get("sources")
        for i, e in enumerate([srcs] if isinstance(srcs, dict) else srcs or []):
            if not isinstance(e, dict) or not e.get("resource"):
                self.add(path, 1, "error", "okf-source", f"sources[{i}] has no resource (section 5.1)")
                continue
            self.count["sources entries"] += 1
            if e.get("id") is not None:
                if e["id"] in ids:
                    self.add(path, 1, "warning", "okf-source-id", f"sources[{i}].id {e['id']!r} is not unique (section 5.1)")
                ids.add(e["id"])
            self.path_field(path, f"sources[{i}].resource", e["resource"], scope_ok=True)
            if e.get("author") is not None:
                self.actor(path, f"sources[{i}].author", e["author"])
            if e.get("last_modified") is not None:
                self.stamp(path, f"sources[{i}].last_modified", e["last_modified"])
        self.body(path, body, first, ids)

    def root_index(self, path: Path, fm, body: str, first: int):
        if fm is None:
            self.add(path, 1, "error", "okf-root-index", 'the root index.md has no frontmatter with okf_version "0.3" (section 8.1)')
        else:
            if fm.get("okf_version") != OKF_VERSION:
                self.add(path, 1, "error", "okf-version", f'okf_version is {fm.get("okf_version")!r}, not the string "0.3" (section 8.1)')
            for k in ("title", "description"):
                if not isinstance(fm.get(k), str) or not fm[k].strip():
                    self.add(path, 1, "warning", "okf-root-index", f"the root index.md has no {k} (section 8.1)")
            lic = fm.get("license")
            if lic is None:
                self.add(path, 1, "warning", "okf-license", "the root index.md has no license (section 8.1)")
            elif not isinstance(lic, str) or not (SPDX_RE.match(lic) or self.resolve(path, lic)[0] == "found"):
                self.add(path, 1, "warning", "okf-license", f"license {lic!r} is not an SPDX expression or a file in the bundle (section 8.1)")
            for k in fm:
                if k not in ROOT_INDEX_KEYS and not k.startswith("x-"):
                    self.add(path, 1, "warning", "okf-key-no-x-prefix", f"key {k!r} of the root index.md is not defined by OKF and has no x- prefix (section 8.1)")
        self.body(path, body, first, None)

    def log(self, path: Path, text: str):
        if text.lstrip("\ufeff").startswith("---"):
            self.add(path, 1, "error", "okf-log-frontmatter", "log.md has no frontmatter (section 9)")
        prev = None
        for n, line in enumerate(text.split("\n"), start=1):
            if line.startswith("## "):
                h = line[3:].strip()
                if not DATE_RE.match(h):
                    self.add(path, n, "error", "okf-log-date", f"a log.md date heading is YYYY-MM-DD, not {h[:40]!r} (section 9)")
                    continue
                if prev and h > prev:
                    self.add(path, n, "warning", "okf-log-order", f"log.md puts the newest date first; {h} follows {prev} (section 9)")
                prev = h
        self.body(path, text, 1, None)

    def run(self):
        if not (self.bundle / "index.md").is_file():
            self.add(self.bundle, None, "error", "okf-root-index", 'no index.md at the bundle root (section 8.1: put one with okf_version "0.3" in each bundle)')
        for dirpath, dirs, names in os.walk(self.bundle):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for n in sorted(names):
                if n.startswith("."):
                    continue
                p = Path(dirpath) / n
                self.count["files"] += 1
                if p.is_symlink():
                    target = p.resolve()
                    if target != self.bundle and self.bundle not in target.parents:
                        self.add(p, None, "error", "okf-symlink-outside", "symbolic link out of the bundle root (section 3.2)")
                    continue
                if not n.endswith(".md"):
                    self.count["assets"] += 1
                    continue
                text = p.read_text(encoding="utf-8", errors="replace")
                if n == "log.md":
                    self.count["log files"] += 1
                    self.log(p, text)
                    continue
                fm, body, first, problems = parse_okf_frontmatter(text)
                for line, msg in problems:
                    self.add(p, line, "error", "okf-frontmatter", msg + " (section 4)")
                if n == "index.md":
                    self.count["index files"] += 1
                    if p.parent == self.bundle:
                        self.root_index(p, fm, body, first)
                    else:
                        if fm is not None or text.startswith("---"):
                            self.add(p, 1, "error", "okf-index-frontmatter", "an index.md below the bundle root has no frontmatter (section 8)")
                        self.body(p, body, first, None)
                    continue
                if fm is None:
                    self.add(p, 1, "error", "okf-no-type", "no frontmatter, so the file is not a concept (section 3.2)")
                    self.body(p, body, first, None)
                    continue
                self.concept(p, fm, body, first)
        return self

    def report(self, as_json: bool) -> int:
        errors = sum(1 for f in self.findings if f["level"] == "error")
        warnings = sum(1 for f in self.findings if f["level"] == "warning")
        if as_json:
            print(json.dumps({"counts": dict(self.count), "types": dict(self.types),
                              "errors": errors, "warnings": warnings, "findings": self.findings},
                             ensure_ascii=False, indent=1))
        else:
            for f in self.findings:
                loc = f["path"] + (f":{f['line']}" if f["line"] else "")
                print(f"{loc}: {f['level']} {f['rule']}: {f['message']}")
            c = self.count
            print(f"okf check: {c['files']} files, {c['concepts']} concepts, {c['index files']} index files, "
                  f"{c['log files']} log files, {c['assets']} assets; {c['links']} links ({c['links: URLs']} URLs), "
                  f"{c['path fields']} path fields ({c['path fields: URLs']} URLs), {c['scope descriptors']} scope descriptors, "
                  f"{c['sources entries']} sources entries; {errors} errors, {warnings} warnings")
            if self.types:
                print("types: " + ", ".join(f"{t} {n}" for t, n in self.types.most_common()))
        return 1 if errors else 0


# --- command line -------------------------------------------------------------

def refuse(msg: str) -> int:
    print(f"okf_export: {msg}", file=sys.stderr)
    return 2


def cmd_export(args) -> int:
    root = Path(args.root).expanduser().resolve()
    out = Path(args.to).expanduser().resolve()
    if not root.is_dir() or not any((root / k).is_dir() for k in fs.SCOPE):
        return refuse(f"{root} is not a wiki root (no raw/, wiki/ or output/)")
    if out == root or root in out.parents or out in root.parents:
        return refuse("DIR may not be ROOT, lie inside ROOT, or contain ROOT")
    if args.human_id and not re.match(r"^\S+$", args.human_id):
        return refuse("--human-id has no spaces")
    if not ACTOR_RE.match(args.model_actor):
        return refuse("--model-actor is <producer>/<version> or <scheme>:<id>")
    if args.license and not SPDX_RE.match(args.license):
        return refuse("--license is an SPDX expression, such as MIT or CC-BY-4.0")
    if out.exists():
        if not out.is_dir():
            return refuse(f"{out} is a file")
        if any(out.iterdir()) and not (out / MARKER).is_file():
            return refuse(f"{out} is not empty and holds no {MARKER}: refusing to wipe it")
    # Build beside DIR, then swap: a failed run leaves the previous bundle in place.
    tmp = out.parent / f".{out.name}.okf-tmp"
    if tmp.exists():
        if not (tmp / MARKER).is_file():
            return refuse(f"{tmp} exists and holds no {MARKER}: remove it by hand")
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    (tmp / MARKER).write_text("written by okf_export.py; the folder is wiped on the next export\n", encoding="utf-8")
    old = out.parent / f".{out.name}.okf-old"
    try:
        ex = Exporter(root, tmp, args)
        ex.run()
        if not ex.errors:
            if old.exists():
                shutil.rmtree(old)
            if out.exists():
                os.replace(out, old)
            try:
                os.replace(tmp, out)
            except OSError:
                if old.exists():
                    os.replace(old, out)
                raise
            if old.exists():
                shutil.rmtree(old)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(f"okf export: {ex.stats['concepts written']} concepts from {len(ex.all)} files in scope"
          + (f" -> {out}" if not ex.errors else ""))
    for k, v in sorted(ex.stats.items()):
        if k != "concepts written":
            print(f"  {k}: {v}")
    if ex.errors:
        for e in ex.errors:
            print(f"error okf-export: {e}")
        print(f"okf export: nothing written; {out} is unchanged")
        return 1
    return Checker(out).run().report(False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("\n", 2)[2])
    sub = ap.add_subparsers(dest="cmd")
    e = sub.add_parser("export", help="write an OKF v0.3 bundle of a wiki root to DIR")
    e.add_argument("root", metavar="ROOT")
    e.add_argument("--to", required=True, metavar="DIR")
    e.add_argument("--license", metavar="SPDX", help="licence of the bundle (default: product.json)")
    e.add_argument("--include-local", action="store_true", help="also export *.local.md files")
    e.add_argument("--include-confidential", action="store_true", help="also export confidential files")
    e.add_argument("--with-log", action="store_true", help="also write log.md from the topic log")
    e.add_argument("--human-id", default="owner", metavar="ID", help="id in human:<id> for derived_by: human")
    e.add_argument("--model-actor", default="model:unknown", metavar="ACTOR", help="actor for derived_by: model")
    c = sub.add_parser("check", help="check a bundle against the OKF v0.3 rules a producer can test")
    c.add_argument("bundle", metavar="BUNDLE")
    c.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "export":
        return cmd_export(args)
    if args.cmd == "check":
        b = Path(args.bundle).expanduser()
        if not b.is_dir():
            return refuse(f"{b} is not a folder")
        return Checker(b).run().report(args.json)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
