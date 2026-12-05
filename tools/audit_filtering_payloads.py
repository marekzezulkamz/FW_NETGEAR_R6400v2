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
    print("\n".join(out[:320]))


if __name__ == "__main__":
    main()
