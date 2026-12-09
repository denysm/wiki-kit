"""Deterministic grounding and link check for llm-wiki roots.

Usage: check_evidence.py [--strict] [--json] [--no-coverage] [--output] [--generalised-names]
                         <wiki_root> [...]

Runs the mechanical half of the CLAUDE.md "Sources" rule so a model reads only
the flagged lines. For every article in <root>/wiki/ (index files skipped):
- sources: every path in frontmatter exists (a missing *.local.md is only a
  warning: it is expected on a clone) and is listed in the `## Sources`
  section, and the other way round.
- removed and moved sources (FAIR layer, docs/fair-layer.md step 4): a cited
  path that is gone is looked up in <root>/.audit/fair/: found as last_path in
  tombstones.csv it is `source-removed` (error, with the id, date and reason);
  held in the git history of ids.csv by an id that now has another path it is
  `source-moved: <new path>` (error; the file at the new path is used for the
  other checks). A broken body link to such a path says the same in its message.
- access (step 5): an article (or, with --output, an output) must be at least as
  strict as the strictest raw file in its sources: (`internal < confidential`;
  missing means internal, an unknown value confidential; an absent *.local.md
  counts at the level of its ids.csv row). `sensitivity-weaker-than-source` is a
  warning, an error with --strict.
- links: every relative markdown link resolves to a file; every [[wikilink]]
  slug names an article or a raw file of the same root.
- grounding: every number (2+ digits or decimal) and ISO date, and every quoted
  phrase of 20+ characters, in the body (not in frontmatter, `## Sources`,
  `## See Also`, links, code spans and fenced blocks) appears word for word in the raw files
  the article cites. A number the article derived itself (a sum, a ratio) is
  reported too: that is a judgement for the reader, so it is a warning.
- generalised-name (only with --generalised-names): generic wording that stands
  where a customer name was ("another client", "a European pharma company"), by
  the pattern in blur_patterns.py. For wikis that keep customer names as
  written; off by default, because a wiki that must not name customers wants
  exactly that wording. Quoted text is ignored; a line that must keep the
  wording (the source does not name the company) carries `<!-- blur-ok -->`.
  Always a warning.
- dates in the labels of dated notes, `> **Note (YYYY-MM-DD):**` and
  `> **Status: ... (YYYY-MM-DD):**`, are the date of the edit, not a fact, and
  are not checked.
- line citations (step 6): `raw/<path>.md:<N>` or `raw/<path>.md:<N>-<M>` in the
  body (a path from the root, or `../` from the article; not in fenced blocks).
  Errors: the file is missing (`line-cite-missing`; an absent *.local.md is a
  warning, a moved or removed one says so), the line or the range end is past
  the file or the range is empty (`line-cite-past-end`). Warnings: a figure
  (3+ digits, thousands-separated, decimal, percentage) or a quote of 20+
  characters in the text before the citation, back to the previous citation on
  the line, is not on the cited line or range (`figure-not-on-line`,
  `quote-not-on-line`). A run of adjacent citations grounds that text jointly.
  Years, ISO dates, issue keys, ADR numbers, versions and timestamps are not
  figures. A line counts by either numbering, `str.splitlines()` or `\\n` only.
  An article without line citations is checked only per file, as above.
- coverage: every raw file is cited by an article or named in
  wiki/references/uncompiled-source-coverage.md (skip with --no-coverage).
Findings print as path:line: severity rule: excerpt. Errors (missing source,
broken link) exit 1; --strict makes ungrounded values errors too.
"""
import argparse, json, os, re, sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling import under python3 -I
import fair_schema as fs  # noqa: E402

