"""Consumer files of a FAIR export: TERMS.md, DATA_PRODUCT.md, CITATION.cff, catalog.jsonld, CSV copies.

Not a command: fair_export.py calls it. Design: docs/fair-layer.md, steps 9 and 10.

The product card is <root>/.audit/fair/product.json (fair_export.py --init-product writes a
template). Every field is optional; a missing one reads as TBD:
  id            urn:<org>:<program>:<repo> (the org also names the internal access level)
  title, description, audience (who may read the export, in words)
  license       an SPDX id, or TBD; CITATION.cff carries it only when it is not TBD
  language      a language code (default en)
  owner, contact_point, authors (a list of names), version, keywords (a list)
  terms_status  draft (default) or confirmed: TERMS.md says DRAFT until the owner confirms
license and language are product-level: they are not stamped into every file, because a
line added to a raw file's frontmatter would shift every line citation of it. A file that
states its own `license:` or `language:` keeps it; DATA_PRODUCT.md counts those files.
The card holds no secrets and no names beyond what the owner puts in it.
"""
from __future__ import annotations

import csv
import io
import json
import re
from collections import Counter
from pathlib import Path

import fair_schema as fs

PRODUCT_JSON = Path(".audit/fair/product.json")
TBD = "TBD"
FIELDS = ("id", "title", "description", "audience", "license", "language", "owner",
          "contact_point", "authors", "version", "keywords", "terms_status")
TEMPLATE = {
    "id": "urn:<org>:<program>:<repo>",
    "title": TBD,
    "description": TBD,
    "audience": TBD,
    "license": TBD,
    "language": "en",
    "owner": TBD,
    "contact_point": TBD,
    "authors": [],
    "version": "",
    "keywords": [],
    "terms_status": "draft",
}
CONSUMER = ("TERMS.md", "DATA_PRODUCT.md", "CITATION.cff", "catalog.jsonld", "ids.csv", "links.csv")


class ProductError(ValueError):
    pass


def load(root: Path) -> tuple[dict, list[str]]:
    """The product card with defaults filled in, and warnings."""
    p = root / PRODUCT_JSON
    warn = []
    raw: dict = {}
    if p.is_file():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            raise ProductError(f"{PRODUCT_JSON}: not JSON ({e})")
        if not isinstance(raw, dict):
            raise ProductError(f"{PRODUCT_JSON}: want a JSON object")
        unknown = sorted(set(raw) - set(FIELDS))
        if unknown:
            warn.append(f"{PRODUCT_JSON}: unknown field(s) ignored: {', '.join(unknown)}")
    else:
        warn.append(f"no {PRODUCT_JSON}: product fields read as {TBD} (fair_export.py --init-product writes a template)")
    card = {}
    for k in FIELDS:
        v = raw.get(k, TEMPLATE[k])
        if k in ("authors", "keywords"):
            v = [str(x) for x in v] if isinstance(v, list) else ([str(v)] if v else [])
        else:
            v = str(v).strip() if v is not None else ""
        card[k] = v
    for k in ("title", "description", "audience", "license", "owner", "contact_point"):
        card[k] = card[k] or TBD
    card["language"] = card["language"] or "en"
    if not card["id"] or "<" in card["id"]:
        card["id"] = "urn:org:wiki:" + re.sub(r"[^a-z0-9]+", "-", card["title"].lower()).strip("-")
        if card["title"] == TBD:
            card["id"] = "urn:org:wiki:tbd"
        warn.append(f"product id not set: using {card['id']}")
    if card["terms_status"] not in ("draft", "confirmed"):
        warn.append(f"terms_status {card['terms_status']!r} is not draft or confirmed: TERMS.md stays DRAFT")
        card["terms_status"] = "draft"
    return card, warn


def org_of(card: dict) -> str:
    parts = card["id"].split(":")
    return parts[1] if len(parts) > 2 and parts[0] == "urn" and parts[1] else "org"


def access_rights(card: dict, audience: str) -> str:
    """docs/fair-layer.md: internal maps to <org>-internal, confidential to restricted."""
    return "restricted" if audience == "confidential" else f"{org_of(card)}-internal"


def collection(rel: str) -> str:
    """raw/<category>, wiki/<area>, output; a file directly under raw/ or wiki/ gives raw or wiki."""
    parts = rel.split("/")
    if parts[0] in ("raw", "wiki") and len(parts) > 2:
        return f"{parts[0]}/{parts[1]}"
    return parts[0]


