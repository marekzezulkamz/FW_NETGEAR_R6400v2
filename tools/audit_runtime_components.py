#!/usr/bin/env python3
"""Read-only inventory of R6400v2 DNS, firewall and SSH runtime components."""
from __future__ import annotations
import argparse, re, subprocess
from pathlib import Path

NAME_RE = re.compile(r"(ssh|dropbear|dnsmasq|iptables|ip6tables|ipset|firewall|block.?site|schedule|httpd|rcS|init)", re.I)
EVIDENCE_RE = re.compile(
    rb"dropbear|openssh|openssh|dnsmasq version|iptables v|ip6tables v|"
    rb"ipset|nf_conntrack|xt_owner|xt_string|xt_recent|xt_set|"
    rb"block.?sites|trusted.?ip|schedule|authorized_keys|sshd_config|"
    rb"port.?22|listen.?address|tcp.?forwarding",
    re.I,
)
SECRET_RE = re.compile(r"(?i)(password|passwd|secret|token|private[_-]?key|psk)(\s*[=:]\s*)([^\s,;]+)")
SENSITIVE_NAME_RE = re.compile(r"(host.*key|_key$|\.pem$|\.key$|\.p12$|\.pfx$|authorized_keys|known_hosts)", re.I)

def clean(s: str) -> str:
    s = SECRET_RE.sub(r"\1\2[REDACTED]", s)
    return "".join(c if c.isprintable() or c in "\t\n" else " " for c in s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rootfs", type=Path)
    ap.add_argument("--out", type=Path, default=Path("runtime-components-audit.txt"))
    a = ap.parse_args()
    root = a.rootfs.resolve()
    if not root.is_dir():
        raise SystemExit(f"rootfs missing: {root}")
    files = sorted(p for p in root.rglob("*") if (p.is_file() or p.is_symlink()) and NAME_RE.search(p.name))
    lines = [
        "R6400v2 runtime component audit",
        "Scope: read-only static inspection; firmware binaries are NOT executed.",
        f"Rootfs: {root}",
        f"Candidate files: {len(files)}",
        "",
    ]
    for p in files:
        rel = "/" + str(p.relative_to(root))
        lines.append("### " + rel)
        try:
            if p.is_symlink():
                # Never resolve absolute firmware symlinks against the runner host.
                lines.append("symlink -> " + str(p.readlink()))
                lines.append("target not followed (rootfs-only safety)\\n")
                continue
            q = p
            try:
                info = subprocess.run(["file", "-b", str(q)], capture_output=True, text=True, timeout=5).stdout.strip()
            except Exception as e:
                info = "file-identification unavailable: " + str(e)
            lines.append("type: " + info)
            if SENSITIVE_NAME_RE.search(q.name):
                lines.append("content omitted (key/credential material)\\n")
                continue
            raw = q.read_bytes()
            lines.append(f"bytes: {len(raw)}")
            if len(raw) <= 65536 and (q.suffix.lower() in {".service",".conf",".cfg",".sh",".rc",".init",".ini",".xml",".json",".txt"} or b"\x00" not in raw[:4096]):
                decoded = raw.decode("utf-8", "replace")
                lines.append("text excerpt:")
                lines.extend(clean(decoded[:12000]).splitlines()[:180])
            matches = []
            for m in EVIDENCE_RE.finditer(raw):
                start, end = max(0,m.start()-90), min(len(raw),m.end()+160)
                excerpt = clean(raw[start:end].decode("utf-8","replace")).replace("\n"," ")
                if excerpt not in matches:
                    matches.append(excerpt)
                if len(matches) >= 30: break
            if matches:
                lines.append("embedded evidence strings:")
                lines.extend("  " + x for x in matches)
        except Exception as e:
            lines.append("ERROR: " + str(e))
        lines.append("")
    a.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {len(files)} component records to {a.out}")

if __name__ == "__main__":
    main()
