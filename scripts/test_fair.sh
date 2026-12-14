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

# A directory after `pwd` is not a secret; any other value after it, and a path after `password`, still are.
W=pwd
{ printf '%s : /Users/someone/Documents/tmp/proj\n' "$W"
  printf '%s=~/work/proj\n' "$W"
  printf '**%s:** /home/someone/work\n' "$W"; } > "$s/pwd-path.md"
ok "pwd: a directory is not a secret" "$here/raw_check.py" "$s/pwd-path.md"
{ printf '%s = %s\n' "$W" "$PV"
  printf '**%s:** %s\n' "$W" "$PV"
  printf '%s: /not-a-dir-%s\n' "$P" "$PV"; } > "$s/pwd-secret.md"
no "pwd: other values are still secrets" "$here/raw_check.py" "$s/pwd-secret.md"
says "pwd: all three lines found" "lines 1,2,3$"

# --- step 3: identifiers, derived_by and ids.csv ----------------------------
st() { "$PY" -I "$here/fair_stamp.py" "$@"; }
tree() { (cd "$1" && find . -type f | LC_ALL=C sort | xargs cksum | cksum); }
ids="$w/.audit/fair/ids.csv"
R='--derived-by=raw/notes/*=human'; L='--derived-by=raw/*.local.md=script:atlassian_export@unknown'
before=$(tree "$w")
no "--check on an unstamped root" "$here/fair_stamp.py" --check "$w"
ok "--dry-run" "$here/fair_stamp.py" --dry-run "$w"
says "--dry-run lists a file" "would stamp raw/notes/2026-01-01-own-note.md: id=notes:"
says "--dry-run counts undecided raw files" "undecided 3"
[ "$(tree "$w")" = "$before" ] || { echo "FAIL: --dry-run or --check changed the root"; fail=1; }
no "a bad --derived-by value is refused" "$here/fair_stamp.py" --derived-by 'raw/*=guess' "$w"
ok "stamp" "$here/fair_stamp.py" "$R" "$L" "$w"
says "stamp: summary" "6 files; stamped id 4, derived_by 4; undecided 0, malformed 1"
says "stamp: malformed file named" "malformed frontmatter, skipped: raw/notes/2026-01-05-broken.md"
has "confluence page gets its system form" "$w/raw/articles/2026-01-02-confluence-page.local.md" '^id: "conf:SP:123"$'
has "jira issue gets its system form" "$w/raw/data/2026-01-03-jira-abc-12-thing.local.md" '^id: "jira:ABC-12"$'
has "a note gets a hash of its category" "$w/raw/notes/2026-01-01-own-note.md" '^id: "notes:[0-9a-f]\{12\}"$'
has "a note gets the --derived-by rule" "$w/raw/notes/2026-01-01-own-note.md" '^derived_by: "human"$'
has "an export gets its rule" "$w/raw/data/2026-01-03-jira-abc-12-thing.local.md" '^derived_by: "script:atlassian_export@unknown"$'
has "an article gets wiki: and model" "$w/wiki/concepts/a-concept.md" '^id: "wiki:[0-9a-f]\{12\}"$'
has "an article gets model" "$w/wiki/concepts/a-concept.md" '^derived_by: "model"$'
has "an existing id is kept" "$w/output/summary.md" '^id: "out:fixedvalue01"$'
has "fields go at the end of the frontmatter" "$w/raw/notes/2026-01-01-own-note.md" 'source_date: 2026-01-01'
sed -n '/^source_date/{n;p;}' "$w/raw/notes/2026-01-01-own-note.md" | grep -q '^id: ' || { echo "FAIL: id not right after the old fields"; fail=1; }
[ "$(wc -l < "$ids")" -eq 6 ] || { echo "FAIL: ids.csv should hold a header and 5 rows"; cat "$ids"; fail=1; }
has "ids.csv: effective sensitivity of an unknown value" "$ids" '^wiki:[0-9a-f]*,wiki/concepts/a-concept.md,,2026-01-04,confidential$'
has "ids.csv: unknown source_date and no updated gives no date" "$ids" '^jira:ABC-12,raw/data/2026-01-03-jira-abc-12-thing.local.md,jira:ABC-12,,internal$'
once=$(tree "$w")
ok "second stamp" "$here/fair_stamp.py" "$R" "$L" "$w"
says "second stamp: nothing to do" "stamped id 0, derived_by 0;.*ids.csv unchanged"
[ "$(tree "$w")" = "$once" ] || { echo "FAIL: a second stamp changed files"; fail=1; }
ok "--check after stamping" "$here/fair_stamp.py" --check "$R" "$L" "$w"
no "raw_check on the stamped root flags the malformed file" "$here/raw_check.py" --wiki "$w"
says "stamped root: malformed file has errors" "2026-01-05-broken.md:1: error fair-missing-id"
silent "stamped root: stamped files are complete" "own-note.md:1: error"
rm "$w/raw/notes/2026-01-05-broken.md"

# a copy of an issue in another folder gets @<folder>
mkdir -p "$w/raw/data/old"
sed -e '/^id:/d' -e '/^derived_by:/d' "$w/raw/data/2026-01-03-jira-abc-12-thing.local.md" > "$w/raw/data/old/2026-01-03-jira-abc-12-copy.local.md"
ok "a copy in another folder" "$here/fair_stamp.py" "$L" "$w"
has "the copy gets @<folder>" "$w/raw/data/old/2026-01-03-jira-abc-12-copy.local.md" '^id: "jira:ABC-12@raw/data/old"$'

# one page exported twice under two names
for n in one two; do printf -- '---\ntitle: "P"\nsource: "confluence:SP/pageId=555"\nid: "conf:SP:555"\nderived_by: "human"\n---\n' > "$w/raw/articles/2026-01-06-page-$n.local.md"; done
cp "$w/raw/notes/2026-01-01-own-note.md" "$t/own-note.before"
printf -- '---\ntitle: "Unstamped"\nsource: "x"\n---\n' > "$w/raw/notes/2026-01-07-new.md"
no "a page exported twice exits 1" "$here/fair_stamp.py" "$R" "$w"
says "duplicates: example given" "conf:SP:555: raw/articles/2026-01-06-page-one.local.md, raw/articles/2026-01-06-page-two.local.md"
has "duplicates: nothing written" "$w/raw/notes/2026-01-07-new.md" '^source: "x"$'
if grep -q '^id:' "$w/raw/notes/2026-01-07-new.md"; then echo "FAIL: a file was stamped despite duplicates"; fail=1; fi
rm "$w/raw/articles/2026-01-06-page-"*.local.md
# two unstamped exports of one page in the same folder are duplicates too
for n in one two; do printf -- '---\ntitle: "P"\nsource: "confluence:SP/pageId=777"\n---\n' > "$w/raw/articles/2026-01-08-page-$n.local.md"; done
no "same page twice in one folder exits 1" "$here/fair_stamp.py" "$R" "$L" "$w"
says "same folder: duplicate named" "conf:SP:777: "
rm "$w/raw/articles/2026-01-08-page-"*.local.md

