#!/usr/bin/env python3
"""Static, read-only discovery for NETGEAR R6400v2 web UI and firewall paths.

This tool does not execute firmware binaries or modify the extracted rootfs.
It inventories likely UI/CGI/configuration files and records bounded keyword
matches to help a human map Block Sites, Block Services, Schedule and firewall
rule generation. Run against an extracted SquashFS root directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
from pathlib import Path

TEXT_SUFFIXES = {
    ".html", ".htm", ".js", ".css", ".asp", ".cgi", ".sh", ".conf",
    ".cfg", ".xml", ".json", ".txt", ".php", ".lua", ".ini", ".rc",
}
PATH_HINTS = (
    "www/", "web/", "cgi", "httpd", "firewall", "iptables", "init.d/",
    "rc.d/", "etc/", "scripts/",
)
TOKENS = re.compile(
    rb"block.?sites|block.?services|keyword|trusted.?ip|schedule|"
    rb"iptables|ip6tables|ebtables|firewall|apply\.cgi|"
    rb"access.?control|url.?filter|content.?filter|dnsmasq|"
    rb"iptables-restore|iptables-save",
    re.IGNORECASE,
)
FORM_ACTION = re.compile(
    r"""(?:action|href|src)\s*=\s*["']([^"'<>]{1,240})["']""",
    re.IGNORECASE,
)
SENSITIVE = re.compile(
    r"(?i)(password|passwd|secret|token|private[_-]?key)\s*([=:])\s*([^\s,;]+)"
)


def safe_excerpt(raw: bytes, limit: int = 220) -> str:
    text = raw.decode("utf-8", "replace")
    text = "".join(ch if ch.isprintable() or ch in "\t" else " " for ch in text)
    text = SENSITIVE.sub(r"\1\2[REDACTED]", text)
    return text[:limit].strip()


def likely_relevant(path: Path, rel: str) -> bool:
    low = rel.lower()
    try:
        executable = bool(path.stat().st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH))
    except OSError:
        executable = False
    # Include executable ELF/CGI helpers: firewall and web-server logic is often
    # compiled and does not have a useful filename suffix.
    return (
        executable
        or any(hint in low for hint in PATH_HINTS)
        or Path(low).suffix in TEXT_SUFFIXES
    )


def scan_file(path: Path, root: Path) -> dict | None:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return {"path": "/" + str(path.relative_to(root)), "error": str(exc)}
    rel = "/" + str(path.relative_to(root))
    if not likely_relevant(path, rel):
        return None

    hits = []
    # Search raw bytes so embedded strings in CGI/ELF files are visible too.
    for match in TOKENS.finditer(raw):
        start = max(0, match.start() - 90)
        end = min(len(raw), match.end() + 130)
        excerpt = safe_excerpt(raw[start:end])
        item = {"token": match.group(0).decode("ascii", "replace").lower(),
                "offset": match.start(), "excerpt": excerpt}
        if item not in hits:
            hits.append(item)
        if len(hits) >= 80:
            break

    actions = []
    if path.suffix.lower() in {".html", ".htm", ".asp", ".js", ".cgi"}:
        decoded = raw.decode("utf-8", "replace")
        for action in FORM_ACTION.findall(decoded):
            if len(actions) < 80:
                actions.append(action)

    if not hits and not actions and path.suffix.lower() not in {".cgi", ".sh", ".asp"}:
        return None

    return {
        "path": rel,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "matches": hits,
        "form_actions_or_links": sorted(set(actions)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("rootfs", type=Path, help="path to extracted rootfs")
    parser.add_argument("--out", type=Path, default=Path("web-firewall-audit.json"))
    args = parser.parse_args()

    root = args.rootfs.resolve()
    if not root.is_dir():
        raise SystemExit(f"Rootfs directory not found: {root}")

    results = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            row = scan_file(path, root)
            if row:
                results.append(row)

    summary = {
        "scope": "read-only static discovery; no firmware binaries executed",
        "rootfs": str(root),
        "files_with_relevant_evidence": len(results),
        "files": results,
        "limitations": [
            "A string match does not prove that a code path is active.",
            "Binary CGI strings require manual reverse engineering.",
            "No firewall rules are executed or tested by this tool.",
            "HTTPS, IPv6, DNS and schedule behavior require an isolated runtime test.",
        ],
    }
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(f"Wrote {len(results)} evidence records to {args.out}")


if __name__ == "__main__":
    main()
