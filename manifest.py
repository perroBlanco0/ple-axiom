"""Project map built before the model's first turn (ple-axiom).

A deterministic script runs in the task container, lists the input files and
flags likely superseded revisions, so the model starts from a map instead of
spending turns on `find`, and is warned about stale documents.
"""

from __future__ import annotations

MANIFEST_PATH = "/tmp/project_manifest.md"
LIMIT_CHARS = 9000

SCRIPT = r'''
import os, re, sys, time, collections
root = sys.argv[1]
out_path = sys.argv[2]
SKIP = {"node_modules", ".git", "__pycache__", ".venv", "venv", "site-packages"}
REV = re.compile(r"(?i)(?:[_\-\s.(]|^)(rev(?:ision)?[_\-\s.]?[a-z0-9]{1,3}|r\d{1,2}|v\d{1,2}(?:\.\d+)?|"
                 r"addend(?:um|a)[_\-\s]?\d*|supersed\w*|obsolete|void|draft|old|prelim\w*|final|issued|"
                 r"rfi[_\-\s]?\d*|ifc|ifr|ifi|ifb|for[_\-\s]construction|\d{4}[-_]\d{2}[-_]\d{2}|\d{8})(?=[_\-\s.)]|$)")
# whole tokens only: letters/digits may not touch the word on either side
# ("Cold_Water", "Manifold", "Drafting", "Updraft" do not match)
def tok(words):
    return re.compile(r"(?i)(?<![a-z0-9])(?:" + words + r")(?![a-z0-9])")
STALE_DIR = tok(r"superseded|obsolete|archived?|old|outdated|void(?:ed)?|previous|retired")
STALE = tok(r"superseded|supersedes?d?|obsolete|void(?:ed)?|old|outdated|prelim(?:inary)?|draft|"
            r"not[_\-\s]for[_\-\s]construction|nfc|ifr|ifi|ifb|ifp|\d{2}[_\-\s]?pct|\d{2}%")
AUTH = tok(r"ifc|issued[_\-\s]for[_\-\s]construction|for[_\-\s]construction|as[_\-\s]?builts?|"
           r"record|conformed|addend(?:um|a)(?:[_\-\s]?\d+)?|asi[_\-\s]?\d*|bulletin|approved|final|signed")
files = []
for d, dirs, names in os.walk(root):
    dirs[:] = sorted(x for x in dirs if x not in SKIP and not x.startswith("."))
    for n in sorted(names):
        p = os.path.join(d, n)
        try:
            st = os.stat(p)
        except OSError:
            continue
        files.append((os.path.relpath(p, root), st.st_size, st.st_mtime))
    if len(files) > 3000:
        break
def detail(rel, size):
    p = os.path.join(root, rel)
    low = rel.lower()
    try:
        if low.endswith(".pdf") and size < 60_000_000:
            data = open(p, "rb").read()
            n = len(re.findall(rb"/Type\s*/Page(?!s)\b", data))
            return f", {n} pages" if n else ""
        if low.endswith((".xlsx", ".xlsm")):
            import zipfile
            with zipfile.ZipFile(p) as z:
                import xml.etree.ElementTree as ET
                tree = ET.fromstring(z.read("xl/workbook.xml"))
            names = [e.get("name") for e in tree.iter() if e.tag.endswith("}sheet") and e.get("name")]
            return ", sheets: " + ", ".join(names[:12]) if names else ""
        if low.endswith(".csv") and size < 5_000_000:
            with open(p, errors="replace") as fh:
                head = fh.readline().strip()
            return ", columns: " + head[:120]
    except Exception:
        return ""
    return ""
by_ext = collections.Counter(os.path.splitext(f[0])[1].lower() or "(none)" for f in files)
groups = collections.defaultdict(list)
for rel, size, mt in files:
    base = os.path.basename(rel)
    stem = os.path.splitext(base)[0]
    key = REV.sub("", stem).lower()
    key = re.sub(r"[_\-\s.()]+", "", key)
    if key:
        groups[(os.path.dirname(rel), key)].append(rel)
lines = ["# Project map (built before you started; regenerate with python3 if needed)", "",
         f"{len(files)} files under {root}. By type: " + ", ".join(f"{k} {v}" for k, v in by_ext.most_common(15)), ""]
multi = [(k, v) for k, v in groups.items() if len(v) > 1]
stale, auth = [], []
for f in files:  # stale wins over authoritative: archived IFC sets are stale
    parts = f[0].split("/")
    stem = os.path.splitext(parts[-1])[0]
    if any(STALE_DIR.search(seg) for seg in parts[:-1]):
        stale.append((f[0], "folder"))
    elif STALE.search(stem):
        stale.append((f[0], "name"))
    elif AUTH.search(stem):
        auth.append(f[0])
if multi or stale or auth:
    lines.append("## Revision hints from file and folder names: check before relying on any of these")
    for (dirn, key), v in sorted(multi)[:60]:
        lines.append("- versions of the same document: " + " | ".join(sorted(v)))
    for rel, why in stale[:40]:
        lines.append(f"- possibly superseded or preliminary ({why}): {rel}")
    for rel in auth[:40]:
        lines.append(f"- possibly authoritative (issued for construction, as-built, addendum, approved): {rel}")
    lines.append("Rule: use the latest issued revision (highest rev / latest date / addenda override the base) unless "
                 "the record (transmittal, RFI response, email) says otherwise. Say in the deliverable which revision you used.")
    lines.append("")
lines.append("## Files (path, size KB, modified)")
for rel, size, mt in files[:700]:
    lines.append(f"- {rel} ({size // 1024} KB, {time.strftime('%Y-%m-%d', time.gmtime(mt))}{detail(rel, size)})")
if len(files) > 700:
    lines.append(f"- ... {len(files) - 700} more")
text = "\n".join(lines) + "\n"
open(out_path, "w").write(text)
sys.stdout.write(text)
'''