# a moved file keeps its id; an absent local export keeps its row; a removed file is counted
ok "stamp the new note" "$here/fair_stamp.py" "$R" "$w"
nid=$(sed -n 's/^id: "\(.*\)"$/\1/p' "$w/raw/notes/2026-01-01-own-note.md")
mkdir -p "$w/raw/notes/sub"; mv "$w/raw/notes/2026-01-01-own-note.md" "$w/raw/notes/sub/renamed.md"
rm "$w/raw/articles/2026-01-02-confluence-page.local.md" "$w/wiki/concepts/a-concept.md"
ok "stamp after a move" "$here/fair_stamp.py" "$R" "$w"
says "the move is printed" "moved: raw/notes/2026-01-01-own-note.md -> raw/notes/sub/renamed.md"
says "local-missing and gone counted" "local-missing 1, gone 1,"
has "the moved file keeps its id" "$ids" "^$nid,raw/notes/sub/renamed.md,"
has "an absent local export keeps its row" "$ids" '^conf:SP:123,raw/articles/2026-01-02-confluence-page.local.md,'
if grep -q 'a-concept.md' "$ids"; then echo "FAIL: a removed article kept its row"; fail=1; fi
ok "--check after the move" "$here/fair_stamp.py" --check "$R" "$w"

# --- step 4: tombstones -------------------------------------------------------
tombs="$w/.audit/fair/tombstones.csv"
has "a removed article is tombstoned" "$tombs" '^wiki:[0-9a-f]\{12\},wiki/concepts/a-concept.md,,20[0-9][0-9]-[0-9][0-9]-[0-9][0-9],no longer in the wiki$'
if grep -q -e "^conf:SP:123," -e "^$nid," "$tombs"; then echo "FAIL: a moved file or an absent local export was tombstoned"; fail=1; fi
# an identifier that comes back leaves the tombstones
aid=$(sed -n 's/^\(wiki:[0-9a-f]*\),wiki\/concepts\/a-concept.md,.*/\1/p' "$tombs")
printf -- '---\ntitle: "Back"\nid: "%s"\nderived_by: "model"\n---\n' "$aid" > "$w/wiki/concepts/back.md"
ok "stamp after a restore" "$here/fair_stamp.py" "$w"
says "a restored id is revived" "revived 1;"
if grep -q "^$aid," "$tombs"; then echo "FAIL: a restored id stayed in tombstones.csv"; fail=1; fi
has "a restored id is back in ids.csv" "$ids" "^$aid,wiki/concepts/back.md,"
# --reason
rm "$w/raw/notes/2026-01-07-new.md"
ok "stamp with --reason" "$here/fair_stamp.py" --reason "merged into the summary" "$w"
has "--reason sets the reason" "$tombs" ',raw/notes/2026-01-07-new.md,x,20[0-9-]*,merged into the summary$'
# --retire-local
no "--retire-local with no such row exits 1" "$here/fair_stamp.py" --retire-local raw/articles/none.local.md "$w"
says "--retire-local: unmatched path named" "raw/articles/none.local.md: no row of an absent"
ok "--retire-local" "$here/fair_stamp.py" --retire-local "$w/raw/articles/2026-01-02-confluence-page.local.md" "$w"
says "--retire-local: counted" "retired 1,"
has "a retired local export is tombstoned" "$tombs" '^conf:SP:123,raw/articles/2026-01-02-confluence-page.local.md,confluence:SP/pageId=123,20[0-9-]*,local export retired$'
if grep -q '^conf:SP:123,' "$ids"; then echo "FAIL: a retired local export kept its ids.csv row"; fail=1; fi
ok "--check after tombstoning" "$here/fair_stamp.py" --check "$w"
# a clone without local exports gets no tombstones
c="$t/clone"; cp -R "$w" "$c"; find "$c" -name '*.local.md' -exec rm {} +
ok "stamp a clone without local exports" "$here/fair_stamp.py" "$c"
says "clone: local rows kept, nothing gone" "local-missing 2, gone 0, retired 0, revived 0; ids.csv unchanged, tombstones.csv unchanged"
cmp -s "$tombs" "$c/.audit/fair/tombstones.csv" || { echo "FAIL: the clone's tombstones.csv changed"; fail=1; }

# check_evidence: a removed or a moved source, by tombstones.csv and the git history of ids.csv
e="$t/ev"; mkdir -p "$e/raw/notes" "$e/wiki/concepts"
for n in a b; do printf -- '---\ntitle: "%s"\nsource: "owner"\n---\n\nThe value is 4242.\n' "$n" > "$e/raw/notes/$n.md"; done
cat > "$e/wiki/concepts/x.md" <<'EOF'
---
title: "X"
sources: [raw/notes/a.md, raw/notes/b.md]
---

# X

It says 4242.

## Sources

- [a](../../raw/notes/a.md)
- [b](../../raw/notes/b.md)
EOF
ok "check_evidence before stamping" "$here/check_evidence.py" --no-coverage "$e"
ok "stamp the evidence root" "$here/fair_stamp.py" '--derived-by=raw/*=human' "$e"
g() { git -C "$e" -c user.name=test -c user.email=test@example.invalid "$@" > /dev/null 2>&1; }
g init -q && g add -A && g commit -q -m stamped || { echo "FAIL: git setup"; fail=1; }
mkdir "$e/raw/notes/sub"; mv "$e/raw/notes/a.md" "$e/raw/notes/sub/a.md"; rm "$e/raw/notes/b.md"
ok "stamp after a move and a removal" "$here/fair_stamp.py" "$e"
no "check_evidence: moved and removed sources are errors" "$here/check_evidence.py" --no-coverage "$e"
says "uncommitted move found" "x.md:1: error source-moved: raw/notes/sub/a.md (cited as raw/notes/a.md)"
says "removal found" "x.md:1: error source-removed: raw/notes/b.md (id notes:[0-9a-f]*, removed 20[0-9-]*: no longer in the wiki)"
says "a body link says where the file went" "broken-link: ../../raw/notes/a.md (moved to raw/notes/sub/a.md)"
silent "the moved file still grounds the article" "number-not-in-sources"
g add -A && g commit -q -m moved
no "check_evidence after the commit" "$here/check_evidence.py" --no-coverage "$e"
says "committed move found in git history" "error source-moved: raw/notes/sub/a.md"
rm -rf "$e/.git"
# check_evidence: an output's own figures, marked per line, are warnings even with --strict
o="$t/own"; mkdir -p "$o/raw/notes" "$o/output" "$o/wiki"
printf -- '---\ntitle: "n"\nsource: "owner"\n---\n\nThe base is 4242.\n' > "$o/raw/notes/n.md"
printf -- '---\ntitle: "O"\nsources: [raw/notes/n.md]\n---\n\n# O\n\nBase 4242, our estimate 31.5 PM. <!-- own-figures -->\n\nAlso 77.5 unmarked.\n\n## Sources\n\n- raw/notes/n.md\n' > "$o/output/o.md"
no "check_evidence --strict: an unmarked ungrounded number is an error" "$here/check_evidence.py" --strict --output --no-coverage "$o"
says "own figure is a warning" "o.md:8: warn number-own-figure: 31.5"
says "unmarked number stays an error" "o.md:10: error number-not-in-sources: 77.5"
sed -i.bak 's/^Also 77.5 unmarked.$/Also unmarked./' "$o/output/o.md" && rm -f "$o/output/o.md.bak"
printf -- '\nThe raw says ~1,950h and VPC 198.51.100.0/24.\n' >> "$o/raw/notes/n.md"
printf -- '\nEffort 1,950 hours in VPC 198.51.100.0/24.\n' >> "$o/output/o.md"
ok "check_evidence --strict: only own figures left passes" "$here/check_evidence.py" --strict --output --no-coverage "$o"
mkdir -p "$o/wiki/concepts"; sed 's/^# O$/# W/' "$o/output/o.md" > "$o/wiki/concepts/w.md"
no "own-figures counts only in output/" "$here/check_evidence.py" --strict --output --no-coverage "$o"
says "the marker in wiki/ does not soften" "w.md:8: error number-not-in-sources: 31.5"
no "check_evidence without git" "$here/check_evidence.py" --no-coverage "$e"
says "without git a move is a missing source" "error source-missing: raw/notes/a.md"
says "without git a removal is still found" "error source-removed: raw/notes/b.md"