def survey(files: dict, audience: str) -> dict:
    """Counts over the exported files (rel -> neutralised text) of the export root."""
    s = {"docs": 0, "tops": Counter(), "levels": Counter(), "collections": Counter(),
         "unverified": 0, "own_license": 0, "own_language": 0, "other_files": 0, "dates": []}
    for rel, text in files.items():
        if rel.split("/")[0] not in fs.SCOPE:
            continue
        if not rel.endswith(".md"):
            s["other_files"] += 1
            continue
        fm = fs.read(text)
        s["docs"] += 1
        s["tops"][rel.split("/")[0]] += 1
        s["collections"][collection(rel)] += 1
        s["levels"][fs.level(fm.get("sensitivity"))] += 1
        if "sensitivity" not in fm:
            s["unverified"] += 1
        s["own_license"] += bool(fm.get("license"))
        s["own_language"] += bool(fm.get("language"))
        for k in ("updated", "source_date", "ingested"):
            v = fm.get(k, "")
            if re.match(r"^\d{4}-\d\d-\d\d$", v):
                s["dates"].append(v)
                break
    return s


def csv_copies(root: Path, exported: set[str]) -> dict:
    """ids.csv rows of exported files, links.csv rows whose both ends are exported. Tombstones
    are not copied: their last_path names files that were removed."""
    ids = [r for r in fs.read_rows(root / fs.IDS_CSV) if r.get("path") in exported]
    keep = {r["id"] for r in ids}
    links = []
    lp = root / fs.LINKS_CSV
    if lp.is_file():
        with lp.open(encoding="utf-8", newline="") as f:
            links = [r for r in csv.DictReader(f) if r.get("from_id") in keep and r.get("to_id") in keep]

    def text(rows, header):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
        return buf.getvalue()
    out = {}
    if (root / fs.IDS_CSV).is_file():
        out["ids.csv"] = text(ids, fs.IDS_HEADER)
    if lp.is_file():
        out["links.csv"] = text(links, fs.LINKS_HEADER)
    return out


def terms(card: dict, audience: str) -> str:
    draft = card["terms_status"] != "confirmed"
    head = ["# Terms of use" + (" (DRAFT)" if draft else ""), ""]
    if draft:
        head += ["> DRAFT: the owner has not confirmed these terms. Do not pass this export on "
                 "until they are confirmed (`terms_status: confirmed` in the product card).", ""]
    lic = card["license"]
    body = [
        f"- Product: {card['title']} (`{card['id']}`)",
        f"- Audience: {card['audience']}",
        f"- Access level: `{access_rights(card, audience)}`",
        f"- Licence: {lic if lic != TBD else 'TBD: no licence is granted until the owner names one'}",
        f"- Owner: {card['owner']}",
        f"- Contact point: {card['contact_point']}",
        "",
        "## Use",
        "",
        "1. Read and use this export only within the audience above.",
        "2. Do not pass it, or parts of it, to anyone outside that audience without the owner's consent.",
        "3. Cite it as `CITATION.cff` says; keep the file identifiers (`id:` in each file, `ids.csv`) "
        "when you quote a file, so the quote can be traced.",
        "4. Facts in `wiki/` articles trace to the `raw/` files they cite (`sources:`, `cites:`, "
        "`links.csv`). Check a fact in the cited raw file before relying on it.",
        "5. A file can be withdrawn in a later export. Use the latest export and drop files that "
        "are no longer in it.",
        "6. The export is provided as is, without warranty of completeness or accuracy.",
        "",
        "## Left out by design",
        "",
        "- copies of corporate systems (`*.local.md`), which stay with their system and its access control;",
        "- files above the audience's level, and files whose level was never decided unless the "
        "export was made with `--include-unverified`;",
        "- the record of removed files (it names them).",
    ]
    return "\n".join(head + body) + "\n"


LOCAL_SYSTEMS = (("confluence", "Confluence page"), ("jira", "Jira issue"),
                 ("sharepoint", "SharePoint file"), ("teams", "Teams chat or meeting"))


