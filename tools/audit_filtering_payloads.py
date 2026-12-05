#!/usr/bin/env python3
"""Read-only inspection of bundled Circle and Bitdefender filtering payloads."""
from __future__ import annotations

import argparse
import hashlib
import re
import tarfile
from pathlib import Path

RELEVANT = re.compile(
    r"(?i)(guster|ipset|iptables|ip6tables|dnsmasq|https?|tls|ssl|cert|"
    r"block|filter|proxy|url|443|80|host|schedule|circle|bitdefender|"
    r"redirect|conntrack|sni|doh|dot)"
)
SECRET = re.compile(
    r"(?i)(password|passwd|secret|token|private[_-]?key|psk)(\s*[=:]\s*)(\S+)"
)


def clean(text: str) -> str:
    text = SECRET.sub(r"\1\2[REDACTED]", text)
    return "".join(ch if ch.isprintable() or ch in "\t" else " " for ch in text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("rootfs", type=Path)
    ap.add_argument("--out", type=Path, default=Path("filtering-payload-audit.txt"))
    args = ap.parse_args()
    root = args.rootfs.resolve()
    out = [
        "R6400v2 Circle / Bitdefender payload inspection",
        "Read-only static inspection. No firmware binaries or scripts executed.",
        "",
    ]

    circle = root / "bin/startcircle"
    if circle.is_file():
        raw = circle.read_bytes()
        out += [
            "## /bin/startcircle",
            f"bytes: {len(raw)}",
            f"sha256: {hashlib.sha256(raw).hexdigest()}",
            clean(raw.decode("utf-8", "replace")),
            "",
        ]
    else:
        out.append("## /bin/startcircle: not present\n")

    payload = root / "opt/bit/bitdefender.tar"
    if not payload.is_file():
        out.append("## /opt/bit/bitdefender.tar: not present\n")
    else:
        digest = hashlib.sha256(payload.read_bytes()).hexdigest()
        out += [
            "## /opt/bit/bitdefender.tar",
            f"bytes: {payload.stat().st_size}",
            f"sha256: {digest}",
        ]
        try:
            with tarfile.open(payload, "r:*") as tf:
                members = [m for m in tf.getmembers() if m.isfile()]
                out.append(f"regular members: {len(members)}")
                out.append("### member inventory")
                for m in members:
                    out.append(f"{m.size:>10}  {m.name}")
                # Extract printable strings from the GUSTER daemon and its
                # handler/firewall components to identify TLS/SNI/HTTP behavior.
                out.append("### binary strings")
                binary_targets = (
                    "bitdefender/bin/bdgusterd",
                    "bitdefender/lib/handlers/libbdgusterhandlers.so",
                    "bitdefender/lib/libbdpfwmgmt.so",
                    "bitdefender/bin/iptables-helper",
                    "bitdefender/bin/bd",
                )
                for target in binary_targets:
                    m = next((x for x in members if x.name == target), None)
                    if m is None or m.size > 4 * 1024 * 1024:
                        continue
                    f = tf.extractfile(m)
                    if f is None:
                        continue
                    data = f.read()
                    out.append(f"### binary strings: {m.name} ({m.size} bytes, sha256={hashlib.sha256(data).hexdigest()})")
                    emitted = 0
                    for item in re.findall(rb"[\x20-\x7e]{5,}", data):
                        value = clean(item.decode("ascii", "replace"))
                        if re.search(r"(?i)(https?|tls|ssl|sni|x509|certificate|domain|hostname|block|filter|proxy|guster|iptables|nfqueue|original_dst|443|url|dns)", value):
                            out.append("  " + value[:400])
                            emitted += 1
                            if emitted >= 100:
                                break
                    if emitted == 0:
                        out.append("  no matching strings")
                out.append("### relevant text/config/script contents")
                emitted = 0
                for m in members:
                    low = m.name.lower()
                    likely_text = (
                        any(low.endswith(ext) for ext in
                            (".sh", ".conf", ".cfg", ".ini", ".json", ".xml",
                             ".txt", ".service", ".rc", ".py", ".lua"))
                        or any(part in low for part in
                               ("/init.d/", "/scripts/", "/etc/", "/service/"))
                    )
                    if not likely_text or m.size > 512 * 1024:
                        continue
                    f = tf.extractfile(m)
                    if f is None:
                        continue
                    data = f.read(512 * 1024 + 1)
                    if b"\x00" in data[:4096]:
                        continue
                    text = clean(data.decode("utf-8", "replace"))
                    hits = [(i, line) for i, line in enumerate(text.splitlines(), 1)
                            if RELEVANT.search(line)]
                    if not hits:
                        continue
                    out.append(f"#### {m.name} ({m.size} bytes)")
                    for lineno, line in hits[:100]:
                        out.append(f"{lineno}: {line[:500]}")
                        emitted += 1
                        if emitted >= 1200:
                            out.append("STOP: text hit limit reached")
                            break
                    if emitted >= 1200:
                        break
        except Exception as exc:
            out.append("TAR ERROR: " + str(exc))
        out.append("")

    # Inventory the actual IP-set modules, helper module and userspace ipset binary.
    out.append("## Relevant stock kernel modules and commands")
    for path in sorted(root.rglob("*")):
        name = path.name.lower()
        if name in {"ipset", "xt_set.ko", "ip_set.ko", "skipctf.ko", "nf_conntrack_http.ko", "acos_nat.ko"} or name.startswith("ip_set_hash_"):
            if path.is_symlink():
                out.append(f"{path.relative_to(root)} symlink -> {path.readlink()}")
            elif path.is_file():
                raw = path.read_bytes()
                out.append(f"{path.relative_to(root)} bytes={len(raw)} sha256={hashlib.sha256(raw).hexdigest()}")
    expected_modules = (
        "lib/modules/2.6.36.4brcmarm+/kernel/net/ip_set.ko",
        "lib/modules/2.6.36.4brcmarm+/kernel/net/xt_set.ko",
        "lib/modules/2.6.36.4brcmarm+/kernel/net/skipctf.ko",
    )
    out.append("## Circle script's expected module paths")
    for rel in expected_modules:
        path = root / rel
        if path.is_symlink():
            out.append(f"{rel}: symlink -> {path.readlink()}")
        elif path.is_file():
            raw = path.read_bytes()
            out.append(f"{rel}: present ({len(raw)} bytes, sha256={hashlib.sha256(raw).hexdigest()})")
        else:
            out.append(f"{rel}: MISSING")

    # Record selected protocol strings from the stock HTTP conntrack module.
    module = root / "lib/modules/2.6.36.4brcmarm+/kernel/lib/nf_conntrack_http.ko"
    if module.is_file():
        raw = module.read_bytes()
        out += [
            "## nf_conntrack_http.ko",
            f"bytes: {len(raw)}",
            f"sha256: {hashlib.sha256(raw).hexdigest()}",
        ]
        strings = re.findall(rb"[\x20-\x7e]{5,}", raw)
        emitted = 0
        for item in strings:
            value = item.decode("ascii", "replace")
            if RELEVANT.search(value):
                out.append("  " + value[:500])
                emitted += 1
                if emitted >= 150:
                    break
    else:
        out.append("## nf_conntrack_http.ko: not present")

    args.out.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Wrote payload inspection to {args.out}")
    # Print the complete Circle boot script, but omit the long Bitdefender
    # archive filename inventory so useful GUSTER/filtering excerpts remain
    # visible in the Actions log.
    start = out.index("## /bin/startcircle") if "## /bin/startcircle" in out else -1
    end = out.index("## /opt/bit/bitdefender.tar") if "## /opt/bit/bitdefender.tar" in out else -1
    if start >= 0:
        print("\n".join(out[start:end if end > start else len(out)]))
    if end >= 0:
        relevant_start = out.index("### relevant text/config/script contents", end)
        emitted = 0
        in_inventory = False
        for line in out[end:]:
            if line == "### member inventory":
                in_inventory = True
                continue
            if line in ("### binary strings", "### relevant text/config/script contents"):
                in_inventory = False
                print(line)
                continue
            if in_inventory:
                continue
            if line.startswith("#### ") or line.startswith("### binary strings:") or (not line.startswith("### ") and RELEVANT.search(line)):
                print(line)
                emitted += 1
                if emitted >= 240:
                    print("STOP: console excerpt limit reached; full report is in the artifact.")
                    break
    module_start = out.index("## Relevant stock kernel modules and commands")
    print("\n".join(out[module_start:]))



if __name__ == "__main__":
    main()