SKIP_SECTIONS = {"sources", "see also"}
# a dotted version of three or more parts ("0.2.1") is one token, searched word for word;
# split at the first dot it would ask the sources for a standalone "0.2"
NUM = re.compile(r"(?<![\w./:#-])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+){2,}|\d+(?:[.,]\d+)?)(?![\w-]*[/\\])")
ISO = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
QUOTE = re.compile(r"“([^“”\n]{20,}?)”|(?<![\w*])\"([^\"\n]{20,}?)\"(?![\w])")
MDLINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CODE = re.compile(r"`[^`\n]*`")
# Label of a dated note or status line in a blockquote; its date is the edit date.
LABEL = re.compile(r"^\*\*(?:Note \(20\d\d-\d\d-\d\d\)|Status:[^*\n]*):?\*\*:?")
# Line citation (step 6): raw/<path>.md:<N>[-<M>], from the root or with ../ from the article.
LINECITE = re.compile(r"(?<![\w./-])((?:\.\./)*raw/[^\s:()\[\]`\"'<>]+?\.md):(\d+)(?:-(\d+))?(?![\d\w])")
# What may stand between citations of one run: "(raw/a.md:3; raw/b.md:7)", "raw/a.md:3 and raw/b.md:9".
CITE_GAP = re.compile(r"^[\s,;()\[\]`]*(?:(?:and|see)[\s,;()\[\]`]*)?$")
# Not figures: ISO dates and date-times, timestamps, issue keys, ADR numbers, versions.
NOT_FIGURE = re.compile(
    r"\b\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d)?(?:\.\d+)?Z?)?\b"
    r"|\b\d{1,2}:\d\d(?::\d\d)?(?:[.,]\d+)?\b|\b\d+h\d+m(?:\d+s)?\b|\b\d+m\d+s\b"
    r"|\b[A-Z][A-Z0-9]*-\d+\b|\badr[- ]?\d+\b|\bv?\d+(?:\.\d+){2,}\b", re.I)
FIGURE = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+\.\d+%?|\d+%|\d{3,})(?!\d|[.,]\d)")
_LINES = {}  # path -> (lines split at \n only, lines by str.splitlines())


def raw_lines(path):
    """Both line numberings of a file; newline='' keeps \\r so the two can differ."""
    if path not in _LINES:
        text = open(path, encoding="utf-8", errors="replace", newline="").read()
        n = text.split("\n")
        if n and n[-1] == "":
            n.pop()
        _LINES[path] = (n, text.splitlines())
    return _LINES[path]


def check_line_cites(root, path, line, fl, ground, fair, add):
    """Line citations on one body line: the files and lines exist; with ground, each
    run of adjacent citations holds the figures and quotes of the text before it."""
    cites = list(LINECITE.finditer(line))
    if not cites:
        return
    runs, prev = [], None
    for m in cites:
        if prev is not None and CITE_GAP.match(line[prev.end():m.start()]):
            runs[-1].append(m)
        else:
            runs.append([m])
        prev = m
    start = 0
    for run in runs:
        texts, usable = [], True
        for m in run:
            cite, n, e = m.group(1), int(m.group(2)), int(m.group(3) or m.group(2))
            rel = cite if not cite.startswith("../") else os.path.relpath(
                os.path.normpath(os.path.join(os.path.dirname(path), cite)), root)
            p = os.path.join(root, rel)
            if not os.path.isfile(p):
                usable = False
                fate = fair.fate(rel)
                if fate:
                    add(fl, "error", "line-cite-missing", f"{m.group(0)} ({'moved to ' + fate[1] if fate[0] == 'moved' else 'removed: ' + fate[1]})")
                elif rel.endswith(".local.md"):
                    add(fl, "warn", "line-cite-missing-local", m.group(0))
                else:
                    add(fl, "error", "line-cite-missing", m.group(0))
                continue
            by_n, by_s = raw_lines(p)
            if n < 1 or e < n or e > max(len(by_n), len(by_s)):
                usable = False
                add(fl, "error", "line-cite-past-end", f"{m.group(0)} (file has {max(len(by_n), len(by_s))} lines)")
                continue
            texts += ["\n".join(ls[n - 1:e]) for ls in (by_n, by_s)]
        seg, start = line[start:run[0].start()], run[-1].end()
        if not (ground and usable and texts):
            continue
        cited = norm_text("\n".join(texts))
        seg = MDLINK.sub(" ", WIKILINK.sub(" ", seg)).replace("**", "")
        for a, b in QUOTE.findall(seg):
            q = a or b
            if norm_text(q) not in cited:
                add(fl, "warn", "quote-not-on-line", f"{q[:80]} ({', '.join(m.group(0) for m in run)})")
        seg = NOT_FIGURE.sub(" ", CODE.sub(" ", QUOTE.sub(" ", seg)))
        nums, seen = norm_numbers(cited), set()
        for f in FIGURE.finditer(seg):
            tok = f.group(1)
            if tok in seen or re.fullmatch(r"(19|20)\d\d", tok):
                continue
            seen.add(tok)
            if not num_in(nums, tok.rstrip("%")):
                add(fl, "warn", "figure-not-on-line", f"{tok} ({', '.join(m.group(0) for m in run)})")


