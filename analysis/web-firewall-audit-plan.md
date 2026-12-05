# R6400v2 web UI and firewall audit — working file

Date: 2026-12-05
Target: NETGEAR R6400v2 firmware 1.0.5.128_10.0.104

## Completed repository work

- Added `tools/audit_web_firewall.py`, a read-only discovery scanner.
- Fixed the relative path to `extract_kernel.py` in `tools/analyze_firmware.sh`; it now resolves the helper relative to the script, not the caller's current directory.
- Corrected the shell script's GPL status output: it no longer gives the impression that an exact-version source archive has been downloaded. It records that the 1.0.5.128 archive remains unverified.
- The scanner searches web, CGI, shell, init, configuration and binary string content for Block Sites, Block Services, keyword, trusted IP, schedule, CGI, iptables and firewall indicators. It records paths, hashes, offsets, bounded excerpts and form/link actions. It does not execute firmware binaries or modify the rootfs.

## How to run the scanner

From the repository root, against a previously extracted rootfs:

```sh
python3 tools/audit_web_firewall.py /path/to/rootfs --out web-firewall-audit.json
```

The output is a discovery index, not a vulnerability verdict. A match can be dead code, a help string or an inactive code path. CGI binaries may need architecture-aware disassembly/decompilation after their route mapping is understood.

## Manual contract established from NETGEAR documentation

The stock Block Sites feature is a legacy keyword/domain list:
- modes: Never, Per Schedule, Always;
- maximum 32 entries;
- Apply is required to activate changes;
- a single trusted-IP exemption can be configured;
- examples include a keyword match in an HTTP URL, a suffix-like pattern such as `.com`, and `.` for blocking all Internet access.

Block Services is separate: protocol and port-based rules, scoped to one LAN IP, an IP range or all LAN IPs. The schedule is shared with Block Sites. Access Control is a separate MAC-based network admission control feature.

Primary sources:
- R6400v2 User Manual: https://www.downloads.netgear.com/files/GDC/R6400v2/R6400v2_UM_EN.pdf
- NETGEAR Block Sites help: https://kb.netgear.com/24053/How-do-I-block-Internet-sites-from-the-router-web-interface
- NETGEAR firmware 1.0.5.128 release page: https://kb.netgear.com/000066379/R6400v2-Firmware-Version-1-0-5-128

## Audit sequence after extracting evidence

1. Identify the Block Sites page and record all form names, field names, action URLs, JavaScript handlers and configuration keys.
2. Trace each UI action (add, delete, clear, mode change, trusted IP, Apply) to its server-side CGI handler.
3. Identify how the handler validates and stores the list; verify the 32-entry limit server-side.
4. Trace the handler into firewall/DNS code. Determine whether it uses HTTP URL/Host matching, DNS filtering, destination IP sets or another mechanism.
5. Inspect firewall rule ordering, interface scope, trusted-IP exception, schedule activation and persistence across boot/WAN reconnect.
6. Review authentication, authorization, CSRF, command construction, HTML escaping and malformed/oversized input handling.
7. Test only in an isolated lab. Test HTTP and HTTPS separately, plus IPv4/IPv6, alternate DNS, DoH/DoT, VPN, QUIC/HTTP3, subdomains, schedule transitions and reboot.
8. Compare actual observed behavior with the legacy UI contract. Do not promise HTTPS filtering unless it is proven on the exact image.

## Current evidence status

| Area | Status |
|---|---|
| Official manual contract | Confirmed from documentation |
| Scanner committed | Yes |
| Shell helper path correction | Committed; not executed here |
| Exact UI routes / CGI mapping | Not yet inspected from extracted files |
| Firewall rule generation | Not yet inspected |
| HTTPS behavior | Unknown |
| IPv6 / encrypted DNS bypass | Unknown |
| Functional router tests | Not run |
| Modified firmware / flashable image | None |

## Safety boundary

Do not flash an experimental image. Do not enable hidden services such as Telnet on the production router. Do not replace the kernel or Broadcom wireless driver as part of this web-filter audit. Keep the original firmware and a verified recovery route intact.