SNAPSHOT = r'''
import json, os, sys
args = sys.argv[1:]
named = set(args[args.index("--") + 1:]) if "--" in args else set()
roots = [r for r in (args[:args.index("--")] if "--" in args else args) if r and os.path.isdir(r)]
SKIP = {"node_modules", ".git", "__pycache__", ".venv", "venv", "site-packages", ".cache", "proc", "sys"}
snap = {}
for root in dict.fromkeys(roots):
    for d, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for n in names:
            p = os.path.join(d, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            snap[p] = [st.st_mtime_ns, st.st_size]
        if len(snap) > 20000:
            break
mode = os.environ.get("PLE_SNAP_MODE", "save")
path = "/tmp/.ple_snapshot.json"
if mode == "save":
    json.dump(snap, open(path, "w"))
else:
    old = json.load(open(path)) if os.path.exists(path) else {}
    exts = (".docx", ".xlsx", ".xlsm", ".ifc", ".pdf", ".pptx")
    out = []
    for p, v in snap.items():
        base = os.path.basename(p)
        if base.startswith(".ple_") or base in ("ple_notes.md", "project_manifest.md"):
            continue
        if old.get(p) == v or v[1] >= 10_000_000:
            continue
        if p.lower().endswith(exts) or base in named:
            out.append(p)
    print("\n".join(out[:30]))
'''


def snapshot_command(workdir: str, mode: str, names: list[str] | None = None) -> str:
  """Shell command that saves (mode=save) or diffs (mode=diff) a file snapshot.

  The diff lists changed office/CAD/PDF files, plus any file whose name the
  task mentions (`names`), so scratch files do not flood the review.
  """
  import shlex  # pylint: disable=g-import-not-at-top

  extra = " -- " + " ".join(shlex.quote(n) for n in (names or [])[:60])
  return (
      "PLE_SNAP_MODE=" + mode + " python3 - " + shlex.quote(workdir)
      + " \"$HOME\"" + extra + " <<'PLE_EOF'\n" + SNAPSHOT + "\nPLE_EOF"
  )


def command(workdir: str) -> str:
  """Shell command that writes the manifest and prints it."""
  import shlex  # pylint: disable=g-import-not-at-top

  return (
      "python3 - " + shlex.quote(workdir) + " " + MANIFEST_PATH
      + " <<'PLE_EOF'\n" + SCRIPT + "\nPLE_EOF"
  )


def summary(text: str) -> str:
  """Keeps the manifest short enough for the first prompt."""
  if len(text) <= LIMIT_CHARS:
    return text
  return text[:LIMIT_CHARS] + f"\n[... cut; the full map is in {MANIFEST_PATH}]"