# --- step 5: access rule --------------------------------------------------------
a="$t/acc"; mkdir -p "$a/raw/notes" "$a/raw/articles" "$a/wiki/concepts" "$a/output"
printf -- '---\ntitle: "Open"\nsource: "owner"\n---\n\nPlain words.\n' > "$a/raw/notes/open.md"
printf -- '---\ntitle: "Page"\nsource: "confluence:SP/pageId=9"\nsensitivity: confidential\n---\n\nPlain words.\n' > "$a/raw/articles/page.local.md"
printf -- '---\ntitle: "Odd"\nsource: "owner"\nsensitivity: restricted\n---\n\nPlain words.\n' > "$a/raw/notes/odd.md"
art() { printf -- '---\ntitle: "%s"\nsources: [%s]\n%b---\n\nPlain words.\n' "$1" "$2" "$3" > "$a/$4"; }
art Plain raw/notes/open.md "" wiki/concepts/plain.md
art Leaky raw/articles/page.local.md "" wiki/concepts/leaky.md
art Odd raw/notes/odd.md 'sensitivity: internal\n' wiki/concepts/odd.md
art Brief raw/articles/page.local.md "" output/brief.md
ok "access: a warning by default" "$here/check_evidence.py" --no-coverage "$a"
says "access: internal article citing a confidential file" "wiki/concepts/leaky.md:1: warn sensitivity-weaker-than-source: internal < confidential (raw/articles/page.local.md)"
says "access: an unknown value counts as confidential" "wiki/concepts/odd.md:1: warn sensitivity-weaker-than-source: internal < confidential (raw/notes/odd.md)"
silent "access: an internal source is fine" "plain.md:1: warn sensitivity"
silent "access: output/ only with --output" "output/brief.md"
no "access: an error under --strict" "$here/check_evidence.py" --no-coverage --strict --output "$a"
says "access: --strict" "wiki/concepts/leaky.md:1: error sensitivity-weaker-than-source"
says "access: an output too" "output/brief.md:1: error sensitivity-weaker-than-source: internal < confidential"
art Leaky raw/articles/page.local.md 'sensitivity: confidential\n' wiki/concepts/leaky.md
art Odd raw/notes/odd.md 'sensitivity: confidential\n' wiki/concepts/odd.md
art Brief raw/articles/page.local.md 'sensitivity: confidential\n' output/brief.md
ok "access: confidential articles pass --strict" "$here/check_evidence.py" --no-coverage --strict --output "$a"
silent "access: nothing flagged" "sensitivity-weaker-than-source"
# an absent local export counts at the level of its ids.csv row
ok "stamp the access root" "$here/fair_stamp.py" '--derived-by=raw/*=human' "$a"
rm "$a/raw/articles/page.local.md"
art Leaky raw/articles/page.local.md "" wiki/concepts/leaky.md
no "access: an absent local export by its ids.csv row" "$here/check_evidence.py" --no-coverage --strict "$a"
says "access: level from ids.csv" "wiki/concepts/leaky.md:1: error sensitivity-weaker-than-source: internal < confidential (raw/articles/page.local.md)"

# several roots: a shared id is information, not a duplicate
w2="$t/wiki2"; mkdir -p "$w2/output"; cp "$w/output/summary.md" "$w2/output/"
ok "two roots" "$here/fair_stamp.py" "$w" "$w2"
says "shared id reported as information" "info: 1 id(s) shared across roots (not duplicates): out:fixedvalue01"

# system forms, as the exporters and the stamper derive them
run - <<EOF || { echo "FAIL: system_id forms"; cat "$t/out"; fail=1; }
import sys; sys.path.insert(0, "$here"); import fair_schema as f
cases = {("confluence:SP/pageId=12", ""): "conf:SP:12",
         ("confluence:SP/pageId=12/attachment/Big Plan.pptx", ""): "conf:SP:12/att:big-plan-pptx",
         ("confluence:site/SP/page=34", ""): "conf:SP:34",
         ("jira:AB-7 (epic) + child issues", ""): "jira:AB-7",
         ("jira:AB-7/attachment/x.pdf", ""): "jira:AB-7/att:x-pdf",
         ("jira:site/AB (CSV export 2026-01-01)", "Jira AB-9: thing"): "jira:AB-9",
         ("jira:site/AB (CSV export 2026-01-01)", "Jira AB unparented issues: ui"): "jira:AB/unparented-ui",
         ("jira:site/AB (CSV export 2026-01-01)", "Jira AB index: epics and unparented groups"): "jira:AB/index",
         ("https://example.com/a", "A"): None}
bad = [(k, f.system_id(*k), v) for k, v in cases.items() if f.system_id(*k) != v]
sys.exit(f"wrong: {bad}" if bad else 0)
EOF

# a converter writes derived_by; scaffold_wiki.py starts a root with the layer
printf 'WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello there.\n' > "$t/m.vtt"
printf '[{"src": "%s", "out": "%s", "title": "M", "source": "m.vtt", "source_date": "unknown"}]' "$t/m.vtt" "$t/m.local.md" > "$t/plan.json"
ok "vtt2md" "$here/vtt2md.py" "$t/plan.json"
has "a converter writes derived_by" "$t/m.local.md" '^derived_by: "script:vtt2md@[0-9a-f unknow]*"$'
tpl="$t/tpl"; mkdir -p "$tpl/raw"; printf '# i\n' > "$tpl/raw/_index.md"
printf -- '---\ntitle: "Tpl Topic Guide"\ncreated: 2026-10-15\nupdated: 2026-10-15\n---\n\n# Tpl Topic Guide\n' > "$tpl/schema.md"
ok "scaffold_wiki" "$here/scaffold_wiki.py" "$tpl" "$t/new" "New" "A new wiki" "Scope"
has "a new root has ids.csv" "$t/new/.audit/fair/ids.csv" '^id,path,source,date,sensitivity$'
has "a new root has links.csv" "$t/new/.audit/fair/links.csv" '^from_id,type,to_id$'

# check_evidence: fenced blocks are code, not claims (links still checked)
g="$t/fence"; mkdir -p "$g/raw/notes" "$g/wiki/concepts"
printf -- '---\ntitle: "N"\nsource: "owner"\n---\n\nPlain words.\n' > "$g/raw/notes/n.md"
cat > "$g/wiki/concepts/f.md" <<'MD'
---
title: "F"
sources: [raw/notes/n.md]
---

