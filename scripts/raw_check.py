#!/usr/bin/env python3
"""Scan text for secrets and internal URLs; optionally replace them with [REDACTED:secret].

Usage:
  raw_check.py PATH...                 # report only, exit 1 if anything found
  raw_check.py --fix PATH...           # rewrite files in place, print counts
  raw_check.py --patterns FILE PATH... # extra internal hosts/regexes
  raw_check.py --hosts PATH...         # list URL hosts by frequency, to build the patterns file
  raw_check.py --wiki [--names FILE] ROOT...  # also check wiki structure (see below)

PATH may be a file or a directory (recursed for text files). Matched values are
never printed, only kind and line number. --fix writes one marker per original line,
so a multi-line private-key block keeps the file's line count (line citations stay valid).
Kinds include aws-secret (a base64-like value near an access key id), url-credential
(?token=, &sig=, ... with 16+ characters) and password behind markup (**Password:** x,
<strong>Password:</strong>&nbsp;x, table cells); placeholders ${...} and <...> are skipped.
url-credentials (plural) is a user:password@ part of a URL. Files under a `raw/` directory are
reported but never rewritten: raw/ is immutable, a hit there needs a human.

Extra patterns (one per line, `#` comments): a plain host such as `corp.example.com`
matches that host and its subdomains; a line starting with `re:` is a regex.
Default files: ~/.config/wiki-kit/internal-domains.txt, then the older
~/.config/llm-wiki/raw_check_patterns.txt (kept outside any repo, because
employer domains are themselves confidential).

--wiki adds the structural rules of a wiki root, printed as
`path:line: severity rule: excerpt`:
- raw/ files carry title, source, type, ingested, authors, source_date (warning);
- a copy of a corporate system (Jira, Confluence, SharePoint, mail, Teams,
  transcript) in raw/ is named *.local.md (error);
- internal URLs and hosts in raw/*.local.md are expected there and not counted
  (secrets still are);
- --names FILE (one customer/prospect name per line): a file that mentions one
  carries `sensitivity: confidential` (warning);
- FAIR fields (fair_schema.py): every .md under raw/, wiki/ and output/ except _index.md
  carries id, title and derived_by. Until the root is stamped (no .audit/fair/ids.csv)
  one summary warning per root counts the files that lack them; once it is stamped each
  missing field is an error. Malformed frontmatter, a malformed id, an unknown derived_by
  and an unknown sensitivity (read as confidential) are warnings.
"""
from __future__ import annotations

import argparse
import ipaddress
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling import under python3 -I
import fair_schema  # noqa: E402

MARK = "[REDACTED:secret]"
DEFAULT_PATTERNS = [Path.home() / ".config/wiki-kit/internal-domains.txt",
                    Path.home() / ".config/llm-wiki/raw_check_patterns.txt"]
TEXT_EXT = {".md", ".txt", ".json", ".yaml", ".yml", ".html", ".htm", ".csv", ".tsv", ".xml"}

# Separators between a password label and its value: space, &nbsp;, **, quotes, inline HTML tags.
_SEP = (r"(?:\s|&nbsp;|\*\*|[\"'`]|"
        r"</?(?:strong|b|em|i|u|span|code|p|div|font|td|th|tr|li|br)\b[^<>]{0,80}>)")
URL_CRED = re.compile(r"(?i)[?&;#](?:key|token|access_token|signature|sig|api_key)="
                      r"(?!\[REDACTED)(?=[\w%.~+/=-]*\d)(?=[\w%.~+/=-]*[a-z])([\w%.~+/=-]{16,})")
# An AWS secret key: 20+ base64-like characters with upper case, lower case and digits,
# within AWS_WINDOW characters of an access key id.
AWS_KEY_ID = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")
AWS_SECRET = re.compile(r"(?<![A-Za-z0-9+/=])(?=[A-Za-z0-9+/]*[A-Z])(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*\d)"
                        r"[A-Za-z0-9+/]{20,}={0,2}(?![A-Za-z0-9+/=])")
