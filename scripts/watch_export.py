"""Re-export a watch list of Confluence pages and Jira queries and report what changed, with no LLM.

A wiki keeps the pages it tracks in <root>/.audit/watch.json (llm-wiki lint skips .audit/):

    {
      "profile": "work",                          # profile in ~/.config/wiki-kit/atlassian.json
      "python": "~/.local/share/wiki-kit/venv-atlassian/bin/python",   # optional
      "files": "~/OneDrive/attachments",          # optional: attachments go here, never into the wiki
      "groups": [
        {"name": "competitors", "system": "confluence", "out": "raw/articles",
         "ids": ["123", "456"], "convert": false, "tree": false},
        {"name": "board", "system": "jira", "out": "raw/articles", "jql": "project = X"}
      ]
    }

`run` calls atlassian_export.py once per group. The exporter skips a page whose recorded
page_version (or an issue whose jira_updated) is unchanged, so a weekly run costs a few API calls
and rewrites only what changed. The report lists new and updated files with the
`wiki_graph.py impact` command that shows which articles cite them; it is appended to
~/.cache/wiki-kit/watch/<wiki>.log (outside every repository). --notify shows a macOS notification
when something changed. Exit 0 when every group ran, 1 when one failed.

`install` writes a weekly launchd agent (~/Library/LaunchAgents/) that runs `run --notify`, and
prints the launchctl command that loads it; --load runs that command too.

    watch_export.py run ~/wiki/topics/tools [--group competitors] [--dry-run] [--notify]
    watch_export.py install ~/wiki/topics/tools [--weekday 1 --hour 9 --minute 30] [--load]
"""
import argparse, datetime, json, os, plistlib, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXPORTER = os.path.join(HERE, "atlassian_export.py")
GRAPH = os.path.join(HERE, "wiki_graph.py")
DEFAULT_PY = "~/.local/share/wiki-kit/venv-atlassian/bin/python"
LOG_DIR = os.path.expanduser("~/.cache/wiki-kit/watch")
LINE = re.compile(r"^(new|updated)\s+(\S.*)$")
STATS = re.compile(r"\{'new': (\d+), 'updated': (\d+), 'skipped': (\d+)\}")


def slug(root):
    return re.sub(r"[^a-z0-9]+", "-", os.path.basename(os.path.normpath(root)).lower()).strip("-") or "wiki"


def load(root, path=None):
    path = path or os.path.join(root, ".audit", "watch.json")
    if not os.path.exists(path):
        sys.exit(f"no watch list: {path}")
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    if not cfg.get("groups"):
        sys.exit(f"{path}: no groups")
    return cfg


def python_for(cfg):
    p = os.path.expanduser(cfg.get("python") or DEFAULT_PY)
    return p if os.path.exists(p) else sys.executable


def command(cfg, g, root):
    system = g.get("system", "confluence")
    out = g.get("out", "raw/articles")
    cmd = [python_for(cfg), "-I", EXPORTER, system]
    if system == "confluence":
        if not g.get("ids"):
            raise ValueError(f"group {g.get('name')}: confluence needs ids")
        cmd += [str(i) for i in g["ids"]]
        if g.get("tree"):
            cmd.append("--tree")
    else:
        if not g.get("jql"):
            raise ValueError(f"group {g.get('name')}: jira needs jql")
        cmd += ["--jql", g["jql"]]
    cmd += ["--out", out if os.path.isabs(out) else os.path.join(root, out)]
    if cfg.get("profile"):
        cmd += ["--profile", cfg["profile"]]
    files = g.get("files", cfg.get("files"))
    if files:
        cmd += ["--files", os.path.expanduser(files)]
        if g.get("convert"):
            cmd.append("--convert")
    if g.get("tags"):
        cmd += ["--tags", ",".join(g["tags"]) if isinstance(g["tags"], list) else g["tags"]]
    return cmd


def run_group(cfg, g, root):
    """Returns (stats dict or None, [(kind, path)], error text)."""
    try:
        cmd = command(cfg, g, root)
    except ValueError as e:
        return None, [], str(e)
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=root)
    changed = [(m.group(1), m.group(2).strip()) for m in map(LINE.match, r.stdout.splitlines()) if m]
    m = STATS.search(r.stderr)
    stats = dict(zip(("new", "updated", "skipped"), map(int, m.groups()))) if m else None
    err = "" if r.returncode == 0 and stats else (r.stderr.strip()[-600:] or f"exit {r.returncode}")
    return stats, changed, err


def notify(title, text):
    text = text.replace('"', "'")[:200]
    subprocess.run(["osascript", "-e", f'display notification "{text}" with title "{title}"'],
                   capture_output=True)