# F

```yaml
# Sources
source: "<URL, or a path to the original, or a label>"
size: 4711
date: 2031-02-03
```

~~~
note: "a quoted template line that no raw file holds"
~~~

Outside: "a quoted claim that no raw file holds at all" and 5822 and 2032-04-05.

## Sources

- [n](../../raw/notes/n.md)
MD
no "fence: claims outside a block are still errors" "$here/check_evidence.py" --no-coverage --strict "$g"
says "fence: a quote outside" "quote-not-in-sources: a quoted claim that no raw file holds at all"
says "fence: a number outside (a # line inside is not a heading)" "number-not-in-sources: 5822"
says "fence: a date outside" "date-not-in-sources: 2032-04-05"
silent "fence: no quote inside a backtick block" "<URL, or a path"
silent "fence: no number inside" "4711"
silent "fence: no date inside" "2031-02-03"
silent "fence: no quote inside a tilde block" "a quoted template line"
perl -pi -e 's/^Outside: .*$/Outside: plain words./' "$g/wiki/concepts/f.md"
ok "fence: only fenced claims left, no findings" "$here/check_evidence.py" --no-coverage --strict "$g"
printf '\n```\n[x](missing.md)\n```\n' >> "$g/wiki/concepts/f.md"
no "fence: a broken link inside a block is still found" "$here/check_evidence.py" --no-coverage --strict "$g"
says "fence: broken link" "broken-link: missing.md"

# --- step 6a: line citations in check_evidence ------------------------------------
l="$t/lines"
mkdir -p "$l/raw/notes" "$l/wiki/concepts"
cat > "$l/raw/notes/n.md" <<'EOF'
---
title: "N"
source: "owner"
type: notes
ingested: 2026-01-01
authors: [owner]
source_date: 2026-01-01
---

# N
The team had 1,250 users in 2025.
Latency fell by 12.5% after the change.
They said "the pipeline runs every night on schedule" in the review.
A second fact: 4400 more.
Other: 2026-03-04 ABC-1234 ADR-0006 10:45:30 v1.20.3 2027 3m20s 1h05m
EOF
# a bare \r ends a line for str.splitlines() but not for a \n-only count:
# \n numbering 1 "Old\r777", 2 "New 888"; splitlines() numbering 1 "Old", 2 "777", 3 "New 888"
printf 'Old\r777\nNew 888\n' > "$l/raw/notes/cr.md"
lart() {  # lart <name> <body lines...>: an article citing n.md and cr.md
  f="$l/wiki/concepts/$1.md"; shift
  printf -- '---\ntitle: "L"\nsources: [raw/notes/n.md, raw/notes/cr.md]\n---\n\n# L\n\n' > "$f"
  for b in "$@"; do printf '%s\n' "$b" >> "$f"; done
  printf '\n## Sources\n\n- [n](../../raw/notes/n.md)\n- [cr](../../raw/notes/cr.md)\n' >> "$f"
}
lart good \
  'Users reached 1,250 in 2025 (raw/notes/n.md:11).' \
  'Latency fell by 12.5% (`raw/notes/n.md:12`), from the article folder too (../../raw/notes/n.md:12).' \
  'The review said "the pipeline runs every night on schedule" (raw/notes/n.md:13).' \
  'Jointly: 1,250 users and 4400 more (raw/notes/n.md:11, raw/notes/n.md:14); also (raw/notes/n.md:11) and (raw/notes/n.md:14).' \
  'A range: 1,250 and 4400 (raw/notes/n.md:11-14).' \
  'Not figures: 2026-03-04, ABC-1234, ADR-0006, 10:45:30, v1.20.3, 2027, 3m20s, 1h05m (raw/notes/n.md:12).' \
  'Either numbering: 777 (raw/notes/cr.md:1), 777 (raw/notes/cr.md:2), 888 (raw/notes/cr.md:3).'
ok "lines: grounded citations pass --strict" "$here/check_evidence.py" --no-coverage --strict "$l"
silent "lines: no finding on grounded citations" "line-cite\|-on-line"
says "lines: the article is counted" "1 articles, 0 errors, 0 warnings"
lart bad 'Gone (raw/notes/nope.md:3).'
no "lines: a missing file is an error" "$here/check_evidence.py" --no-coverage "$l"
says "lines: missing file" "error line-cite-missing: raw/notes/nope.md:3"
lart bad 'Local (raw/notes/x.local.md:3).'
ok "lines: an absent local export is a warning" "$here/check_evidence.py" --no-coverage --strict "$l"
says "lines: absent local export" "warn line-cite-missing-local: raw/notes/x.local.md:3"
for c in n.md:99 n.md:11-99 n.md:14-11 n.md:0 cr.md:4; do
  lart bad "Past ($(printf 'raw/notes/%s' "$c"))."
  no "lines: $c is an error" "$here/check_evidence.py" --no-coverage "$l"
  says "lines: $c past the end" "error line-cite-past-end: raw/notes/$c"
done
silent "lines: a bad citation is not also grounded" "on-line"
lart bad \
  'Thousands 1,250 (raw/notes/n.md:12).' \
  'Decimal and percentage 12.5% (raw/notes/n.md:11).' \
  'Three digits 4400 (raw/notes/n.md:11).' \
  'A quote "the pipeline runs every night on schedule" (raw/notes/n.md:12).' \
  'Separate runs: 1,250 (raw/notes/n.md:11) and then 888 (raw/notes/n.md:11).' \
  'A range that misses it: 4400 (raw/notes/n.md:11-13).'
ok "lines: ungrounded text is a warning, also under --strict" "$here/check_evidence.py" --no-coverage --strict "$l"
says "lines: thousands" "warn figure-not-on-line: 1,250 (raw/notes/n.md:12)"
says "lines: percentage" "warn figure-not-on-line: 12.5% (raw/notes/n.md:11)"
says "lines: three digits" "warn figure-not-on-line: 4400 (raw/notes/n.md:11)"
says "lines: quote" "warn quote-not-on-line: the pipeline runs every night on schedule (raw/notes/n.md:12)"
says "lines: only adjacent citations ground jointly" "warn figure-not-on-line: 888 (raw/notes/n.md:11)"
says "lines: a range" "warn figure-not-on-line: 4400 (raw/notes/n.md:11-13)"
says "lines: six warnings" "2 articles, 0 errors, 6 warnings"
rm "$l/wiki/concepts/bad.md"; lart plain 'No line citations: 1,250 users and "the pipeline runs every night on schedule".'
ok "lines: an article without line citations is checked per file" "$here/check_evidence.py" --no-coverage --strict "$l"
silent "lines: no line findings without line citations" "line-cite\|-on-line"

