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

[ "$fail" = 0 ] && echo "test_fair: all passed" || { echo "test_fair: failures above"; exit 1; }