AWS_WINDOW = 400
# Kinds found on the whole text, not line by line (a block, or a key and its secret on two lines).
WHOLE_TEXT_KINDS = {"private-key", "aws-secret"}

# (kind, regex, group to replace: 0 = whole match)
SECRET_PATTERNS: list[tuple[str, re.Pattern, int]] = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), 0),
    ("aws-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), 0),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b"), 0),
    ("api-key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}"), 0),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), 0),
    ("google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), 0),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"), 0),
    ("bearer", re.compile(r"(?i)\bbearer\s+(?!\[REDACTED)([A-Za-z0-9._~+/-]{20,}=*)"), 1),
    ("assignment", re.compile(
        r"(?i)\b(?:password|passwd|(?P<pwd>pwd)|passcode|secret|api[_-]?key|access[_-]?key|client[_-]?secret|"
        r"auth[_-]?token|пароль)\b[\"']?\s*[:=]\s*[\"']?(?!\[REDACTED)(?(pwd)(?![/~]))([^\s\"',;<>]{6,})"), 2),
    # A password behind markup: **Password:** x, <strong>Password:</strong>&nbsp;x, "password" : "x",
    # <td>Password</td><td>x</td>. Placeholders ${…} and <…> are not values.
    # After `pwd` (both rules) a value starting with / or ~ is a directory (`pwd : /Users/x`), not a secret.
    ("password", re.compile(
        r"(?i)\b(?:password|passwd|(?P<pwd>pwd)|passcode|пароль)\b"
        r"(?:" + _SEP + r"*[:=]" + _SEP + r"*|(?:\s|&nbsp;|:)*</t[dh]>\s*<t[dh]\b[^<>]{0,80}>" + _SEP + r"*)"
        r"(?!\[REDACTED)(?!\$\{)(?!<)(?(pwd)(?![/~]))([^\s\"'`<>&;,*]{8,})"), 2),
    # A credential in a URL parameter: ?token=…, &sig=… (16+ characters with letters and digits).
    ("url-credential", URL_CRED, 1),
    # Infrastructure identifiers: not secrets, but they map the employer's systems.
    ("s3-bucket", re.compile(r"\bs3://[\w.-]+"), 0),
    ("aws-arn", re.compile(r"\barn:aws[\w-]*:[\w-]+:[^\s\"'`)\]]*"), 0),
    ("aws-account-id", re.compile(r"(?i)\baccount(?:\s*id)?\s*[:=#]?\s*(\d{12})\b"), 1),
    ("ec2-instance", re.compile(r"\bi-[0-9a-f]{8,17}\b"), 0),
    ("meeting-id", re.compile(r"(?i)\bmeeting id\s*[:#]?\s*(\d[\d ]{6,}\d)"), 1),
]
INTERNAL_KINDS = {"internal-url", "internal-host", "private-ip", "s3-bucket", "aws-arn", "aws-account-id",
                  "ec2-instance", "meeting-id"}

URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s<>\"'`)\]}]+", re.I)
HOST_RE = re.compile(r"^[a-z][a-z0-9+.-]*://(?:([^/@\s]*)@)?([^/:?#\s]+)", re.I)
PRIVATE_IP_RE = re.compile(r"(?<![\d.])(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){1,3}(?![\d.])")