# --- step 6b: --fix-lines and --locate ---
x="$t/fixlines"
mkdir -p "$x/raw/notes" "$x/wiki/concepts"
cp "$l/raw/notes/n.md" "$x/raw/notes/n.md"
printf -- '---\ntitle: "O"\nsource: "owner"\n---\n\nOther note: 9999 here.\n' > "$x/raw/notes/o.md"
fx="$x/wiki/concepts/fix.md"
{ printf -- '---\ntitle: "F"\nsources: [raw/notes/n.md, raw/notes/o.md]\n---\n\n# F\n\n'
  printf '%s\n' 'Users 1,250 (raw/notes/n.md:11).' \
    'Quote "the pipeline runs every night on schedule" (raw/notes/n.md:13).' \
    'Range 4400 (raw/notes/n.md:13-14).' \
    'Joint 1,250 and 12.5% (raw/notes/n.md:11; raw/notes/n.md:12).' \
    'Missing 9999 (raw/notes/n.md:12).' '' '## Sources' '' '- [n](../../raw/notes/n.md)' '- [o](../../raw/notes/o.md)'; } > "$fx"
ok "fix: before the shift" "$here/check_evidence.py" --no-coverage --strict "$x"
says "fix: only the missing figure warns" "1 articles, 0 errors, 1 warnings"
# two lines inserted above "# N" shift every cited line by 2
"$PY" -I -c 'import sys; p=sys.argv[1]; s=open(p, newline="").read().split("\n"); s[9:9]=["Inserted one.", "Inserted two."]; open(p, "w", newline="").write("\n".join(s))' "$x/raw/notes/n.md"
sum0=$(cksum < "$fx")
ok "fix: warnings without --fix-lines" "$here/check_evidence.py" --no-coverage --strict "$x"
says "fix: shifted citation warns" "warn figure-not-on-line: 1,250 (raw/notes/n.md:11)"
[ "$(cksum < "$fx")" = "$sum0" ] || { echo "FAIL: the article changed without --fix-lines"; fail=1; }
ok "fix: --fix-lines" "$here/check_evidence.py" --no-coverage --strict --fix-lines "$x"
says "fix: figure moved" ": fixed line-cite: raw/notes/n.md:11 -> raw/notes/n.md:13"
says "fix: quote moved" ": fixed line-cite: raw/notes/n.md:13 -> raw/notes/n.md:15"
says "fix: range reported" "not-fixed line-cite: raw/notes/n.md:13-14 (a range)"
says "fix: run reported" "not-fixed line-cite: raw/notes/n.md:11, raw/notes/n.md:12 (a run of 2 citations)"
says "fix: no line reported" "not-fixed line-cite: raw/notes/n.md:12 (no line of the file holds"
silent "fix: the moved warnings are gone" "warn figure-not-on-line: 1,250 (raw/notes/n.md:11)$\|quote-not-on-line"
has "fix: figure citation rewritten" "$fx" "^Users 1,250 (raw/notes/n.md:13)\.$"
has "fix: quote citation rewritten" "$fx" "schedule\" (raw/notes/n.md:15)\.$"
has "fix: range untouched" "$fx" "^Range 4400 (raw/notes/n.md:13-14)\.$"
has "fix: run untouched" "$fx" "^Joint 1,250 and 12.5% (raw/notes/n.md:11; raw/notes/n.md:12)\.$"
has "fix: no-line citation untouched" "$fx" "^Missing 9999 (raw/notes/n.md:12)\.$"
sum1=$(cksum < "$fx")
ok "fix: second --fix-lines" "$here/check_evidence.py" --no-coverage --strict --fix-lines "$x"
silent "fix: nothing more to move" ": fixed line-cite"
[ "$(cksum < "$fx")" = "$sum1" ] || { echo "FAIL: the second --fix-lines changed the article"; fail=1; }
ok "locate: --locate" "$here/check_evidence.py" --no-coverage --strict --locate "$x"
says "locate: the range figure" "found at: raw/notes/n.md:16$"
says "locate: in another source" "found at: raw/notes/o.md:6$"
run "$here/check_evidence.py" --no-coverage --strict "$x"
silent "locate: off by default" "found at:"

# --- step 7: export folder and leak check --------------------------------------
x7="$t/exp-root"; mkdir -p "$x7/raw/notes" "$x7/raw/articles" "$x7/raw/data" "$x7/wiki/concepts" "$x7/output"
printf '# Index\n' > "$x7/_index.md"; cp "$x7/_index.md" "$x7/wiki/_index.md"
HP="/Users/someone"
cat > "$x7/raw/notes/a.md" <<EOF
---
title: "A"
sensitivity: internal
---

Kept in $HP/work/file.txt on testbox-77.local and TESTBOX-77.
Home $HP, shared /Users/Shared/x, other /home/bob and C:\\Users\\Bob\\d.
EOF
printf -- '---\ntitle: "B"\n---\n\nNo level.\n' > "$x7/raw/notes/b.md"
printf -- '---\ntitle: "C"\nsensitivity: confidential\n---\n\nStrict.\n' > "$x7/wiki/concepts/c.md"
printf -- '---\ntitle: "D"\nsensitivity: internal\n---\n\nCorporate copy.\n' > "$x7/raw/articles/d.local.md"
printf 'a,b\n1,2\n' > "$x7/raw/data/t.csv"
printf '\211PNG\r\n\032\n\000\000' > "$x7/output/img.png"
nm="$t/names.txt"; printf 'acme ?corp\n' > "$nm"
# ex EXPECTED NAME ARGS...: run the export of $x7 and compare the exit code
ex() { want=$1; name=$2; shift 2
  if run "$here/fair_export.py" "$x7" --names "$nm" --host testbox-77 "$@"; then got=0; else got=$?; fi
  [ "$got" = "$want" ] || { echo "FAIL (exit $got, wanted $want): $name"; cat "$t/out"; fail=1; }; }
sum7=$(cksum < "$x7/raw/notes/a.md")

e="$t/e1"
ex 0 "export: a clean root" --to "$e"
has "export: home path neutralised" "$e/raw/notes/a.md" "in ~/work/file.txt on"
has "export: bare and other home paths" "$e/raw/notes/a.md" "^Home ~, shared /Users/Shared/x, other ~ and ~\\\\d\.$"
has "export: machine names neutralised" "$e/raw/notes/a.md" "on <host> and <host>\.$"
[ "$(cksum < "$x7/raw/notes/a.md")" = "$sum7" ] || { echo "FAIL: export changed the source"; fail=1; }
for f in raw/notes/b.md wiki/concepts/c.md raw/articles/d.local.md wiki/_index.md raw/data/t.csv output/img.png; do
  [ ! -e "$e/$f" ] || { echo "FAIL: export: $f should be left out"; fail=1; }
done
[ -f "$e/.export-marker" ] || { echo "FAIL: export: no .export-marker"; fail=1; }
has "export: report written" "$e/leak_report.md" "^- files blocked: 0$"
has "export: unverified counted" "$e/leak_report.md" "| skipped: unverified (no sensitivity) | 1 |"
has "export: local counted" "$e/leak_report.md" "| skipped: local export | 1 |"
has "export: level counted" "$e/leak_report.md" "| skipped: level above the audience | 1 |"
has "export: neutralising counted" "$e/leak_report.md" "| machine-name | 2 |"