def local_kind(source) -> str:
    """What a left-out `*.local.md` copies, from its `source` field: a corporate system
    (Confluence, Jira, SharePoint, Teams), else the original's file type (`.pdf extract`), else `other`."""
    src = re.sub(r"\S+@\S+", "", str(source or "").strip().lower())  # "x@host.com" is no file type
    head = re.split(r"[\s(]", src, maxsplit=1)[0]
    for key, label in LOCAL_SYSTEMS:
        if head.startswith(key + ":") or key in head or src.startswith(key):
            return label
    ext = re.compile(r"\.([a-z][a-z0-9]{1,4})(?=[\s\"')]|$)")
    found = ext.findall(src.split(" (", 1)[0]) or ext.findall(src)  # "(1).md": past the bracket
    if found and not head.startswith(("http://", "https://")):
        return f".{found[-1]} extract"
    return "other"


def data_product(card: dict, audience: str, s: dict, export_date: str, kit: str,
                 evidence: str, include_unverified: bool, local_left_out=None) -> str:
    """`local_left_out`: kinds of the `*.local.md` files the export left out ({kind: count},
    kinds from `local_kind`); a bare int counts them without kinds."""
    modified = max(s["dates"]) if s["dates"] else export_date
    rows = [("Identifier", f"`{card['id']}`"), ("Title", card["title"]),
            ("Description", card["description"]), ("Audience", card["audience"]),
            ("Access level", f"`{access_rights(card, audience)}`"), ("Licence", card["license"]),
            ("Language", card["language"]), ("Owner", card["owner"]),
            ("Contact point", card["contact_point"]), ("Version", card["version"] or "-"),
            ("Last modified", modified), ("Exported", export_date),
            ("Made by", f"fair_export.py at kit commit {kit}"),
            ("Terms", "DRAFT" if card["terms_status"] != "confirmed" else "confirmed")]
    out = ["# " + card["title"], "", "| field | value |", "|---|---|"]
    out += [f"| {k} | {str(v).replace('|', '/')} |" for k, v in rows]
    out += ["", "## Contents", "", "| part | documents |", "|---|---|"]
    out += [f"| {t} | {s['tops'][t]} |" for t in fs.SCOPE if s["tops"][t]]
    out += [f"| all | {s['docs']} |", "", "| level | documents |", "|---|---|"]
    out += [f"| {lv} | {s['levels'][lv]} |" for lv in fs.LEVELS if s["levels"][lv]]
    if include_unverified:
        out += [f"| of these, level never decided (exported with --include-unverified) | {s['unverified']} |"]
    out += ["", "## Collections", "", "| collection | documents |", "|---|---|"]
    out += [f"| {c} | {n} |" for c, n in sorted(s["collections"].items())]
    if s["own_license"] or s["own_language"] or s["other_files"]:
        out += ["", "Exceptions: "
                f"{s['own_license']} file(s) state their own licence, {s['own_language']} their own "
                f"language; {s['other_files']} other text file(s) (not Markdown) carry no level."]
    if local_left_out:
        kinds = local_left_out if isinstance(local_left_out, dict) else {}
        total = sum(kinds.values()) if kinds else int(local_left_out)
        what = "; ".join(f"{n} {k}" for k, n in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0])))
        out += ["", "## Not in this export", "",
                f"- {total} source file(s) are local copies kept on the owner's machine "
                f"(`*.local.md`{': ' + what if what else ''}). They are not here; articles that cite "
                "them keep the path in `sources:`, and the file's `source` field in the wiki names "
                "the original, so anyone with access to it can read it there."]
    out += ["", "## Quality guarantees", "",
            "- Every Markdown file carries a stable `id`, kept when the file moves; `ids.csv` maps "
            "identifiers to paths.",
            "- Articles and outputs list what they cite: `sources:` and line citations "
            "(`raw/<path>.md:<N>`) in the text, identifiers in `cites:` and in `links.csv`.",
            "- `derived_by` says how each file was made (a converter, a model checked by "
            "`check_evidence.py`, the owner, a transcription).",
            "- Numbers, dates and quotes in articles were checked against the cited raw files "
            f"by `check_evidence.py`; on the source root at export time: {evidence}.",
            "- The export kept only files at or below the audience's level, replaced home paths "
            "and machine names, and blocked every file with a secret or a private name "
            "(`leak_report.md`).",
            "", "## How to use", "",
            "- Start from `wiki/` articles; follow `sources:` to the raw files for evidence.",
            "- Look up an identifier in `ids.csv`; follow `links.csv` for what cites what.",
            "- `catalog.jsonld` describes the export as a DCAT 3 dataset for a data catalogue.",
            "- Terms: `TERMS.md`. Citation: `CITATION.cff`."]
    return "\n".join(out) + "\n"


