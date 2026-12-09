#!/bin/sh
# Tests for the FAIR layer (docs/fair-layer.md) on a synthetic wiki root in a temporary folder:
# the kit itself may not hold raw/ or topics/ folders.
# Usage: scripts/test_fair.sh   (PY=python3.9 to pick the interpreter; CI passes PY=python)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python3}
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
fail=0
w="$t/wiki"
run() { "$PY" -I "$@" > "$t/out" 2>&1; }
ok() { name=$1; shift; if ! run "$@"; then echo "FAIL (should exit 0): $name"; cat "$t/out"; fail=1; fi; }
no() { name=$1; shift; if run "$@"; then echo "FAIL (should exit 1): $name"; cat "$t/out"; fail=1; fi; }
says() { if ! grep -q -- "$2" "$t/out"; then echo "FAIL (no '$2' in output): $1"; cat "$t/out"; fail=1; fi; }
silent() { if grep -q -- "$2" "$t/out"; then echo "FAIL ('$2' in output): $1"; cat "$t/out"; fail=1; fi; }
has() { if ! grep -q -- "$3" "$2"; then echo "FAIL (no '$3' in $2): $1"; fail=1; fi; }
rc() { "$PY" -I "$here/raw_check.py" "$@"; }

# --- a small wiki root ------------------------------------------------------
mkdir -p "$w/raw/notes" "$w/raw/articles" "$w/raw/data" "$w/wiki/concepts" "$w/output"
printf '# Index\n' > "$w/_index.md"; cp "$w/_index.md" "$w/raw/_index.md"; cp "$w/_index.md" "$w/wiki/_index.md"
printf -- '---\ntitle: "Config"\n---\n' > "$w/config.md"
cat > "$w/raw/notes/2026-01-01-own-note.md" <<'EOF'
---
title: "Own note"
source: "owner"
type: notes
ingested: 2026-01-01
authors: [owner]
source_date: 2026-01-01
---

# Own note

A plain note.
EOF
cat > "$w/raw/articles/2026-01-02-confluence-page.local.md" <<'EOF'
---
title: "A page"
source: "confluence:SP/pageId=123"
type: articles
ingested: 2026-01-02
authors: [someone]
source_date: 2025-12-30
sensitivity: confidential
---

# A page
EOF
cat > "$w/raw/data/2026-01-03-jira-abc-12-thing.local.md" <<'EOF'
---
title: "Jira ABC-12: a thing"
source: "jira:ABC-12"
type: data
ingested: 2026-01-03
authors: [someone]
source_date: unknown
---

# Jira ABC-12: a thing
EOF
cat > "$w/wiki/concepts/a-concept.md" <<'EOF'
---
title: "A concept"
sources:
  - raw/notes/2026-01-01-own-note.md
updated: 2026-01-04
sensitivity: secret-ish
---

# A concept
EOF
cat > "$w/output/summary.md" <<'EOF'
---
title: "Summary"
id: "out:fixedvalue01"
derived_by: "human"
---

# Summary
EOF
printf -- '---\ntitle: "Broken"\nno closing line\n' > "$w/raw/notes/2026-01-05-broken.md"

# --- step 1: schema and lint -------------------------------------------------
ok "unstamped root passes raw_check --wiki" "$here/raw_check.py" --wiki "$w"
says "unstamped root: one summary line" "warning fair-not-stamped: of 6 files"
says "unstamped root: missing id counted" "id 5"
silent "unstamped root: no per-file errors" "error fair-missing"
says "malformed frontmatter is a warning" "warning frontmatter-malformed"
says "unknown sensitivity is a warning" "warning fair-sensitivity-unknown: secret-ish (counts as confidential)"
mkdir -p "$w/.audit/fair"; printf 'id,path,source,date,sensitivity\n' > "$w/.audit/fair/ids.csv"
no "stamped root with missing fields fails" "$here/raw_check.py" --wiki "$w"
says "stamped root: per-file error" "own-note.md:1: error fair-missing-id"
says "stamped root: derived_by error" "error fair-missing-derived_by"
silent "a complete file has no error" "summary.md:1: error"
silent "_index.md is out of scope" "_index.md"
rm -r "$w/.audit"