ex 0 "export: --include-unverified" --to "$e" --include-unverified
[ -f "$e/raw/notes/b.md" ] && [ -f "$e/raw/data/t.csv" ] || { echo "FAIL: --include-unverified left files out"; fail=1; }
[ ! -e "$e/output/img.png" ] || { echo "FAIL: a binary file was exported"; fail=1; }
ex 0 "export: --audience confidential" --to "$e" --audience confidential
[ -f "$e/wiki/concepts/c.md" ] && [ -f "$e/raw/notes/b.md" ] || { echo "FAIL: confidential audience left files out"; fail=1; }
[ ! -e "$e/raw/data/t.csv" ] || { echo "FAIL: the previous export was not wiped"; fail=1; }

# a planted secret blocks its file; the value never reaches the report
AK7="AKIA"; { printf -- '---\ntitle: "S"\nsensitivity: internal\n---\n\n'; echo "key ${AK7}IOSFODNN7EXAMPLE here"; } > "$x7/raw/notes/s.md"
ex 1 "planted key: export exits 1" --to "$e"
says "planted key: blocked file named" "blocked: raw/notes/s.md"
[ ! -e "$e/raw/notes/s.md" ] && [ -f "$e/raw/notes/a.md" ] || { echo "FAIL: planted key: wrong files written"; fail=1; }
has "planted key: counted" "$e/leak_report.md" "| secret aws-key | 1 |"
has "planted key: example as length" "$e/leak_report.md" "^- raw/notes/s.md:6 aws-key <20 chars>$"
if grep -q "IOSFODNN7" "$e/leak_report.md"; then echo "FAIL: secret value in the report"; fail=1; fi
rm "$x7/raw/notes/s.md"

# a planted private name, in the text and in a path
printf -- '---\ntitle: "N"\nsensitivity: internal\n---\n\nWork for Acme Corp.\n' > "$x7/wiki/concepts/n.md"
printf -- '---\ntitle: "P"\nsensitivity: internal\n---\n\nPlain.\n' > "$x7/raw/notes/acmecorp-plan.md"
ex 1 "name: export exits 1" --to "$e"
says "name: text blocked" "blocked: wiki/concepts/n.md"
says "name: path blocked, masked" "blocked: raw/notes/<8 chars>-plan.md"
has "name: example as length" "$e/leak_report.md" "^- wiki/concepts/n.md:6 private-name <9 chars>$"
if grep -qi "acme" "$e/leak_report.md"; then echo "FAIL: private name in the report"; fail=1; fi
[ ! -e "$e/wiki/concepts/n.md" ] || { echo "FAIL: blocked file written"; fail=1; }
rm "$x7/wiki/concepts/n.md" "$x7/raw/notes/acmecorp-plan.md"

# an overlay replaces a file whatever its level, and is checked too
ov="$t/overlay"; mkdir -p "$ov/wiki/concepts"
printf -- '---\ntitle: "C"\n---\n\nPublic version, see %s/x.\n' "$HP" > "$ov/wiki/concepts/c.md"
ex 0 "overlay: export" --to "$e" --overlay "$ov"
has "overlay: copied and neutralised" "$e/wiki/concepts/c.md" "^Public version, see ~/x\.$"
printf 'Acme Corp\n' > "$ov/extra.md"
ex 1 "overlay: a name in an overlay file blocks" --to "$e" --overlay "$ov"
rm "$ov/extra.md"

# --check-only writes nothing; refusals
ex 0 "check-only: a clean root" --check-only
says "check-only: report printed" "^# Leak report$"
says "check-only: nothing written" "^- files written: 0$"
mkdir -p "$t/busy"; echo keep > "$t/busy/own.txt"
ex 2 "refuse: a folder without the marker" --to "$t/busy"
says "refuse: reason" "refusing to wipe it"
has "refuse: folder untouched" "$t/busy/own.txt" "^keep$"
ex 2 "refuse: a folder inside the root" --to "$x7/out"
says "refuse: inside" "overlaps the source root"
ex 2 "refuse: a folder holding the root" --to "$t"
ex 2 "refuse: no --to and no --check-only"

# --- step 8: cites and links.csv ---------------------------------------------------
c8="$t/cites"; mkdir -p "$c8/raw/notes" "$c8/raw/data" "$c8/wiki/concepts" "$c8/output"
for n in one two three; do
  printf -- '---\ntitle: "%s"\nid: "notes:%s"\nderived_by: "human"\n---\n\nLine of %s.\n' "$n" "$n" "$n" > "$c8/raw/notes/$n.md"
done
printf 'a,b\n' > "$c8/raw/data/t.csv"
cat > "$c8/wiki/concepts/k.md" <<'EOF'
---
title: "K"
id: "wiki:k"
sources:
  - raw/notes/one.md
  - raw/data/t.csv
  - raw/notes/ghost.md
---

# K

One fact (raw/notes/one.md:6), another (../../raw/notes/two.md:6) and again (raw/notes/two.md:6).

```
raw/notes/three.md:6 is an example in a fence
```
EOF
printf -- '---\ntitle: "O"\nid: "out:o"\nsources: [raw/notes/three.md, wiki/concepts/k.md]\n---\n\nSee raw/notes/three.md:6.\n' > "$c8/output/o.md"
lk="$c8/.audit/fair/links.csv"
ok "cites: --dry-run" "$here/fair_stamp.py" --dry-run "$c8"
says "cites: dry run names the change" "would stamp wiki/concepts/k.md: derived_by=model, cites=2"
says "cites: unresolved named" "cites unresolved: wiki/concepts/k.md: raw/notes/ghost.md"
[ ! -e "$lk" ] || { echo "FAIL: cites: --dry-run wrote links.csv"; fail=1; }
ok "cites: stamp" "$here/fair_stamp.py" "$c8"
says "cites: summary" "links.csv written; cites updated in 2, links 4, unresolved 1$"
has "cites: sorted ids from sources and line citations, fence and csv left out" "$c8/wiki/concepts/k.md" '^cites: \["notes:one", "notes:two"\]$'
has "cites: an output cites raw and wiki files" "$c8/output/o.md" '^cites: \["notes:three", "wiki:k"\]$'
printf 'from_id,type,to_id\nout:o,cites,notes:three\nout:o,cites,wiki:k\nwiki:k,cites,notes:one\nwiki:k,cites,notes:two\n' > "$t/links.want"
cmp -s "$lk" "$t/links.want" || { echo "FAIL: links.csv does not match the citations"; cat "$lk"; fail=1; }
grep -q '^cites' "$c8/raw/notes/one.md" && { echo "FAIL: a raw file got cites"; fail=1; }
once8=$(tree "$c8")
ok "cites: second stamp" "$here/fair_stamp.py" "$c8"
says "cites: second stamp changes nothing" "links.csv unchanged; cites updated in 0"
[ "$(tree "$c8")" = "$once8" ] || { echo "FAIL: cites: a second stamp changed files"; fail=1; }
run "$here/check_evidence.py" --no-coverage "$c8" || true
says "cites: check_evidence reads a stamped article" "check_evidence: 1 articles, 1 errors"
silent "cites: no finding from the cites line" "notes:one"
# a new source updates cites and links.csv; --check sees the stale state first
sed -i.bak 's|^  - raw/notes/ghost.md$|  - raw/notes/three.md|' "$c8/wiki/concepts/k.md"; rm "$c8/wiki/concepts/k.md.bak"
no "cites: --check sees a stale cites" "$here/fair_stamp.py" --check "$c8"
ok "cites: restamp" "$here/fair_stamp.py" "$c8"
has "cites: follows sources" "$c8/wiki/concepts/k.md" '^cites: \["notes:one", "notes:three", "notes:two"\]$'
has "cites: links.csv follows" "$lk" '^wiki:k,cites,notes:three$'
[ "$(grep -c '^cites' "$c8/wiki/concepts/k.md")" = 1 ] || { echo "FAIL: cites written twice"; fail=1; }
# a block list written by hand is replaced; no sources and no citations removes the field
printf -- '---\ntitle: "E"\nid: "wiki:e"\ncites:\n  - notes:one\nupdated: 2026-01-01\n---\n\nNothing cited.\n' > "$c8/wiki/concepts/e.md"
ok "cites: stamp an article with a stale block list" "$here/fair_stamp.py" "$c8"
grep -q '^cites\|^  - notes:one' "$c8/wiki/concepts/e.md" && { echo "FAIL: an empty cites stays"; cat "$c8/wiki/concepts/e.md"; fail=1; }
has "cites: other fields kept" "$c8/wiki/concepts/e.md" '^updated: 2026-01-01$'
# a moved source resolves through the git history of ids.csv
G() { git -C "$c8" -c user.name=test -c user.email=test@example.invalid "$@" > /dev/null 2>&1; }
G init -q && G add -A && G commit -qm init
mkdir -p "$c8/raw/notes/old"; G mv raw/notes/one.md raw/notes/old/one.md
ok "cites: stamp after a move" "$here/fair_stamp.py" "$c8"
says "cites: the move is printed" "moved: raw/notes/one.md -> raw/notes/old/one.md"
says "cites: a moved source is resolved" "unresolved 0$"
has "cites: the moved source keeps its id in cites" "$c8/wiki/concepts/k.md" '^cites: \["notes:one", "notes:three", "notes:two"\]$'

