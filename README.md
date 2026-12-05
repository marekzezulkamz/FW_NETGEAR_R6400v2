# NETGEAR R6400v2 firmware research

Project goal: analyze and, where technically safe, improve the stock NETGEAR R6400v2 firmware while preserving the original NETGEAR interface and Broadcom wireless functionality.

## Baseline

- Device: NETGEAR R6400v2
- Firmware: `1.0.5.128_10.0.104`
- Official package: `R6400v2-V1.0.5.128_10.0.104.zip`
- Extracted CHK image size: 47,657,018 bytes
- CHK SHA-256: `9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4`
- Board ID in CHK header: `U12H332T00_NETGEAR`

## Confirmed extraction results

The reproducible GitHub Actions workflow `.github/workflows/analyze-firmware.yml` successfully downloads the official firmware, verifies the CHK hash, extracts the kernel and SquashFS partition, and expands the root filesystem with `unsquashfs`.

- Kernel: Linux `2.6.36.4brcmarm+`, built with GCC 4.5.3 / Buildroot 2012.02; build timestamp 2024-09-18.
- Root filesystem: SquashFS 4.0, XZ compression, 128 KiB blocks.
- SquashFS SHA-256: `eb3757e39b1a95e6999469ca874257b5ae7879b11adfcfff6b28ce7a9e8d6461`.
- Extracted tree: 1,435 regular files and 287 symbolic links.
- Original Broadcom wireless module is present at `lib/modules/2.6.36.4brcmarm+/kernel/drivers/net/wl/wl.ko`.

The successful workflow run and its downloadable artifact are available here:

https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47491953841

Artifact: `r6400v2-1.0.5.128-rootfs-analysis` (GitHub Actions retention is limited; download it before it expires).

## Scope and safety

1. Preserve an untouched baseline and record hashes.
2. Audit userland components, init scripts, network services and security issues.
3. Inspect Wi-Fi drivers/configuration for 2.4 GHz and 5 GHz without disturbing calibration or regulatory data.
4. Obtain and inspect the matching 1.0.5.128 GPL source.
5. Make only evidence-backed, narrowly scoped changes.
6. Do not flash experimental images. No modified firmware is currently produced or approved for installation.

## Current gaps

- Exact versions and patch status of BusyBox, OpenSSL, dnsmasq, Dropbear/SSH and the HTTP server still need confirmation.
- Init scripts, default listeners, ELF dependencies and kernel configuration have not yet been audited.
- NETGEAR advisories identify historical fixes at 1.0.4.118–1.0.4.126 and two 2026 advisories (CVE-2026-9210 / CVE-2026-0417) listing 1.0.4.128 as fixed; whether the exact 1.0.5.128 image contains those latter fixes still requires code-level verification.
- NETGEAR's official GPL index lists R6400v2 firmware 1.0.5.128, but the R6400v2 entry has no clickable archive link. The exact source archive URL and bytes have not yet been identified or verified; a guessed filename is not sufficient.
- No component has been patched; no flashable image has been built.

Detailed findings and the next audit steps are in [analysis/initial_static_analysis.md](analysis/initial_static_analysis.md).


## Web UI and firewall audit

A read-only discovery scanner is available at `tools/audit_web_firewall.py`. It indexes likely Block Sites / Block Services UI strings, CGI references, form/link actions, firewall and schedule references in an extracted rootfs. It does not execute firmware binaries or modify the image.

Run it from the repository root:

```sh
python3 tools/audit_web_firewall.py /path/to/rootfs --out web-firewall-audit.json
```

This is a discovery index, not proof that a matched code path is active or that blocking works. The current documented contract and audit sequence are in [analysis/web-firewall-audit-plan.md](analysis/web-firewall-audit-plan.md).

The helper path in `tools/analyze_firmware.sh` has also been corrected to resolve `extract_kernel.py` relative to the script. The official GPL index contains a direct anchor for the exact 1.0.5.128 source archive, but the linked URL returned HTTP 404 in the workflow probe. A nearest-version 1.0.4.128 source archive is being tested as a fallback; do not treat it as an exact-version source tree.


## LAN-only SSH preparation

The user requested direct SSH administration of the router itself only (no forwarding or jump-host function). Preparation is isolated on branch [`feature/lan-ssh-prep`](https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/tree/feature/lan-ssh-prep).

- Build helper: [`tools/build_dropbear.sh`](tools/build_dropbear.sh)
- Inactive overlay contract: [`firmware-overlay/ssh/README.md`](firmware-overlay/ssh/README.md)
- Default-off example config: [`firmware-overlay/ssh/ssh.conf.example`](firmware-overlay/ssh/ssh.conf.example)
- Build preparation and remaining gates: [`analysis/lan-ssh-build-preparation.md`](analysis/lan-ssh-build-preparation.md)

These are preparation files only. Dropbear has not been compiled or integrated, and no active init script, firewall rule, or flashable image has been created. The exact toolchain, libc ABI, interface names, firewall order, and authenticated UI/CGI integration must be verified first.


## AI handoff / project transfer

For another AI agent or developer taking over this work, start with the complete project handoff: [docs/AI_HANDOFF.md](docs/AI_HANDOFF.md). It explains GitHub connection/clone access, branch selection, verified firmware facts, workflow artifacts, SSH and HTTPS-blocking requirements, current blockers, and mandatory safety rules.