# Hosts that are internal by construction or are per-company tenants of enterprise SaaS.
INTERNAL_SUFFIXES = (
    ".local", ".lan", ".internal", ".corp", ".intranet", ".intra", ".localdomain", ".home.arpa",
    ".sharepoint.com", ".atlassian.net", ".slack.com", ".service-now.com", ".okta.com",
    ".my.salesforce.com", ".lightning.force.com", ".awsapps.com", ".myworkday.com",
)
INTERNAL_HOSTS = {"localhost", "teams.microsoft.com", "dev.azure.com", "app.slack.com"}
# Self-hosted tooling on a company domain: jira.acme.com, but not the public gitlab.com.
INTERNAL_LABELS = re.compile(r"^(?:[\w-]+\.)*(?:intranet|internal|jira|confluence|gitlab|jenkins|grafana|kibana|vpn)\.[\w-]+\.[\w.-]+$", re.I)
# Export-internal pointers (ChatGPT sediment://file_..., sandbox:/...) are not hosts.
IGNORE_SCHEMES = {"sediment", "sandbox", "file", "attachment", "about", "chrome", "data", "blob"}


def load_patterns(path: Path | None) -> list[re.Pattern]:
    paths = [Path(path)] if path else [p for p in DEFAULT_PATTERNS if p.exists()]
    lines = [line for p in paths for line in p.read_text(encoding="utf-8").splitlines()]
    out = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("re:"):
            out.append(re.compile(line[3:]))
        else:
            out.append(re.compile(r"(?<![\w-])(?:[\w-]+\.)*" + re.escape(line) + r"(?![\w-])", re.I))
    return out