def citation(card: dict, export_date: str) -> str:
    q = lambda v: json.dumps(v, ensure_ascii=False)  # a JSON string is a YAML scalar
    out = ["cff-version: 1.2.0",
           f"message: {q('If you use this data product, please cite it as below.')}",
           "type: dataset",
           f"title: {q(card['title'])}"]
    if card["description"] != TBD:
        out.append(f"abstract: {q(card['description'])}")
    out.append("authors:")
    for a in card["authors"] or [card["owner"]]:
        out.append(f"  - name: {q(a)}")
    out += ["identifiers:", "  - type: other", f"    value: {q(card['id'])}",
            f"    description: {q('product identifier')}"]
    if card["license"] != TBD:
        out.append(f"license: {q(card['license'])}")
    if card["version"]:
        out.append(f"version: {q(card['version'])}")
    out.append(f"date-released: {q(export_date)}")
    if card["keywords"]:
        out.append("keywords:")
        out += [f"  - {q(k)}" for k in card["keywords"]]
    return "\n".join(out) + "\n"


CONTEXT = {
    "dcat": "http://www.w3.org/ns/dcat#",
    "dct": "http://purl.org/dc/terms/",
    "prov": "http://www.w3.org/ns/prov#",
    "void": "http://rdfs.org/ns/void#",
    "foaf": "http://xmlns.com/foaf/0.1/",
    "vcard": "http://www.w3.org/2006/vcard/ns#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}


def catalog(card: dict, audience: str, s: dict, export_date: str, ended_at: str, kit: str,
            root_commit: str) -> str:
    """One DCAT 3 dcat:Dataset for the export and one child dcat:Dataset per collection
    (raw/<category>, wiki/<area>, output), counted with void:entities."""
    pid = card["id"]
    lic = card["license"]
    contact = {"@type": "vcard:Kind", "vcard:fn": card["contact_point"]}
    if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", card["contact_point"]):
        contact["vcard:hasEmail"] = {"@id": "mailto:" + card["contact_point"]}
    node = {
        "@context": CONTEXT,
        "@id": pid,
        "@type": "dcat:Dataset",
        "dct:identifier": pid,
        "dct:title": card["title"],
        "dct:description": card["description"],
        "dct:audience": card["audience"],
        "dct:license": {"@id": f"https://spdx.org/licenses/{lic}"} if lic != TBD else TBD,
        "dct:accessRights": access_rights(card, audience),
        "dct:modified": {"@value": max(s["dates"]) if s["dates"] else export_date, "@type": "xsd:date"},
        "dct:language": card["language"],
        "dct:publisher": {"@type": "foaf:Agent", "foaf:name": card["owner"]},
        "dcat:contactPoint": contact,
        "void:entities": s["docs"],
        "prov:wasGeneratedBy": {
            "@type": "prov:Activity",
            "prov:used": {"@type": "prov:Entity", "dct:title": "source wiki root",
                          "dct:identifier": f"git:{root_commit}"},
            "prov:wasAssociatedWith": {"@type": "prov:SoftwareAgent", "foaf:name": f"fair_export.py@{kit}"},
            "prov:endedAtTime": {"@value": ended_at, "@type": "xsd:dateTime"},
        },
        "dcat:distribution": {
            "@type": "dcat:Distribution",
            "dct:title": "export folder",
            "dct:description": "Markdown files with YAML frontmatter under raw/, wiki/ and output/, "
                               "with ids.csv, links.csv, TERMS.md, DATA_PRODUCT.md and CITATION.cff",
            "dcat:mediaType": "text/markdown",
        },
        "dct:hasPart": [
            {"@id": f"{pid}/{c}", "@type": "dcat:Dataset", "dct:title": c, "void:entities": n,
             "dct:isPartOf": {"@id": pid}}
            for c, n in sorted(s["collections"].items())
        ],
    }
    if card["keywords"]:
        node["dcat:keyword"] = card["keywords"]
    if card["version"]:
        node["dcat:version"] = card["version"]
    return json.dumps(node, indent=2, ensure_ascii=False) + "\n"