# --- step 2: redaction keeps the line count, new kinds ---------------------
# Test values are built at run time, so this file holds nothing the leak check would flag.
s="$t/secrets"; mkdir -p "$s"
B="-----BEGIN"; E="-----END"; K="PRIVATE KEY-----"
{ echo "line one"; echo "$B RSA $K"; echo "MIIEowIBAAKCAQEAx1"; echo "MIIEowIBAAKCAQEAx2"; echo "$E RSA $K"; echo "line six"; } > "$s/pem.md"
no "pem block is found" "$here/raw_check.py" "$s/pem.md"
says "pem: kind reported" "private-key=1"
says "pem: line of the block" "lines 2"
ok "pem block is fixed" "$here/raw_check.py" --fix "$s/pem.md"
[ "$(wc -l < "$s/pem.md")" -eq 6 ] || { echo "FAIL: pem --fix changed the line count"; cat "$s/pem.md"; fail=1; }
[ "$(grep -c '^\[REDACTED:secret\]$' "$s/pem.md")" -eq 4 ] || { echo "FAIL: pem --fix wrote not one marker per line"; fail=1; }
has "pem: text around kept" "$s/pem.md" "^line six$"

AK="AKIA"; SK="wJalrXUtnFEMI/K7MDENG/bPxRfiCY"; SK2="EXAMPLEKEY12"
{ echo "aws_access_key_id = ${AK}IOSFODNN7EXAMPLE"; echo "and the other one"; echo "the value $SK$SK2"; } > "$s/aws.md"
no "aws secret is found" "$here/raw_check.py" "$s/aws.md"
says "aws: both kinds" "aws-key=1, aws-secret=1"
silent "aws: value never printed" "$SK"
ok "aws: fixed" "$here/raw_check.py" --fix "$s/aws.md"
if grep -q "$SK" "$s/aws.md"; then echo "FAIL: aws secret left after --fix"; fail=1; fi
{ echo "a commit ${SK}x0 with no key id near"; } > "$s/aws-alone.md"
ok "aws-like string without a key id is not a secret" "$here/raw_check.py" "$s/aws-alone.md"

T=token; V="abcd1234efgh5678ijkl"
{ echo "see https://example.com/file?a=1&$T=$V for it"; echo "public https://example.com/x?$T=short1"; } > "$s/url.md"
no "url credential is found" "$here/raw_check.py" "$s/url.md"
says "url: kind and line" "url-credential=1] lines 1"
silent "url: value never printed" "$V"
ok "url: fixed" "$here/raw_check.py" --fix "$s/url.md"
has "url: value replaced, URL kept" "$s/url.md" "example.com/file?a=1&$T=\[REDACTED:secret\] for it"

P=Password; PV="Sup3rS3cretValue"
{ printf '**%s:** %s\n' "$P" "$PV"
  printf '<strong>%s:</strong>&nbsp;%s\n' "$P" "$PV"
  printf '<td>%s</td><td>%s</td>\n' "$P" "$PV"
  printf '**%s:** ${DB_PASS}\n' "$P"
  printf '<strong>%s:</strong> <your-password>\n' "$P"
  printf 'the %s requirements are strict\n' "$P"
  printf '**%s** reset instructions\n' "$P"; } > "$s/pw.md"
no "password behind markup is found" "$here/raw_check.py" "$s/pw.md"
says "pw: three hits on lines 1-3 only" "password=3] lines 1,2,3$"
silent "pw: value never printed" "$PV"
ok "pw: fixed" "$here/raw_check.py" --fix "$s/pw.md"
if grep -q "$PV" "$s/pw.md"; then echo "FAIL: password left after --fix"; fail=1; fi
has "pw: placeholder kept" "$s/pw.md" 'DB_PASS'
has "pw: angle placeholder kept" "$s/pw.md" '<your-password>'

[ "$fail" = 0 ] && echo "test_fair: all passed" || { echo "test_fair: failures above"; exit 1; }