def load_blur():
    """Load blur_patterns.py from this script's directory (works under python3 -I)."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blur_patterns.py")
    spec = importlib.util.spec_from_file_location("blur_patterns", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_BLUR = None  # loaded by --generalised-names


def split_frontmatter(text):
    if not text.startswith("---\n"):
        return {}, text, 0
    end = text.find("\n---", 4)
    if end < 0:
        return {}, text, 0
    fm_text = text[4:end]
    body = text[end + 4:].lstrip("\n")
    offset = text[: len(text) - len(body)].count("\n")
    return parse_fm(fm_text), body, offset


def parse_fm(fm_text):
    fm, key = {}, None
    for line in fm_text.splitlines():
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val.startswith("[") and val.endswith("]"):
                fm[key] = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
            elif val:
                fm[key] = val.strip("'\"")
            else:
                fm[key] = []
        elif key and line.strip().startswith("- ") and isinstance(fm.get(key), list):
            fm[key].append(line.strip()[2:].strip().strip("'\""))
    return fm


def norm_text(s):
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ")
    s = re.sub(r"[*_`]", "", s)
    return re.sub(r"\s+", " ", s).lower()


def norm_numbers(s):
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)


def num_in(raw_numbers_text, token):
    t = norm_numbers(token)
    variants = {t, t.replace(".", ","), t.replace(",", ".")}
    if t.isdigit() and len(t) > 3:
        variants |= {f"{int(t) // 1000}k" if int(t) % 1000 == 0 else t, f"{int(t):,}".replace(",", " ")}
    if any(re.search(r"(?<![\d.,])" + re.escape(v) + r"(?![\d]|[.,]\d)", raw_numbers_text) for v in variants):
        return True
    # CSV rows (",24709818,"): before a long number a comma separates fields; it is not a decimal or thousands mark
    return t.isdigit() and len(t) >= 5 and re.search(r"(?<=,)" + re.escape(t) + r"(?![\d]|[.,]\d)", raw_numbers_text) is not None


FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def fenced_lines(body):
    """Line numbers (1-based) of fenced code blocks, the fence lines included.
    An unclosed fence runs to the end of the body, as in CommonMark."""
    out, fence = set(), None
    for i, line in enumerate(body.splitlines(), 1):
        m = FENCE.match(line)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = m.group(1)
                out.add(i)
        else:
            out.add(i)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
    return out


def sections(body):
    """Yield (line_no, section_name_lower, line) for body lines. A `#` line inside
    a fenced block is code, not a heading."""
    name, fenced = "", fenced_lines(body)
    for i, line in enumerate(body.splitlines(), 1):
        h = None if i in fenced else re.match(r"^#{1,6}\s+(.*?)\s*$", line)
        if h:
            name = h.group(1).lower()
        yield i, name, line


class Fair:
    """The FAIR state of one root: tombstones.csv, ids.csv and, on demand, the paths
    ids.csv held in git history."""

    def __init__(self, root):
        self.root = Path(root)
        rows = fs.read_rows(self.root / fs.IDS_CSV)
        self.now = {r["id"]: r.get("path", "") for r in rows}
        self.level_at = {r.get("path", ""): r.get("sensitivity", "") for r in rows}
        self.tombs = {t.get("last_path", ""): t for t in fs.read_rows(self.root / fs.TOMBS_CSV)
                      if t["id"] not in self.now}
        self._past = None

    def fate(self, rel):
        """('removed', message) or ('moved', new path) for a gone path relative to the root, else None."""
        rel = Path(os.path.normpath(rel)).as_posix()
        t = self.tombs.get(rel)
        if t:
            return "removed", f"{rel} (id {t['id']}, removed {t.get('removed') or 'unknown'}: {t.get('reason') or 'no reason'})"
        if not self.now:
            return None
        if self._past is None:
            self._past = fs.past_paths(self.root)
        i = self._past.get(rel)
        new = self.now.get(i) if i else None
        if new and new != rel and (self.root / new).exists():
            return "moved", new
        return None


def check_article(root, path, findings, slugs, strict, fair=None):
    rel = os.path.relpath(path, root)

    def add(line, sev, rule, msg):
        findings.append({"file": rel, "line": line, "severity": sev, "rule": rule, "msg": msg})

    text = open(path, encoding="utf-8", errors="replace").read()
    fm, body, off = split_frontmatter(text)
    srcs = fm.get("sources") or []
    if isinstance(srcs, str):
        srcs = [srcs]

    raw_texts, unverifiable = [], 0
    src_levels = []  # (effective level, path)
    fair = fair or Fair(root)
    for s in srcs:
        p = os.path.join(root, s)
        fate = None if os.path.isfile(p) else fair.fate(s)
        if fate and fate[0] == "moved":
            add(1, "error", "source-moved", f"{fate[1]} (cited as {s})")
            p = os.path.join(root, fate[1])
        if os.path.isfile(p):
            raw_texts.append(open(p, encoding="utf-8", errors="replace").read())
            src_levels.append((fs.level(fs.read(raw_texts[-1]).get("sensitivity")), os.path.relpath(p, root)))
        elif fate:
            add(1, "error", "source-removed", fate[1])
        elif s.endswith(".local.md"):
            if s in fair.level_at:
                src_levels.append((fs.level(fair.level_at[s]), s))
            unverifiable += 1
            add(1, "warn", "source-missing-local", s)
        else:
            add(1, "error", "source-missing", s)
    # an empty coverage backlog (every raw file compiled) is the goal, not a missing source
    if not srcs and os.path.basename(path) != "uncompiled-source-coverage.md":
        add(1, "error", "no-sources", "frontmatter has no sources")

    if src_levels:
        art = fs.level(fs.read(text).get("sensitivity"))
        top, where = max(src_levels, key=lambda x: fs.LEVELS.index(x[0]))
        if fs.LEVELS.index(top) > fs.LEVELS.index(art):
            add(1, "error" if strict else "warn", "sensitivity-weaker-than-source", f"{art} < {top} ({where})")

    # ## Sources section vs frontmatter
    sec_links = set()
    for _, name, line in sections(body):
        if name == "sources":
            for m in MDLINK.finditer(line):
                sec_links.add(os.path.normpath(os.path.join(os.path.dirname(path), m.group(1).split("#")[0])))
    fm_abs = {os.path.normpath(os.path.join(root, s)) for s in srcs}
    for s in sorted(set() if os.path.basename(path) == "uncompiled-source-coverage.md" else fm_abs - sec_links):
        add(1, "warn", "source-not-in-section", os.path.relpath(s, root))
    for s in sorted(sec_links - fm_abs):
        if os.sep + "raw" + os.sep in s:
            add(1, "warn", "section-source-not-in-frontmatter", os.path.relpath(s, root))

    raw_all = norm_text("\n".join(raw_texts))
    raw_nums = norm_numbers(raw_all)
    can_ground = bool(raw_texts) and unverifiable == 0

    fenced = fenced_lines(body)
    for ln, name, line in sections(body):
        fl = ln + off
        for m in MDLINK.finditer(line):
            tgt = m.group(1)
            if re.match(r"^(https?:|mailto:|#)", tgt):
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(path), tgt.split("#")[0]))
            if not os.path.exists(p):
                fate = fair.fate(os.path.relpath(p, root)) if os.path.commonpath([p, root]) == root else None
                if fate:
                    add(fl, "error", "broken-link", f"{tgt} ({'moved to ' + fate[1] if fate[0] == 'moved' else 'removed: ' + fate[1]})")
                elif p.endswith(".local.md"):
                    add(fl, "warn", "link-missing-local", tgt)
                else:
                    add(fl, "error", "broken-link", tgt)
        for m in WIKILINK.finditer(CODE.sub(" ", line)):
            if m.group(1).strip().rstrip("\\") not in slugs:
                add(fl, "error", "broken-wikilink", m.group(1))

        if ln not in fenced:
            check_line_cites(root, path, line, fl, name not in SKIP_SECTIONS, fair, add)
        if name in SKIP_SECTIONS:
            continue
        if ln in fenced:  # code: links and wikilinks above, no grounding
            continue
        if _BLUR and "<!-- blur-ok -->" not in line and not line.lstrip().startswith("#"):
            m = _BLUR.BLUR.search(_BLUR.strip_quotes(CODE.sub(" ", line)))
            if m:
                add(fl, "warn", "generalised-name", m.group(0))
        if not can_ground:
            continue
        plain = LINECITE.sub(" ", MDLINK.sub(" ", WIKILINK.sub(" ", line)))
        plain = re.sub(r"^\s*(\d+[.)]|[-*]|>)\s+", "", plain)
        if line.lstrip().startswith(">"):
            plain = LABEL.sub(" ", plain)
        quotes = [a or b for a, b in QUOTE.findall(plain.replace("**", ""))]
        for q in quotes:
            if norm_text(q) not in raw_all:
                add(fl, "warn" if not strict else "error", "quote-not-in-sources", q[:80])
        plain = QUOTE.sub(" ", plain)
        for d in ISO.findall(CODE.sub(" ", plain)):
            if d not in raw_all:
                add(fl, "warn" if not strict else "error", "date-not-in-sources", d)
        plain = ISO.sub(" ", CODE.sub(" ", plain))
        seen = set()
        for m in NUM.finditer(plain):
            tok = m.group(1)
            digits = re.sub(r"\D", "", tok)
            if tok in seen or (len(digits) < 2 and "." not in tok and "," not in tok):
                continue
            if re.fullmatch(r"(19|20)\d\d", tok):
                continue
            seen.add(tok)
            if not num_in(raw_nums, tok):
                add(fl, "warn" if not strict else "error", "number-not-in-sources", tok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-coverage", action="store_true")
    ap.add_argument("--output", action="store_true", help="also check output/*.md artifacts")
    ap.add_argument("--generalised-names", action="store_true",
                    help="warn on generic wording that replaced a customer name (blur_patterns.py)")
    a = ap.parse_args()
    if a.generalised_names:
        global _BLUR
        _BLUR = load_blur()

    findings, n_articles = [], 0
    for root in a.roots:
        root = os.path.abspath(root)
        wiki = os.path.join(root, "wiki")
        if not os.path.isdir(wiki):
            print(f"{root}: no wiki/ directory", file=sys.stderr)
            return 2
        arts = []
        for dp, _, fns in os.walk(wiki):
            for fn in fns:
                if fn.endswith(".md") and not fn.startswith("_"):
                    arts.append(os.path.join(dp, fn))
        slugs = {os.path.splitext(os.path.basename(p))[0] for p in arts}
        raw_dir = os.path.join(root, "raw")
        raws = []
        for dp, _, fns in os.walk(raw_dir):
            for fn in fns:
                if fn.endswith(".md") and not fn.startswith("_"):
                    raws.append(os.path.join(dp, fn))
                    slugs.add(os.path.splitext(fn)[0])
        cited = set()
        fair = Fair(root)
        for p in sorted(arts):
            n_articles += 1
            check_article(root, p, findings, slugs, a.strict, fair)
            fm, _, _ = split_frontmatter(open(p, encoding="utf-8", errors="replace").read())
            for s in fm.get("sources") or []:
                cited.add(os.path.normpath(os.path.join(root, s)))
        if a.output:
            # output/ artifacts get the same evidence checks; they do not count for raw coverage
            for dp, _, fns in os.walk(os.path.join(root, "output")):
                for fn in sorted(fns):
                    if fn.endswith(".md") and not fn.startswith("_"):
                        n_articles += 1
                        check_article(root, os.path.join(dp, fn), findings, slugs, a.strict, fair)
        if not a.no_coverage:
            cov = os.path.join(wiki, "references", "uncompiled-source-coverage.md")
            cov_text = open(cov, encoding="utf-8", errors="replace").read() if os.path.isfile(cov) else ""
            for r in sorted(raws):
                if os.path.normpath(r) not in cited and os.path.basename(r) not in cov_text:
                    findings.append({"file": os.path.relpath(r, root), "line": 1, "severity": "warn",
                                     "rule": "raw-not-cited", "msg": "cited by no article and not in uncompiled-source-coverage.md"})

    findings.sort(key=lambda f: (f["severity"] != "error", f["file"], f["line"]))
    errors = sum(f["severity"] == "error" for f in findings)
    warns = len(findings) - errors
    if a.json:
        print(json.dumps(findings, ensure_ascii=False, indent=1))
    else:
        for f in findings:
            print(f"{f['file']}:{f['line']}: {f['severity']} {f['rule']}: {f['msg']}")
        print(f"check_evidence: {n_articles} articles, {errors} errors, {warns} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