def _is_private_ip(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local


def url_kind(url: str, extra: list[re.Pattern]) -> str | None:
    """Return why a URL must be redacted, or None if it is fine."""
    m = HOST_RE.match(url)
    if not m or url.split(":", 1)[0].lower() in IGNORE_SCHEMES:
        return None
    userinfo, host = m.group(1), m.group(2).lower()
    if userinfo and ":" in userinfo:
        return "url-credentials"
    if any(p.search(host) or p.search(url) for p in extra):
        return "internal-url"
    if host in INTERNAL_HOSTS or host.endswith(INTERNAL_SUFFIXES) or _is_private_ip(host):
        return "internal-url"
    if "." not in host or INTERNAL_LABELS.match(host):
        return "internal-url"
    return None


def aws_secret_spans(text: str) -> list[tuple[int, int]]:
    """Spans of AWS secret keys: candidates within AWS_WINDOW characters of a key id."""
    keys = [k.span() for k in AWS_KEY_ID.finditer(text)]
    if not keys:
        return []
    return [m.span() for m in AWS_SECRET.finditer(text)
            if any(m.start() < ke + AWS_WINDOW and m.end() > ks - AWS_WINDOW for ks, ke in keys)]


def _block_mark(block: str) -> str:
    """One marker per line of a multi-line match, so --fix keeps the line count."""
    return "\n".join(MARK + ("\r" if part.endswith("\r") else "") for part in block.split("\n"))


def redact(text: str, extra: list[re.Pattern] | None = None, skip: set | frozenset = frozenset()) -> tuple[str, Counter]:
    """Return (redacted text, Counter of kinds). Idempotent; keeps the number of lines.
    `skip` names kinds not to look for (scan() finds WHOLE_TEXT_KINDS itself)."""
    extra = extra or []
    counts: Counter = Counter()

    def sub_url(m: re.Match) -> str:
        kind = url_kind(m.group(0), extra)
        if not kind:
            return m.group(0)
        counts[kind] += 1
        if "url-credential" not in skip and URL_CRED.search(m.group(0)):  # swallowed with the URL
            counts["url-credential"] += 1
        return MARK

    text = URL_RE.sub(sub_url, text)
    if "aws-secret" not in skip:  # before aws-key, which removes the key id it is found by
        for s, e in reversed(aws_secret_spans(text)):
            counts["aws-secret"] += 1
            text = text[:s] + MARK + text[e:]
    for kind, rx, grp in SECRET_PATTERNS:
        if kind in skip:
            continue

        def sub(m: re.Match, kind=kind, grp=grp) -> str:
            counts[kind] += 1
            if grp == 0:
                return _block_mark(m.group(0))
            s, e = m.span(grp)
            return m.group(0)[: s - m.start()] + _block_mark(m.group(grp)) + m.group(0)[e - m.start():]
        text = rx.sub(sub, text)
    for p in extra:  # bare internal hosts outside URLs
        def sub_host(m: re.Match) -> str:
            counts["internal-host"] += 1
            return _block_mark(m.group(0))
        text = p.sub(sub_host, text)

    def sub_ip(m: re.Match) -> str:
        if not _is_private_ip(m.group(0)) or m.group(0).count(".") != 3:
            return m.group(0)
        counts["private-ip"] += 1
        return MARK

    text = PRIVATE_IP_RE.sub(sub_ip, text)
    return text, counts


def scan(text: str, extra: list[re.Pattern] | None = None) -> list[tuple[int, str]]:
    """Return (line number, kind) for every hit, without changing anything. Values are
    never returned. A private-key block counts once, at its first line."""
    def line_of(pos: int) -> int:
        return text.count("\n", 0, pos) + 1
    hits = [(line_of(m.start()), "private-key") for kind, rx, _ in SECRET_PATTERNS if kind == "private-key"
            for m in rx.finditer(text)]
    hits += [(line_of(s), "aws-secret") for s, _ in aws_secret_spans(text)]
    for n, line in enumerate(text.splitlines(), 1):
        _, c = redact(line, extra, skip=WHOLE_TEXT_KINDS)
        hits += [(n, k) for k, v in c.items() for _ in range(v)]
    return sorted(hits)


REQUIRED = ("title", "source", "type", "ingested", "authors", "source_date")
CORPORATE_SOURCE = re.compile(r"(?i)(jira|confluence|sharepoint|knowledge base|teams|outlook|\.eml\b|transcript)")


def frontmatter(text: str) -> dict:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fm = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fm
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip("\"'")
    return {}


def wiki_findings(f: Path, text: str, names: list[str]) -> list[tuple[int, str, str, str]]:
    """Structural rules of a wiki root: (line, severity, rule, excerpt)."""
    if f.suffix != ".md" or f.name in {"_index.md", "log.md", "config.md", "schema.md"}:
        return []
    out = []
    fm = frontmatter(text)
    if "raw" in f.parts:
        out += [(1, "warning", f"frontmatter-missing-{k}", "") for k in REQUIRED if k not in fm]
        if not f.name.endswith(".local.md") and CORPORATE_SOURCE.search(fm.get("source", "") + " " + f.name):
            out.append((1, "error", "corporate-copy-not-local", fm.get("source", "")[:60]))
    if names and fm.get("sensitivity") != "confidential":
        low = text.lower()
        hit = sorted({n for n in names if re.search(r"\b" + re.escape(n.lower()) + r"\b", low)})
        if hit:
            out.append((1, "warning", "customer-name-without-confidential", ", ".join(hit)))
    return out


def fair_findings(f: Path, text: str, unstamped: Counter) -> list[tuple[int, str, str, str]]:
    """FAIR frontmatter rules for a file in the scope of a wiki root. For an unstamped root
    missing fields are only counted in `unstamped` (keys: (root, field) and (root, None))."""
    root = fair_schema.root_of(f)
    if root is None:
        return []
    try:
        rel = f.resolve().relative_to(root)
    except ValueError:
        return []
    if not fair_schema.in_scope(rel):
        return []
    out = []
    if fair_schema.state(text) == "malformed":
        out.append((1, "warning", "frontmatter-malformed", "no closing ---"))
    fm = fair_schema.read(text)
    miss = fair_schema.missing(fm)
    if fair_schema.stamped(root):
        out += [(1, "error", f"fair-missing-{k}", "") for k in miss]
    else:
        unstamped[(root, None)] += 1
        for k in miss:
            unstamped[(root, k)] += 1
    if fm.get("id") and not fair_schema.ID_RE.match(fm["id"]):
        out.append((1, "warning", "fair-id-malformed", fm["id"][:60]))
    if fm.get("derived_by") and not fair_schema.valid_derived_by(fm["derived_by"]):
        out.append((1, "warning", "fair-derived-by-unknown", fm["derived_by"][:60]))
    if fm.get("sensitivity") and fm["sensitivity"] not in fair_schema.LEVELS:
        out.append((1, "warning", "fair-sensitivity-unknown", fm["sensitivity"][:30] + " (counts as confidential)"))
    return out


def iter_files(paths: list[str]):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXT)
        elif p.is_file():
            yield p
        else:
            print(f"missing: {p}", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--fix", action="store_true", help="rewrite files in place (never under raw/)")
    ap.add_argument("--patterns", type=Path, help=f"extra internal patterns (default {DEFAULT_PATTERNS})")
    ap.add_argument("-q", "--quiet", action="store_true", help="only print the total")
    ap.add_argument("--hosts", action="store_true", help="list URL hosts with counts (already-flagged ones marked)")
    ap.add_argument("--wiki", action="store_true", help="also check wiki structure (raw frontmatter, *.local.md)")
    ap.add_argument("--names", type=Path, help="with --wiki: customer/prospect names, one per line")
    args = ap.parse_args()
    extra = load_patterns(args.patterns)
    names = [n.strip() for n in args.names.read_text(encoding="utf-8").splitlines()
             if n.strip() and not n.startswith("#")] if args.names else []

    if args.hosts:
        hosts: Counter = Counter()
        flagged = set()
        for f in iter_files(args.paths):
            for url in URL_RE.findall(f.read_text(encoding="utf-8", errors="replace")):
                m = HOST_RE.match(url)
                if m:
                    hosts[m.group(2).lower()] += 1
                    if url_kind(url, extra):
                        flagged.add(m.group(2).lower())
        for host, n in hosts.most_common():
            print(f"{n:6d}  {'R' if host in flagged else ' '}  {host}")
        return 0

    total: Counter = Counter()
    unstamped: Counter = Counter()
    blocked = errors = 0
    for f in iter_files(args.paths):
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError) as e:
            print(f"skip {f}: {e}", file=sys.stderr)
            continue
        if args.wiki:
            for n, sev, rule, excerpt in wiki_findings(f, text, names) + fair_findings(f, text, unstamped):
                print(f"{f}:{n}: {sev} {rule}" + (f": {excerpt}" if excerpt else ""))
                errors += sev == "error"
        new, counts = redact(text, extra)
        if args.wiki and "raw" in f.parts and f.name.endswith(".local.md"):
            counts = Counter({k: v for k, v in counts.items() if k not in INTERNAL_KINDS})
        if not counts:
            continue
        total += counts
        in_raw = "raw" in f.parts
        if not args.quiet:
            lines = sorted({n for n, _ in scan(text, extra)})
            kinds = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
            where = ",".join(map(str, lines[:10])) + ("…" if len(lines) > 10 else "")
            note = " (raw/: not rewritten, needs review)" if in_raw and args.fix else ""
            print(f"{sum(counts.values()):4d}  {f}  [{kinds}] lines {where}{note}")
        if args.fix and not in_raw:
            f.write_text(new, encoding="utf-8")
        elif in_raw:
            blocked += 1

    for (root, k), files in sorted(unstamped.items(), key=lambda x: str(x[0][0])):
        if k is None:
            lack = ", ".join(f"{fld} {unstamped[(root, fld)]}" for fld in fair_schema.REQUIRED if unstamped[(root, fld)])
            if lack:
                print(f"{root}: warning fair-not-stamped: of {files} files in raw/, wiki/, output/ "
                      f"these lack a field: {lack} (run fair_stamp.py)")
    n = sum(total.values())
    verb = "redacted" if args.fix else "found"
    print(f"{verb}: {n}" + (f"  ({', '.join(f'{k}={v}' for k, v in sorted(total.items()))})" if n else ""))
    if args.fix:
        return 1 if blocked or errors else 0
    return 1 if n or errors else 0


if __name__ == "__main__":
    sys.exit(main())
