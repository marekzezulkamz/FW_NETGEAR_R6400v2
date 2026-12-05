#!/usr/bin/env python3
"""Targeted, read-only reverse-engineering index for R6400v2 URL filtering.

Scans extracted stock-rootfs files for the exact Block Sites / URL-filtering
symbols and the suspicious HTTP/HTTPS DNAT strings found by the broad audit.
It does not execute firmware binaries and redacts credential-like assignments.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

PATTERNS = {
    "urlfilter_api": re.compile(
        rb"FW_HTTPURLFilterInspect2?|Nat_HTTPURLFilterProcessOutPacket2?|"
        rb"agApi_fwURLFilter[A-Za-z0-9_]*|acosFW_accessCtrl[A-Za-z0-9_]*",
        re.I,
    ),
    "block_sites_config": re.compile(
        rb"bs_enable_temp|bs_trustedip_enable_temp|bs_trustedip_temp|"
        rb"h_BKS_keyword|fw_bks_block_type|block_allow_trustedip|"
        rb"Keyword\[%d\]|redirect_keyword",
        re.I,
    ),
    "redirect_targets": re.compile(
        rb"75\.2\.84\.193|99\.83\.191\.32|--dport[ =]+443|--dport[ =]+80|"
        rb"DNAT\s+--to-destination",
        re.I,
    ),
    "dns_filter": re.compile(
        rb"dnsmasq|addn-hosts|address=/|bogus-nxdomain|no-resolv|"
        rb"server=/|ipset=/|--dhcp-option",
        re.I,
    ),
    "schedule_trusted": re.compile(
        rb"trusted.?ip|schedule|fw_schedule|schedule_name|"
        rb"bs_trusted|accessCtrlMode|accessCtrlEnable",
        re.I,
    ),
}
SECRET = re.compile(
    rb"(?i)(password|passwd|secret|token|private[_-]?key|psk)(\s*[=:]\s*)([^\s,;]+)"
)


def excerpt(data: bytes, start: int, end: int) -> str:
    raw = data[max(0, start):min(len(data), end)]
    raw = SECRET.sub(rb"\1\2[REDACTED]", raw)
    text = raw.decode("utf-8", "replace")
    return "".join(c if c.isprintable() or c in "\t" else " " for c in text).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("rootfs", type=Path)
    ap.add_argument("--out", type=Path, default=Path("filtering-deep-audit.txt"))
    args = ap.parse_args()
    root = args.rootfs.resolve()
    if not root.is_dir():
        raise SystemExit(f"rootfs missing: {root}")

    rows = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        rel = "/" + str(path.relative_to(root))
        found = []
        for group, regex in PATTERNS.items():
            for match in regex.finditer(raw):
                start, end = max(0, match.start() - 180), min(len(raw), match.end() + 260)
                item = (group, match.start(), match.group(0).decode("ascii", "replace"), excerpt(raw, start, end))
                if item not in found:
                    found.append(item)
                if len(found) >= 100:
                    break
        if found:
            rows.append((rel, len(raw), hashlib.sha256(raw).hexdigest(), found))

    lines = [
        "NETGEAR R6400v2 1.0.5.128 targeted Block Sites / URL-filter audit",
        "Scope: read-only byte/string inspection of extracted stock rootfs; no binaries executed.",
        f"Files with targeted evidence: {len(rows)}",
        "",
    ]
    for rel, size, digest, found in rows:
        lines += [f"### {rel}", f"bytes: {size}", f"sha256: {digest}"]
        for group, offset, token, context in found:
            lines.append(f"[{group}] offset={offset} token={token}")
            lines.append("  " + context)
        lines.append("")
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {len(rows)} files with targeted evidence to {args.out}")
    # Emit only high-value groups to Actions logs so findings can be reviewed
    # without downloading the large report artifact.
    for wanted in ("urlfilter_api", "block_sites_config", "redirect_targets", "dns_filter"):
        print("\\n## Targeted group: " + wanted)
        emitted = 0
        for rel, size, digest, found in rows:
            selected = [item for item in found if item[0] == wanted]
            if not selected:
                continue
            print(f"### {rel} ({size} bytes, sha256={digest})")
            for group, offset, token, context in selected:
                print(f"  offset={offset} token={token}: {context}")
                emitted += 1
                if emitted >= 40:
                    break
            if emitted >= 40:
                break
        if emitted == 0:
            print("  no matches")


if __name__ == "__main__":
    main()
