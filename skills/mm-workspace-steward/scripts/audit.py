#!/usr/bin/env python3
"""Read-only local inventory and before/after comparison. JSON to stdout, Python 3.8+."""
import argparse
import hashlib
import json
import os
import posixpath
import re
import stat
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote


SKIP = {".git", ".venv", "node_modules", "__pycache__"}
LINK = re.compile(r"!?\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+\"[^\"]*\")?\s*\)")


def key(path):
    return unicodedata.normalize("NFC", path).casefold()


def relative(path):
    if (not isinstance(path, str) or not path or path.startswith("/") or
            any(part in {"", ".", ".."} for part in path.split("/"))):
        raise ValueError("Expected a relative file path: %r" % path)
    return path


def links_from(name, source):
    for match in LINK.finditer(source):
        raw = match[1] or match[2]
        if raw.startswith(("/", "#", "?")) or re.match(r"^[\w+.-]+:", raw):
            continue
        dest = unquote(raw.split("#")[0].split("?")[0])
        yield posixpath.normpath(posixpath.join(posixpath.dirname(name), dest))


def inspect_file(path, entry, digest, markdown):
    # Hash and parse the same opened file. Never follow a final symlink.
    hasher = hashlib.sha256() if digest else None
    content = bytearray()
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        for phase in ("before", "after"):
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or signature(info) != entry["signature"]:
                raise ValueError("file changed " + phase + " reading")
            if phase == "before":
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    if hasher:
                        hasher.update(chunk)
                    if markdown:
                        content.extend(chunk)
    if hasher:
        entry["sha256"] = hasher.hexdigest()
    if markdown:
        entry["targets"] = list(links_from(entry["path"], content.decode("utf-8")))


def signature(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def scan(root, hashes="none", links=False, exclude=()):
    root = Path(root).absolute()
    flags = getattr(stat, "SF_DATALESS", 0x40000000) if os.sys.platform == "darwin" else 0
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_flags", 0) & flags:
        raise ValueError("Root must be a local directory, not a symlink or placeholder")
    excluded = sorted(set(map(relative, exclude)))
    files, dirs, skipped, errors = {}, {}, {}, {}
    stack = [root]
    while stack:
        folder = stack.pop()
        parent = folder.relative_to(root).as_posix()
        try:
            children = sorted(folder.iterdir())
        except OSError as exc:
            errors[parent] = str(exc)
            continue
        dirs[parent] = len(children)
        for child in children:
            name = child.relative_to(root).as_posix()
            try:
                if child.name in SKIP or name in excluded:
                    skipped[name] = "excluded"
                    continue
                info = child.lstat()
                if stat.S_ISLNK(info.st_mode):
                    skipped[name] = "symlink"
                elif getattr(info, "st_flags", 0) & flags:
                    skipped[name] = "dataless"
                elif stat.S_ISDIR(info.st_mode):
                    stack.append(child)
                elif stat.S_ISREG(info.st_mode):
                    files[name] = dict(path=name, size=info.st_size, mtime_ns=info.st_mtime_ns,
                                       signature=signature(info))
                else:
                    skipped[name] = "special"
            except OSError as exc:
                errors[name] = str(exc)

    sizes = Counter(f["size"] for f in files.values())
    duplicates = defaultdict(list)
    for name, item in files.items():
        digest = hashes == "all" or (hashes == "duplicates" and sizes[item["size"]] > 1)
        markdown = links and name.lower().endswith((".md", ".markdown"))
        if markdown and item["size"] > 2 * 1024 * 1024:
            errors[name] = "Markdown over 2 MiB, links unchecked"
            markdown = False
        if digest or markdown:
            try:
                inspect_file(root / name, item, digest, markdown)
            except (OSError, ValueError) as exc:
                errors[name] = str(exc)
        del item["signature"]
        if "sha256" in item:
            duplicates[item["sha256"]].append(name)
    times = [item["mtime_ns"] for item in files.values()]
    file_parents = {str(Path(p).parent) for p in files}
    summary = dict(files=len(files), directories_below_root=len(dirs.keys() - {"."}),
                   max_dir_depth=max((len(Path(p).parts) for p in dirs), default=0),
                   bytes=sum(item["size"] for item in files.values()),
                   extensions=Counter(Path(n).suffix.lower() or "(none)" for n in files),
                   oldest_mtime_ns=min(times, default=None), newest_mtime_ns=max(times, default=None),
                   skipped_entries=len(skipped), errors=len(errors))
    unresolved = [[n, t] for n, item in files.items() for t in item.get("targets", [])
                  if t not in files and t not in dirs]
    return dict(root=str(root), summary=summary, options=dict(hashes=hashes, links=links, exclude=excluded),
                files=list(files.values()), skipped=skipped, errors=errors,
                empty_dirs=[n for n, count in dirs.items() if not count],
                single_file_dirs=sorted(n for n in file_parents if n != "." and dirs[n] == 1),
                same_sha256=[group for group in duplicates.values() if len(group) > 1],
                unresolved=unresolved)


def compare(before, after, moves):
    """Map each old regular file to one expected path. Keep changed files visible."""
    if before["options"] != after["options"] or before["options"]["hashes"] != "all":
        raise ValueError("Require matching scan options with --hash all")
    old = {f["path"]: f for f in before["files"]}
    new = {f["path"]: f for f in after["files"]}
    if not isinstance(moves, dict) or moves.keys() - old.keys():
        raise ValueError("Map must be an object keyed by known original file paths")
    expected, normalized = {}, {}
    issues = defaultdict(list)
    for src, item in old.items():
        dest = relative(moves.get(src, src))
        if key(dest) in normalized:
            issues["collisions"].append([normalized[key(dest)], src, dest])
        normalized[key(dest)] = src
        expected[dest] = src
        if dest not in new:
            issues["missing"].append([src, dest])
            continue
        observed = new[dest]
        if not item.get("sha256") or not observed.get("sha256"):
            issues["unchecked"].append([src, dest])
        elif item["sha256"] != observed["sha256"]:
            issues["changed"].append([src, dest])
        targets = [moves.get(t, t) for t in item.get("targets", []) if t in old]
        if Counter(targets) - Counter(observed.get("targets", [])):
            issues["review_links"].append([src, dest])
    if new.keys() - expected.keys():
        issues["unexpected"] = sorted(new.keys() - expected.keys())
    for label, data in (("before", before), ("after", after)):
        if data["errors"]:
            issues[label + "_errors"] = data["errors"]
    if before["skipped"] != after["skipped"]:
        issues["skipped_entries_changed"].append(True)
    if after["unresolved"]:
        issues["unresolved"] = after["unresolved"]
    return dict(ok=not issues, issues=issues, expected_files=len(old),
                observed_files=len(new), skipped=after["skipped"], links_checked=after["options"]["links"])


def unique_keys(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("Duplicate JSON key: " + name)
        result[name] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("scan")
    inventory.add_argument("root")
    inventory.add_argument("--hash", choices=["none", "duplicates", "all"], default="none")
    inventory.add_argument("--links", action="store_true")
    inventory.add_argument("--exclude", action="append", default=[])
    diff = commands.add_parser("compare")
    diff.add_argument("before")
    diff.add_argument("after")
    diff.add_argument("moves")
    args = parser.parse_args()
    try:
        if args.command == "scan":
            report = scan(args.root, args.hash, args.links, args.exclude)
            ok = not report["errors"]
        else:
            report = compare(*(json.loads(Path(p).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
                               for p in (args.before, args.after, args.moves)))
            ok = report["ok"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