# --- step 9: product card, TERMS.md, DATA_PRODUCT.md, CITATION.cff, CSV copies -------
x9="$t/prod-root"; mkdir -p "$x9/raw/notes" "$x9/raw/articles" "$x9/wiki/concepts"
printf -- '---\ntitle: "P"\nsensitivity: internal\nupdated: 2026-02-03\n---\n\nLine.\n' > "$x9/raw/notes/p.md"
printf -- '---\ntitle: "Q"\nsensitivity: confidential\n---\n\nStrict.\n' > "$x9/raw/notes/q.md"
printf -- '---\ntitle: "L"\nsource: "confluence:SP/pageId=9"\nsensitivity: internal\n---\n\nCorporate.\n' > "$x9/raw/articles/l.local.md"
printf -- '---\ntitle: "A"\nsensitivity: internal\nlicense: CC0-1.0\nsources:\n  - raw/notes/p.md\n  - raw/notes/q.md\n  - raw/articles/l.local.md\n---\n\nFrom p.\n' > "$x9/wiki/concepts/a.md"
ok "product: stamp the root" "$here/fair_stamp.py" --derived-by 'raw/*=human' "$x9"
printf 'id,last_path,source,removed,reason\nnotes:gone,raw/notes/gone.md,,2026-01-01,no longer in the wiki\n' > "$x9/.audit/fair/tombstones.csv"
x9ex() { want=$1; name=$2; shift 2
  if run "$here/fair_export.py" "$x9" --names "$nm" "$@"; then got=0; else got=$?; fi
  [ "$got" = "$want" ] || { echo "FAIL (exit $got, wanted $want): $name"; cat "$t/out"; fail=1; }; }
e9="$t/e9"
x9ex 0 "product: export without a card" --to "$e9"
says "product: no card warns" "no .audit/fair/product.json"
has "product: no card gives TBD" "$e9/DATA_PRODUCT.md" "^| Licence | TBD |$"
ok "product: --init-product" "$here/fair_export.py" "$x9" --init-product
has "product: template written" "$x9/.audit/fair/product.json" '"terms_status": "draft"'
echo '{"title": "kept"}' > "$x9/.audit/fair/product.json"
ok "product: --init-product keeps a card" "$here/fair_export.py" "$x9" --init-product
has "product: card untouched" "$x9/.audit/fair/product.json" '"kept"'
echo '{not json' > "$x9/.audit/fair/product.json"
x9ex 2 "product: a bad card is refused" --to "$e9"
cat > "$x9/.audit/fair/product.json" <<'EOF'
{"id": "urn:exorg:kb:demo", "title": "Demo knowledge base", "description": "A test product.",
 "audience": "Staff of the test org", "license": "CC-BY-4.0", "language": "en",
 "owner": "Test Owner", "contact_point": "owner@example.invalid", "authors": ["Test Owner", "Second Author"],
 "version": "0.1", "keywords": ["test"], "terms_status": "draft"}
EOF
x9ex 0 "product: export with a card" --to "$e9"
for f in TERMS.md DATA_PRODUCT.md CITATION.cff ids.csv links.csv; do
  [ -f "$e9/$f" ] || { echo "FAIL: product: $f missing"; fail=1; }; done
[ ! -e "$e9/tombstones.csv" ] || { echo "FAIL: product: tombstones.csv copied"; fail=1; }
has "terms: DRAFT" "$e9/TERMS.md" "^# Terms of use (DRAFT)$"
has "terms: access level of the org" "$e9/TERMS.md" "Access level: \`exorg-internal\`"
has "data product: title" "$e9/DATA_PRODUCT.md" "^# Demo knowledge base$"
has "data product: counts" "$e9/DATA_PRODUCT.md" "^| all | 2 |$"
has "data product: collection" "$e9/DATA_PRODUCT.md" "^| raw/notes | 1 |$"
has "data product: last modified from the files" "$e9/DATA_PRODUCT.md" "^| Last modified | 2026-02-03 |$"
has "data product: own licence counted" "$e9/DATA_PRODUCT.md" "1 file(s) state their own licence"
has "data product: evidence summary" "$e9/DATA_PRODUCT.md" "error(s), .* warning(s)"
has "data product: left-out local copies counted by kind" "$e9/DATA_PRODUCT.md" '^- 1 source file(s) are local copies kept on the owner.s machine (.\*\.local\.md.: 1 Confluence page)'
has "citation: version" "$e9/CITATION.cff" '^cff-version: 1.2.0$'
has "citation: authors" "$e9/CITATION.cff" '^  - name: "Second Author"$'
has "citation: licence" "$e9/CITATION.cff" '^license: "CC-BY-4.0"$'
has "citation: product id" "$e9/CITATION.cff" '^    value: "urn:exorg:kb:demo"$'
[ "$(wc -l < "$e9/ids.csv")" -eq 3 ] || { echo "FAIL: ids.csv copy should hold a header and 2 rows"; cat "$e9/ids.csv"; fail=1; }
grep -q 'q.md\|l.local.md' "$e9/ids.csv" && { echo "FAIL: ids.csv copy names a left-out file"; fail=1; }
[ "$(wc -l < "$e9/links.csv")" -eq 2 ] || { echo "FAIL: links.csv copy should hold a header and 1 row"; cat "$e9/links.csv"; fail=1; }
if command -v cffconvert > /dev/null 2>&1; then
  cffconvert --validate -i "$e9/CITATION.cff" > "$t/out" 2>&1 || { echo "FAIL: CITATION.cff schema"; cat "$t/out"; fail=1; }