def cmd_run(a):
    root = os.path.realpath(os.path.expanduser(a.root))
    cfg = load(root, a.watch)
    groups = [g for g in cfg["groups"] if not a.group or g.get("name") in a.group]
    if not groups:
        sys.exit("no group matches --group")
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    lines, failed, total = [f"watch_export {stamp} {root}"], 0, {"new": 0, "updated": 0, "skipped": 0}
    for g in groups:
        name = g.get("name", g.get("system", "group"))
        if a.dry_run:
            try:
                lines.append(f"[{name}] " + " ".join(command(cfg, g, root)))
            except ValueError as e:
                lines.append(f"[{name}] ERROR {e}")
                failed += 1
            continue
        stats, changed, err = run_group(cfg, g, root)
        if err:
            failed += 1
            lines.append(f"[{name}] FAILED {err}")
        if stats:
            for k in total:
                total[k] += stats[k]
            lines.append(f"[{name}] new={stats['new']} updated={stats['updated']} skipped={stats['skipped']}")
        for kind, path in changed:
            rel = os.path.relpath(os.path.join(root, path) if not os.path.isabs(path) else path, root)
            lines.append(f"  {kind:<7} {rel}")
            if kind == "updated":
                lines.append(f"          recheck: python3 -I {GRAPH} --root {root} impact {rel}")
    if not a.dry_run:
        lines.append(f"total new={total['new']} updated={total['updated']} skipped={total['skipped']} failed_groups={failed}")
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(os.path.join(LOG_DIR, slug(root) + ".log"), "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n\n")
        if a.notify and (total["new"] or total["updated"] or failed):
            notify(f"watch: {slug(root)}", f"new {total['new']}, updated {total['updated']}"
                   + (f", {failed} group(s) failed" if failed else "") + f" — see {LOG_DIR}")
    print("\n".join(lines))
    return 1 if failed else 0


def cmd_install(a):
    root = os.path.realpath(os.path.expanduser(a.root))
    load(root, a.watch)  # fail early when the list is missing
    label = f"local.wiki-kit.watch-export.{slug(root)}"
    path = os.path.expanduser(f"~/Library/LaunchAgents/{label}.plist")
    args = [sys.executable, "-I", os.path.abspath(__file__), "run", root, "--notify"]
    if a.watch:
        args += ["--watch", os.path.realpath(a.watch)]
    os.makedirs(LOG_DIR, exist_ok=True)
    plist = {
        "Label": label,
        "ProgramArguments": args,
        "StartCalendarInterval": {"Weekday": a.weekday, "Hour": a.hour, "Minute": a.minute},
        "StandardOutPath": os.path.join(LOG_DIR, slug(root) + ".launchd.out"),
        "StandardErrorPath": os.path.join(LOG_DIR, slug(root) + ".launchd.err"),
        "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"},
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        plistlib.dump(plist, fh)
    domain = f"gui/{os.getuid()}"
    load_cmd = ["launchctl", "bootstrap", domain, path]
    print(f"wrote {path}")
    print(f"schedule: weekday {a.weekday} (0/7 = Sunday) at {a.hour:02d}:{a.minute:02d}; log {LOG_DIR}")
    print("load:   " + " ".join(load_cmd))
    print(f"unload: launchctl bootout {domain}/{label}")
    if a.load:
        subprocess.run(["launchctl", "bootout", f"{domain}/{label}"], capture_output=True)
        r = subprocess.run(load_cmd, capture_output=True, text=True)
        print("loaded" if r.returncode == 0 else f"load failed: {r.stderr.strip()}")
        return r.returncode
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="re-export the watch list now")
    r.add_argument("root", help="wiki root (topic or .wiki) holding .audit/watch.json")
    r.add_argument("--watch", help="watch list path (default <root>/.audit/watch.json)")
    r.add_argument("--group", action="append", help="only this group (repeatable)")
    r.add_argument("--dry-run", action="store_true", help="print the exporter commands only")
    r.add_argument("--notify", action="store_true", help="macOS notification when something changed")
    i = sub.add_parser("install", help="write a weekly launchd agent for `run --notify`")
    i.add_argument("root")
    i.add_argument("--watch")
    i.add_argument("--weekday", type=int, default=1, help="0 or 7 = Sunday, 1 = Monday (default)")
    i.add_argument("--hour", type=int, default=9)
    i.add_argument("--minute", type=int, default=30)
    i.add_argument("--load", action="store_true", help="also load it with launchctl")
    a = ap.parse_args()
    sys.exit(cmd_run(a) if a.cmd == "run" else cmd_install(a))


if __name__ == "__main__":
    main()
