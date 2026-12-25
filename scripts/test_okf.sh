#!/bin/sh
# Tests for okf_export.py (OKF v0.3 export and check) on a synthetic wiki root in a temporary
# folder: the kit itself may not hold raw/ or topics/ folders.
# Usage: scripts/test_okf.sh   (PY=python3.9 to pick the interpreter; CI passes PY=python)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python3}
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
fail=0
w="$t/wiki"
b="$t/bundle"
run() { "$PY" -I "$@" > "$t/out" 2>&1; }
ok() { name=$1; shift; if ! run "$@"; then echo "FAIL (should exit 0): $name"; cat "$t/out"; fail=1; fi; }
no() { name=$1; shift; if run "$@"; then echo "FAIL (should exit non-zero): $name"; cat "$t/out"; fail=1; fi; }
code() { name=$1; want=$2; shift 2; set +e; "$PY" -I "$@" > "$t/out" 2>&1; got=$?; set -e
  if [ "$got" -ne "$want" ]; then echo "FAIL (exit $got, want $want): $name"; cat "$t/out"; fail=1; fi; }
says() { if ! grep -q -- "$2" "$t/out"; then echo "FAIL (no '$2' in output): $1"; cat "$t/out"; fail=1; fi; }
has() { if ! grep -qF -- "$3" "$2"; then echo "FAIL (no '$3' in $2): $1"; fail=1; fi; }
hasnt() { if grep -qF -- "$3" "$2"; then echo "FAIL ('$3' in $2): $1"; fail=1; fi; }
noline() { if grep -q -- "^$3" "$2"; then echo "FAIL (a line starts with '$3' in $2): $1"; fail=1; fi; }
gone() { if [ -e "$2" ]; then echo "FAIL (should not exist: $2): $1"; fail=1; fi; }
ox="$here/okf_export.py"

# --- a small wiki root ------------------------------------------------------
mkdir -p "$w/raw/notes" "$w/raw/articles" "$w/raw/repos" "$w/wiki/concepts" "$w/wiki/references" "$w/wiki/topics" "$w/output" "$w/.audit/fair"
printf '# Topic index\n\n- [Hidden secret title ZQX](raw/notes/2026-01-03-secret.md)\n' > "$w/_index.md"
cp "$w/_index.md" "$w/raw/_index.md"; printf '# Wiki\n' > "$w/wiki/_index.md"
printf -- '---\ntitle: "Test topic"\ndescription: "A synthetic topic for the OKF export test."\n---\n' > "$w/config.md"
printf '# Log\n\n## [2026-01-01] init | Topic created\n\n## [2026-01-05] ingest | Added [a concept](wiki/concepts/a-concept.md) and a note\n' > "$w/log.md"
cat > "$w/raw/notes/2026-01-01-own-note.md" <<'EOF'
---
title: "Own note"
source: "owner"
type: notes
ingested: 2026-01-01
authors: [owner]
source_date: 2026-01-01
derived_by: "human"
sensitivity: internal
id: "notes:aaaaaaaaaaaa"
---

# Own note

A plain note.
EOF
cat > "$w/raw/articles/2026-01-02-page.local.md" <<'EOF'
---
title: "Local page"
type: articles
sensitivity: internal
derived_by: "script:confluence_export@abc1234"
---
LOCALBODY
EOF
cat > "$w/raw/notes/2026-01-03-secret.md" <<'EOF'
---
title: "Hidden secret title ZQX"
type: notes
sensitivity: confidential
derived_by: "human"
id: "notes:cccccccccccc"
---
SECRETBODY
EOF
cat > "$w/raw/notes/2026-01-04-odd.md" <<'EOF'
---
title: "Odd level"
type: notes
sensitivity: secret-ish
derived_by: "human"
---
ODDBODY
EOF
cat > "$w/raw/repos/2026-01-05-tool-desk-check.md" <<'EOF'
---
title: "Desk check: a tool"
source: https://example.com/tool/tree/v1.0
type: repos
ingested: 2026-01-05
derived_by: "script:catalog_parts@abc1234"
---
# Desk check
EOF
cat > "$w/raw/notes/2026-01-06-transcribed.md" <<'EOF'
---
title: "Retyped"
type: notes
derived_by: "transcribed"
---
Retyped from a screenshot.
EOF
cat > "$w/raw/notes/2026-01-07-freetext.md" <<'EOF'
---
title: "Free text origin"
type: notes
derived_by: "someone typed it"
---
No schema value.
EOF
cat > "$w/wiki/concepts/a-concept.md" <<'EOF'
---
title: "A concept"
category: concept
summary: "One concept
  that wraps."
