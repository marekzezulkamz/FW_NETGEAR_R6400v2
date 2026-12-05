# NETGEAR R6400v2 firmware research

Project goal: analyze and, where technically safe, improve the stock NETGEAR R6400v2 firmware while preserving the original NETGEAR interface and Broadcom wireless functionality.

## Baseline

- Device: NETGEAR R6400v2
- Firmware: `1.0.5.128_10.0.104`
- Firmware package: `R6400v2-V1.0.5.128_10.0.104.zip`
- Package contents:
  - `R6400v2-V1.0.5.128_10.0.104.chk` (47,657,018 bytes)
  - `R6400v2-V1.0.5.128_Release_Notes.html` (875 bytes)
- SHA-256 of extracted CHK image: `9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4`

## Scope

1. Preserve an untouched baseline and record hashes.
2. Identify the CHK header, image layout, root filesystem and kernel.
3. Inventory userspace components and known security issues.
4. Inspect Wi-Fi drivers/configuration for 2.4 GHz and 5 GHz.
5. Make only evidence-backed changes; keep a recovery path.
6. Do not flash experimental images until format, signatures/checksums and recovery are understood.

## Current status

- Repository initialized; this project repository was empty before this commit.
- Stock firmware ZIP is available in the working conversation, not committed to this repository.
- The release notes say only that the firmware addresses security vulnerabilities; they do not enumerate the fixes.
- Official NETGEAR GPL index lists source for 1.0.5.128; archive retrieval/inspection is still pending.
- NETGEAR's advisory updated 2026-11-04 lists R6400v2 as EoS for CVE-2026-9210 and CVE-2026-0417, naming 1.0.4.128 as the fixed version for both. Whether this fix is present in our 1.0.5.128 image remains to be verified by source/binary comparison.
- CHK/TRX layout and kernel extraction are complete. The image contains Linux 2.6.36.4brcmarm+ built with GCC 4.5.3 / Buildroot 2012.02 on 2024-09-18. See `analysis/initial_static_analysis.md`.
- SquashFS has been identified (4.0, XZ, 1,827 inodes, 128 KiB blocks) but file-by-file extraction is pending.

## Safety

No modified firmware is currently produced or approved for installation. Treat all experimental images as untrusted until independently validated.

## Automated analysis pipeline

A GitHub Actions workflow downloads the exact official 1.0.5.128 firmware and
matching GPL source archive, extracts the SquashFS 4.0/XZ root filesystem,
inventories executables/libraries/services and Broadcom kernel modules, and
publishes a report artifact. It does not modify firmware or upload a flashable
image. See `tools/analyze_firmware.sh` and
`.github/workflows/firmware-analysis.yml`.