else echo "skip: cffconvert not installed (CITATION.cff schema not checked)"; fi
# confirmed terms; an overlay replaces a consumer file; a name in the card blocks the file
sed -i.bak 's/"terms_status": "draft"/"terms_status": "confirmed"/' "$x9/.audit/fair/product.json"
x9ex 0 "terms: confirmed" --to "$e9"
silent_f() { if grep -q -- "$3" "$2"; then echo "FAIL ('$3' in $2): $1"; fail=1; fi; }
silent_f "terms: no DRAFT once confirmed" "$e9/TERMS.md" "DRAFT"
ov9="$t/ov9"; mkdir -p "$ov9"; printf '# Our own terms\n' > "$ov9/TERMS.md"
x9ex 0 "overlay: own TERMS.md" --to "$e9" --overlay "$ov9"
has "overlay: TERMS.md from the overlay" "$e9/TERMS.md" "^# Our own terms$"
has "overlay: counted" "$e9/leak_report.md" "consumer files from the overlay | 1"
sed -i.bak 's/"Demo knowledge base"/"Demo for Acme Corp"/' "$x9/.audit/fair/product.json"
x9ex 1 "product: a private name in the card blocks the generated files" --to "$e9"
says "product: the blocked file is named" "blocked: CITATION.cff"
mv "$x9/.audit/fair/product.json.bak" "$x9/.audit/fair/product.json"

# --- step 10: catalog.jsonld ---------------------------------------------------------
x9ex 0 "catalog: export" --to "$e9"
cat > "$t/cat.py" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
assert d["@type"] == "dcat:Dataset" and d["@id"] == "urn:exorg:kb:demo", d.get("@id")
for k in ("dct:title", "dct:description", "dct:audience", "dct:license", "dct:accessRights", "dct:modified",
          "dct:language", "dct:publisher", "dcat:contactPoint", "prov:wasGeneratedBy", "dcat:distribution"):
    assert k in d, k
g = d["prov:wasGeneratedBy"]
for k in ("prov:used", "prov:wasAssociatedWith", "prov:endedAtTime"):
    assert k in g, k
assert d["dct:license"] == {"@id": "https://spdx.org/licenses/CC-BY-4.0"}, d["dct:license"]
assert d["dct:accessRights"] == "exorg-internal"
assert d["dct:modified"]["@value"] == "2026-02-03"
assert d["dcat:contactPoint"]["vcard:hasEmail"] == {"@id": "mailto:owner@example.invalid"}
parts = {c["dct:title"]: c for c in d["dct:hasPart"]}
assert set(parts) == {"raw/notes", "wiki/concepts"}, set(parts)
assert all(c["@type"] == "dcat:Dataset" and c["void:entities"] == 1 for c in parts.values())
assert d["void:entities"] == 2 and "dcat:recordCount" not in json.dumps(d)
try:
    from pyld import jsonld
except ImportError:
    print("skip: pyld not installed (JSON-LD expansion not checked)")
else:
    assert jsonld.expand(d), "empty expansion"
print("catalog ok")
EOF
ok "catalog: parses and holds the DCAT 3 fields" "$t/cat.py" "$e9/catalog.jsonld"
says "catalog: checked" "catalog ok"
grep -q '^skip' "$t/out" && grep '^skip' "$t/out"
has "catalog: listed in the distribution" "$e9/catalog.jsonld" '"dcat:mediaType": "text/markdown"'

# catalog_index keeps FAIR stamp lines of a page on rebuild
cat > "$t/keep.py" <<'PY'
import sys; sys.path.insert(0, sys.argv[1])
from catalog_index import keep_stamp
old = '---\ntitle: "A"\nsensitivity: internal\nid: "wiki:1"\nderived_by: "model"\ncites: ["n:1"]\n---\nold\n'
new = '---\ntitle: "A"\nsensitivity: internal\n---\nnew\n'
out = keep_stamp(old, new)
assert out == '---\ntitle: "A"\nsensitivity: internal\nid: "wiki:1"\nderived_by: "model"\ncites: ["n:1"]\n---\nnew\n', out
assert keep_stamp("no front", new) == new
print("keep ok")
PY
ok "catalog_index: keeps id, derived_by, cites" "$t/keep.py" "$(cd "$(dirname "$0")" && pwd)"
says "catalog_index: keep checked" "keep ok"

# check_evidence: a decimal comma is not a thousands mark
cat > "$t/num.py" <<'PY'
import sys; sys.path.insert(0, sys.argv[1])
from check_evidence import norm_numbers, num_in
def found(token, source):
    return num_in(norm_numbers(source), token)
for token, source in [("0,061", "p = 0.061"), ("0.061", "p = 0,061"), ("0,061", "p = 0,061."),
                      ("1234,567", "v 1234.567"), ("1,419", "n 1419"), ("1,419", "n 1,419"),
                      ("1,419", "n 1 419"), ("1419", "n 1,419"), ("10,000", "n 10000"),
                      ("1,000,500", "n 1000500"), ("24709818", "id,24709818,x")]:
    assert found(token, source), (token, source)
for token, source in [("0,061", "n 61"), ("0,061", "n 0061"), ("1,419", "n 1.42"),
                      ("1234,567", "n 1234567"), ("12345678", "id,12345,678,x")]:
    assert not found(token, source), (token, source)
from check_evidence import NUM
for text, tokens in [("p = 0,0136.", ["0,0136"]), ("$0,0001988", ["0,0001988"]), ("n 1,4190", ["1,4190"]),
                     ("n 1,419 and 1,000,500", ["1,419", "1,000,500"])]:
    assert NUM.findall(text) == tokens, (text, NUM.findall(text))
print("numbers ok")
PY
ok "check_evidence: decimal comma and thousands" "$t/num.py" "$(cd "$(dirname "$0")" && pwd)"
says "check_evidence: numbers checked" "numbers ok"

# a repository folder called wiki/ above a root does not make the folder above it a root
n="$t/projects/wiki/repo/root"; mkdir -p "$n/raw/notes"
printf '# Index\n' > "$n/_index.md"
printf -- '---\ntitle: "Config"\n---\n' > "$n/config.md"; cp "$n/config.md" "$n/log.md"
cp "$n/config.md" "$t/projects/wiki/repo/README.md"
ok "root below a folder called wiki" "$here/raw_check.py" --wiki "$t/projects/wiki/repo"
silent "files outside raw/, wiki/, output/ are not counted" "fair-not-stamped"

# an unmarked root that has raw/ is still found from its wiki/ folder
mkdir -p "$t/bare/raw" "$t/bare/wiki"
cat > "$t/root.py" <<'PY'
import sys; sys.path.insert(0, sys.argv[1])
from pathlib import Path
from fair_schema import root_of
bare = Path(sys.argv[2]).resolve()
assert root_of(bare / "wiki" / "a.md") == bare
print("root ok")
PY
ok "root_of: unmarked root with raw/" "$t/root.py" "$here" "$t/bare"
says "root_of: the bare root is found" "root ok"

[ "$fail" = 0 ] && echo "test_fair: all passed" || { echo "test_fair: failures above"; exit 1; }