tags: [alpha, "beta, gamma"]
sources:
  - raw/notes/2026-01-01-own-note.md
  - raw/notes/2026-01-03-secret.md
  - raw/notes/2026-01-09-gone.md
created: 2026-01-04
updated: 2026-01-08
confidence: high
volatility: warm
verified: 2026-01-08
sensitivity: internal
derived_by: "model"
id: "wiki:dddddddddddd"
cites: ["notes:aaaaaaaaaaaa", "notes:cccccccccccc"]
related: raw/notes/2026-01-03-secret.md
---

# A concept

See [[adr-0002-new|the new ADR]] and [[missing-slug|Gone page]] and [[2026-01-03-secret|Secret note]].
Also [[adr-0003-maybe]] and [[adr-0002-new#Decision Outcome|outcome]] and [[references/adr-0001-old|old by path]].
Read [the note](../../raw/notes/2026-01-01-own-note.md), the [index](../_index.md), the [local page](../../raw/articles/2026-01-02-page.local.md), [kit docs](../../../docs/x.md) and [a site](https://example.com/a).
Keep `[[keep-me]]` as code.
See [the hidden one][sref], <a href="../../raw/notes/2026-01-03-secret.md">this</a>, ![[pic.png]] and [[2026-01-04-odd]].

[sref]: ../../raw/notes/2026-01-03-secret.md
[oref]: ../../raw/notes/2026-01-01-own-note.md

```
[[keep-too]] and [x](nowhere.md)
```
EOF
cat > "$w/wiki/references/adr-0001-old.md" <<'EOF'
---
title: "ADR-0001: old choice"
category: reference
status: superseded
tags: [adr]
derived_by: "model"
---
# ADR-0001

Superseded by [[adr-0002-new|ADR-0002]].
EOF
cat > "$w/wiki/references/adr-0002-new.md" <<'EOF'
---
title: "ADR-0002: new choice"
category: reference
status: accepted
derived_by: "model"
---
# ADR-0002

## Decision Outcome

Supersedes [[adr-0001-old]].
EOF
cat > "$w/wiki/references/adr-0003-maybe.md" <<'EOF'
---
title: "ADR-0003: proposed"
category: reference
status: proposed
derived_by: "model"
---
# ADR-0003
EOF
cat > "$w/wiki/references/adr-0004-no.md" <<'EOF'
---
title: "ADR-0004: rejected"
category: reference
status: rejected
derived_by: "model"
---
# ADR-0004

This was not superseded by [[adr-0002-new]].
EOF
cat > "$w/wiki/references/adr-0005-reverse.md" <<'EOF'
---
title: "ADR-0005: replaced, no forward link"
category: reference
status: superseded
derived_by: "model"
---
# ADR-0005

It was not superseded by [[adr-0003-maybe]].
EOF
cat > "$w/wiki/references/adr-0006-newer.md" <<'EOF'
---
title: "ADR-0006"
category: reference
status: accepted
derived_by: "model"
---
# ADR-0006

This decision supersedes [ADR-0005](adr-0005-reverse.md).
EOF
cat > "$w/wiki/topics/trial-like.md" <<'EOF'
---
title: "Trial-like page"
category: topic
status: tried
derived_by: "model"
---
# Trial-like
EOF
cat > "$w/output/summary.md" <<'EOF'
---
title: "Summary"
derived_by: "human"
---
# Summary
EOF
# Left out although their sensitivity is hard to read; skipped files; a reserved name
printf -- '---\ntitle: "Never closed"\nsensitivity: confidential\nMALFORMEDBODY\n' > "$w/raw/notes/2026-01-10-malformed.md"
printf -- '---\ntitle: "Continued"\nsensitivity:\n  confidential\n---\nCONTBODY\n' > "$w/raw/notes/2026-01-11-cont.md"
printf -- '---\r\ntitle: "Windows lines"\r\nsensitivity: confidential\r\n---\r\nCRLFBODY\r\n' > "$w/raw/notes/2026-01-12-crlf.md"
printf '\357\273\277---\ntitle: "With BOM"\nsensitivity: confidential\n---\nBOMBODY\n' > "$w/raw/notes/2026-01-13-bom.md"
printf -- '---\ntitle: "Latin-1 \351"\n---\n' > "$w/raw/notes/2026-01-14-latin1.md"
ln -s 2026-01-01-own-note.md "$w/raw/notes/2026-01-15-link.md"
printf -- '---\n"sensitivity": confidential\ntitle: "Quoted key"\n---\nQUOTEDBODY\n' > "$w/raw/notes/2026-01-17-quoted.md"
printf -- '---\n{sensitivity: confidential, title: "Flow"}\n---\nFLOWBODY\n' > "$w/raw/notes/2026-01-18-flow.md"
printf -- '\n---\nsensitivity: confidential\n---\nBLANKBODY\n' > "$w/raw/notes/2026-01-19-blank.md"
printf -- '---\ntitle: "Reserved"\ncategory: topic\n---\n# Reserved\n' > "$w/wiki/topics/index.md"
printf -- '---\r\ntitle: "Windows lines, internal"\r\ntype: notes\r\nderived_by: "human"\r\n---\r\nFine.\r\n' > "$w/raw/notes/2026-01-16-crlf-ok.md"
cat > "$w/wiki/references/adr-0007-text-status.md" <<'EOF'
---
title: "ADR-0007:
  a wrapped title"
category: reference
status: Superseded by ADR-0002
derived_by: "model"
foo_bar: "one"
foo-bar: "two"
---
# ADR-0007

Superseded by [[adr-0002-new]].
EOF
src_sum() { find "$w" -type f | LC_ALL=C sort | while read -r f; do cksum "$f"; done; }
src_sum > "$t/before"

# --- export -----------------------------------------------------------------
ok "export of the synthetic topic" "$ox" export "$w" --to "$b" --with-log
says "export: concepts" "okf export: 15 concepts from 25 files in scope"
says "export: local left out" "left out: \*.local.md: 1"
says "export: confidential, unknown and continued levels left out" "left out: confidential: 6"
says "export: flow-style and blank-line frontmatter left out" "left out: sensitivity not readable (counts as confidential): 2"
says "export: never-closed frontmatter left out" "left out: malformed frontmatter (counts as confidential): 1"
says "export: non-UTF-8 skipped" "skipped unreadable: 1"
says "export: symlink skipped" "skipped symlink: 1"
says "export: reserved name skipped" "skipped: reserved name index.md or log.md"
gone "no build folder left" "$t/.bundle.okf-tmp"
says "export runs check: clean" " 0 errors"
says "export: no licence known is a warning" "warning okf-license"
src_sum > "$t/after"
cmp -s "$t/before" "$t/after" || { echo "FAIL: the source root changed"; diff "$t/before" "$t/after"; fail=1; }

gone "local file not exported" "$b/raw/articles/2026-01-02-page.local.md"
gone "confidential file not exported" "$b/raw/notes/2026-01-03-secret.md"
gone "unknown level not exported" "$b/raw/notes/2026-01-04-odd.md"
gone "config.md is not a concept" "$b/config.md"
gone "no _index.md" "$b/_index.md"
for tok in ZQX LOCALBODY SECRETBODY ODDBODY MALFORMEDBODY CONTBODY CRLFBODY BOMBODY QUOTEDBODY FLOWBODY BLANKBODY cccccccccccc 2026-01-02-page 2026-01-03-secret 2026-01-04-odd 2026-01-10-malformed 2026-01-11-cont 2026-01-12-crlf 2026-01-13-bom; do
  if grep -rq -- "$tok" "$b"; then echo "FAIL: '$tok' of a left-out file reached the bundle"; grep -r -- "$tok" "$b"; fail=1; fi
done
[ -f "$b/raw/notes/2026-01-16-crlf-ok.md" ] || { echo "FAIL: an internal CRLF file was not exported"; fail=1; }
has "CRLF frontmatter read" "$b/raw/notes/2026-01-16-crlf-ok.md" 'type: "notes"'
hasnt "a source named index.md is not exported over the generated one" "$b/wiki/topics/index.md" 'Reserved'
has "generated topics index" "$b/wiki/topics/index.md" '* [Trial-like page](trial-like.md)'
a7="$b/wiki/references/adr-0007-text-status.md"
has "status with words after the keyword" "$a7" 'status: "deprecated"'
has "its superseded_by" "$a7" 'superseded_by: "adr-0002-new.md"'
has "wrapped title on one line" "$a7" 'title: "ADR-0007: a wrapped title"'
has "keys that normalise alike: first" "$a7" 'x-wikikit-foo-bar: "one"'
has "keys that normalise alike: second" "$a7" 'x-wikikit-foo-bar-2: "two"'

c="$b/wiki/concepts/a-concept.md"
has "category -> type" "$c" 'type: "concept"'
has "summary -> description, one line" "$c" 'description: "One concept that wraps."'
has "tags stay a list, quoted comma kept" "$c" 'tags: ["alpha", "beta, gamma"]'
has "source with a path relative to the file" "$c" '{"id": "notes:aaaaaaaaaaaa", "resource": "../../raw/notes/2026-01-01-own-note.md", "title": "Own note"}'
has "left-out source: generic id and descriptor only" "$c" '{"id": "withheld-1", "resource": "withheld: left out of this export (local or confidential)"}'
has "reference link to a left-out file stays text" "$c" 'See [the hidden one][sref], '
hasnt "reference definition of a left-out file dropped" "$c" '[sref]:'
has "reference definition kept" "$c" '[oref]: ../../raw/notes/2026-01-01-own-note.md'
has "HTML href to a left-out file neutralised" "$c" '<a href="#">this</a>'
has "embed of a missing file -> text" "$c" ', pic.png and '
has "wikilink without alias to a left-out file -> placeholder" "$c" 'and (a file left out of this export).'
has "cites: left-out id dropped" "$c" 'x-wikikit-cites: ["notes:aaaaaaaaaaaa"]'
has "carried path of a left-out file withheld" "$c" 'x-wikikit-related: "withheld"'
has "missing source: descriptor" "$c" '"resource": "not found in the source wiki: raw/notes/2026-01-09-gone.md"'
has "updated -> generated.at, derived_by model -> actor" "$c" 'generated: {"by": "model:unknown", "at": "2026-01-08T00:00:00Z"}'
has "sensitivity -> x-wikikit" "$c" 'x-wikikit-sensitivity: "internal"'
has "confidence -> x-wikikit" "$c" 'x-wikikit-confidence: "high"'
has "volatility -> x-wikikit" "$c" 'x-wikikit-volatility: "warm"'
has "id -> x-wikikit" "$c" 'x-wikikit-id: "wiki:dddddddddddd"'
has "plugin verified date is not an OKF verification" "$c" 'x-wikikit-verified: "2026-01-08"'
hasnt "no OKF verified key" "$c" 'verified: {'
has "derived_by kept" "$c" 'x-wikikit-derived-by: "model"'
has "wikilink with alias" "$c" '[the new ADR](../references/adr-0002-new.md)'
has "wikilink without alias" "$c" '[adr-0003-maybe](../references/adr-0003-maybe.md)'
has "wikilink with heading" "$c" '[outcome](../references/adr-0002-new.md#decision-outcome)'
has "wikilink with a path" "$c" '[old by path](../references/adr-0001-old.md)'
has "missing wikilink -> text" "$c" ' and Gone page and '
has "wikilink to a left-out file -> text" "$c" ' and Secret note.'
has "kept link" "$c" '[the note](../../raw/notes/2026-01-01-own-note.md)'
has "_index.md -> index.md" "$c" '[index](../index.md)'
has "link to a left-out file -> text" "$c" ', the local page, '
has "link out of the topic -> text" "$c" ', kit docs and '
has "URL kept" "$c" '[a site](https://example.com/a)'
has "code span untouched" "$c" 'Keep `[[keep-me]]` as code.'
has "fenced block untouched" "$c" '[[keep-too]] and [x](nowhere.md)'

r="$b/wiki/references"
has "accepted -> stable" "$r/adr-0002-new.md" 'status: "stable"'
has "proposed -> draft" "$r/adr-0003-maybe.md" 'status: "draft"'
has "rejected -> deprecated" "$r/adr-0004-no.md" 'status: "deprecated"'
hasnt "negated 'superseded by' is not a target" "$r/adr-0004-no.md" 'superseded_by'
has "superseded -> deprecated" "$r/adr-0001-old.md" 'status: "deprecated"'
has "superseded_by from the forward link" "$r/adr-0001-old.md" 'superseded_by: "adr-0002-new.md"'
has "ADR status kept" "$r/adr-0001-old.md" 'x-wikikit-status: "superseded"'
has "superseded_by from a newer ADR" "$r/adr-0005-reverse.md" 'superseded_by: "adr-0006-newer.md"'
has "non-ADR status kept as x-wikikit only" "$b/wiki/topics/trial-like.md" 'x-wikikit-status: "tried"'
noline "non-ADR status is not an OKF status" "$b/wiki/topics/trial-like.md" 'status:'
has "raw type -> type" "$b/raw/notes/2026-01-01-own-note.md" 'type: "notes"'
has "human -> human:owner, ingested -> generated.at" "$b/raw/notes/2026-01-01-own-note.md" 'generated: {"by": "human:owner", "at": "2026-01-01T00:00:00Z"}'
has "script -> producer/version" "$b/raw/repos/2026-01-05-tool-desk-check.md" '"by": "catalog_parts/abc1234"'
has "raw source URL -> origin entry" "$b/raw/repos/2026-01-05-tool-desk-check.md" '{"id": "origin", "resource": "https://example.com/tool/tree/v1.0"}'
has "transcribed -> model:transcribed" "$b/raw/notes/2026-01-06-transcribed.md" '"by": "model:transcribed"'
hasnt "free-text derived_by gives no generated" "$b/raw/notes/2026-01-07-freetext.md" 'generated:'
has "free-text derived_by kept" "$b/raw/notes/2026-01-07-freetext.md" 'x-wikikit-derived-by: "someone typed it"'
has "no category or type -> type from folder" "$b/output/summary.md" 'type: "output"'

has "root index: okf_version" "$b/index.md" 'okf_version: "0.3"'
has "root index: title from config.md" "$b/index.md" 'title: "Test topic"'
has "root index: description" "$b/index.md" 'description: "A synthetic topic for the OKF export test."'
hasnt "root index: no licence invented" "$b/index.md" 'license:'
has "root index links log.md" "$b/index.md" '[log.md](log.md)'
hasnt "sub index has no frontmatter" "$b/wiki/references/index.md" '---'
has "sub index lists concepts with description" "$b/wiki/concepts/index.md" '* [A concept](a-concept.md) - One concept that wraps.'
has "sub index lists folders" "$b/wiki/index.md" '* [references/](references/index.md) - 7 concepts'
[ "$(grep -m1 '^## ' "$b/log.md")" = "## 2026-01-05" ] || { echo "FAIL: log.md does not start with the newest date"; cat "$b/log.md"; fail=1; }
has "log entry with link" "$b/log.md" '* **ingest**: Added [a concept](wiki/concepts/a-concept.md) and a note'

# --- flags ------------------------------------------------------------------
echo stale > "$b/stale.txt"
ok "export with --include-local --include-confidential --license --human-id --model-actor" "$ox" export "$w" --to "$b" --include-local --include-confidential --license MIT --human-id tester --model-actor claude-code/test-model
gone "a marked folder is replaced, stale files go" "$b/stale.txt"
has "--model-actor" "$c" '"by": "claude-code/test-model"'
[ -f "$b/raw/notes/2026-01-10-malformed.md" ] || { echo "FAIL: --include-confidential takes a never-closed frontmatter too"; fail=1; }
[ -f "$b/raw/articles/2026-01-02-page.local.md" ] || { echo "FAIL: --include-local"; fail=1; }
[ -f "$b/raw/notes/2026-01-03-secret.md" ] || { echo "FAIL: --include-confidential"; fail=1; }
has "--license" "$b/index.md" 'license: "MIT"'
has "--human-id" "$b/raw/notes/2026-01-01-own-note.md" '"by": "human:tester"'
has "an included source gets its path" "$c" '"resource": "../../raw/notes/2026-01-03-secret.md"'
gone "log.md only with --with-log" "$b/log.md"
printf '{"license": "CC-BY-4.0", "title": "Product title"}\n' > "$w/.audit/fair/product.json"
ok "export with a product card" "$ox" export "$w" --to "$b"
has "product.json licence" "$b/index.md" 'license: "CC-BY-4.0"'
has "product.json title" "$b/index.md" 'title: "Product title"'
rm "$w/.audit/fair/product.json"

# --- folder safety ------------------------------------------------------------
code "DIR inside ROOT is refused" 2 "$ox" export "$w" --to "$w/out"
code "DIR equal to ROOT is refused" 2 "$ox" export "$w" --to "$w"
mkdir -p "$t/full"; echo keep > "$t/full/keep.txt"
code "non-empty DIR without the marker is refused" 2 "$ox" export "$w" --to "$t/full"
[ -f "$t/full/keep.txt" ] || { echo "FAIL: a refused export removed a file"; fail=1; }
code "a folder that is not a wiki root is refused" 2 "$ox" export "$t/full" --to "$t/x"
code "a bad --license is refused" 2 "$ox" export "$w" --to "$t/x" --license "not a licence"
code "a bad --model-actor is refused" 2 "$ox" export "$w" --to "$t/x" --model-actor "no actor"

# --- a left-out file named in exported text -----------------------------------
w2="$t/wiki2"; mkdir -p "$w2/raw/notes" "$w2/wiki/concepts"
printf -- '---\ntitle: "Hidden"\ntype: notes\nsensitivity: confidential\nid: "notes:hhhhhhhhhhhh"\n---\nHIDDENBODY\n' > "$w2/raw/notes/2026-02-01-hidden-plan.md"
printf -- '---\ntitle: "C"\ncategory: concept\nderived_by: "model"\n---\nMentions 2026-02-01-hidden-plan in prose.\n' > "$w2/wiki/concepts/c.md"
code "a left-out file named in prose is an error" 1 "$ox" export "$w2" --to "$t/b2"
says "the scan names the bundle file" "wiki/concepts/c.md: names a left-out file"
says "nothing is written" "nothing written"
gone "a failing export writes no bundle" "$t/b2"
gone "and leaves no build folder" "$t/.b2.okf-tmp"
printf -- '---\ntitle: "Project"\ncategory: concept\nderived_by: "model"\n---\nThe project page.\n' > "$w2/wiki/concepts/project.md"
printf -- '---\ntitle: "Project, local copy"\n---\nLocal.\n' > "$w2/wiki/concepts/project.local.md"
printf -- '---\ntitle: "C"\ncategory: concept\nderived_by: "model"\n---\nNo mention, only the project and [[project]].\n' > "$w2/wiki/concepts/c.md"
ok "without the mention the export is clean (a foo.md and foo.local.md pair is no hit)" "$ox" export "$w2" --to "$t/b2"
has "the wikilink goes to the exported file of the pair" "$t/b2/wiki/concepts/c.md" '[project](project.md)'
printf -- '---\ntitle: "C"\ncategory: concept\nderived_by: "model"\n---\nSee project.local.md again.\n' > "$w2/wiki/concepts/c.md"
code "naming the left-out file of the pair is an error" 1 "$ox" export "$w2" --to "$t/b2"
has "a failing export keeps the previous bundle" "$t/b2/wiki/concepts/c.md" 'No mention, only the project'
gone "and leaves no old copy aside" "$t/.b2.okf-old"

# --- check catches what it should -------------------------------------------
ok "clean bundle passes check" "$ox" export "$w" --to "$b" --with-log --license MIT
ok "check alone" "$ox" check "$b"
says "check: no warnings with a licence" " 0 warnings"
ok "check --json" "$ox" check "$b" --json
"$PY" -I -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["errors"]==0 and d["counts"]["concepts"]==15, d["counts"]' "$t/out" || { echo "FAIL: check --json"; fail=1; }
cb="$t/bad/wiki/concepts/a-concept.md"
bad() { name=$1; rule=$2; rm -rf "$t/bad"; cp -R "$b" "$t/bad"; shift 2; "$@"; no "check: $name" "$ox" check "$t/bad"; says "check: $name" "$rule"; }
edit() { "$PY" -I -c 'import sys; p,a,z=sys.argv[1:]; s=open(p).read(); assert a in s, a; open(p,"w").write(s.replace(a,z,1))' "$@"; }
bad "no type" "okf-no-type" edit "$t/bad/output/summary.md" 'type: "output"' 'kind: "output"'
bad "no frontmatter" "okf-no-type" sh -c "printf '# plain\n' > '$t/bad/wiki/plain.md'"
bad "wikilink left" "okf-wikilink" sh -c "printf '\nSee [[a-concept]].\n' >> '$t/bad/wiki/topics/trial-like.md'"
bad "missing link target" "okf-link-missing" sh -c "printf '\nSee [x](nope.md).\n' >> '$t/bad/wiki/topics/trial-like.md'"
bad "link out of the bundle" "okf-link-outside" sh -c "printf '\nSee [x](../../../elsewhere.md).\n' >> '$t/bad/wiki/topics/trial-like.md'"
bad "link into a dot-path" "okf-link-hidden" sh -c "mkdir -p '$t/bad/.x'; touch '$t/bad/.x/y.md'; printf '\nSee [x](../../.x/y.md).\n' >> '$t/bad/wiki/topics/trial-like.md'"
bad "path from the bundle root that is missing" "okf-path-missing" edit "$t/bad/wiki/references/adr-0001-old.md" 'superseded_by: "adr-0002-new.md"' 'superseded_by: "/wiki/adr-0002-new.md"'
bad "source path written from the bundle root without /" "okf-path-missing" edit "$cb" '"resource": "../../raw/notes/2026-01-01-own-note.md"' '"resource": "raw/notes/2026-01-01-own-note.md"'
bad "bad actor" "okf-actor" edit "$cb" '"by": "model:unknown"' '"by": "model"'
bad "bad timestamp" "okf-timestamp" edit "$cb" '"at": "2026-01-08T00:00:00Z"' '"at": "2026-01-08T00:00:00"'
bad "duplicate key" "duplicate key" edit "$cb" 'title: "A concept"' 'title: "A concept"
title: "Again"'
bad "unparsed line" "line not read" edit "$cb" 'title: "A concept"' 'title: "A concept"
  stray: indented'
bad "sub index with frontmatter" "okf-index-frontmatter" sh -c "printf -- '---\ntitle: x\n---\n' | cat - '$t/bad/wiki/index.md' > '$t/i' && mv '$t/i' '$t/bad/wiki/index.md'"
bad "okf_version not a string" "okf-version" edit "$t/bad/index.md" 'okf_version: "0.3"' 'okf_version: 0.3'
bad "no root index" "okf-root-index" rm "$t/bad/index.md"
bad "log.md with frontmatter" "okf-log-frontmatter" sh -c "printf -- '---\nx: 1\n---\n' | cat - '$t/bad/log.md' > '$t/l' && mv '$t/l' '$t/bad/log.md'"
bad "log.md heading not a date" "okf-log-date" edit "$t/bad/log.md" '## 2026-01-05' '## [2026-01-05] ingest'
rm -rf "$t/bad"; cp -R "$b" "$t/bad"; edit "$cb" '"at": "2026-01-08T00:00:00Z"' '"at": "2026-01-08T00:00:00.5+02:00"'
ok "an RFC 3339 fraction of one digit with an offset is valid (also on Python 3.9)" "$ox" check "$t/bad"
rm -rf "$t/bad"; cp -R "$b" "$t/bad"; edit "$cb" '"at": "2026-01-08T00:00:00Z"' '"at": "2026-01-08"'
ok "a date alone in generated.at is valid" "$ox" check "$t/bad"
says "but a warning: the spec asks for a date-time" "warning okf-date-only"
rm -rf "$t/bad"; cp -R "$b" "$t/bad"; edit "$cb" 'x-wikikit-id:' 'verified: {"by": "human:a", "at": "2026-01-08"}
x-wikikit-id:'
ok "a date alone in verified[].at is valid" "$ox" check "$t/bad"
says "but a warning there too" "warning okf-date-only: verified\[\]"
bad "an impossible date alone" "okf-timestamp" edit "$cb" '"at": "2026-01-08T00:00:00Z"' '"at": "2026-02-30"'
if grep -q "okf-date-only" "$t/out"; then echo "FAIL: an impossible date also got okf-date-only"; cat "$t/out"; fail=1; fi
bad "a date that does not exist" "okf-timestamp" edit "$cb" '"at": "2026-01-08T00:00:00Z"' '"at": "2026-02-30T00:00:00Z"'
rm -rf "$t/bad"; cp -R "$b" "$t/bad"; edit "$cb" 'x-wikikit-id:' 'localkey:'
ok "a key without x- prefix is only a warning" "$ox" check "$t/bad"
says "warning for a key without x- prefix" "warning okf-key-no-x-prefix"
rm -rf "$t/bad"; cp -R "$b" "$t/bad"; mv "$t/bad/wiki/concepts/a-concept.md" "$t/bad/wiki/concepts/A-Concept.md"
no "case mismatch is an error, also on a case-insensitive disk" "$ox" check "$t/bad"
says "case mismatch rule" "okf-link-case\|okf-link-missing"

if [ "$fail" -ne 0 ]; then echo "test_okf: FAILED"; exit 1; fi
echo "test_okf: all passed"
