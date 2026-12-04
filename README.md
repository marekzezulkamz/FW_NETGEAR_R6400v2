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
- GPL source archive has not been obtained.
- Initial CHK identification and full filesystem extraction are still in progress.

## Safety

No modified firmware is currently produced or approved for installation. Treat all experimental images as untrusted until independently validated.