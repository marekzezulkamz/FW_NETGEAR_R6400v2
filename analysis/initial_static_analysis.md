# Initial static analysis — R6400v2 1.0.5.128

Date of analysis: 2026-12-04

## Input and integrity

- Official package name: `R6400v2-V1.0.5.128_10.0.104.zip`
- Extracted CHK image size: 47,657,018 bytes
- CHK SHA-256: `9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4`
- The package is the official R6400v2 download identified by NETGEAR support article 000066379.
- NETGEAR describes this release only as addressing security vulnerabilities; the public release note does not enumerate the individual fixes.

## Container layout — confirmed by parsing the image

- NETGEAR CHK header length: `0x3A` (58 bytes)
- Board string in CHK header: `U12H332T00_NETGEAR` (the field ends before the TRX `HDR0` magic)
- Broadcom TRX container begins at offset `0x3A`.
- TRX kernel offset: `0x1C` relative to TRX start; absolute image offset `0x56`.
- TRX root filesystem offset: `0x20BDEC` relative to TRX start; absolute image offset `0x20BE26` (2,145,830).
- Root filesystem: SquashFS 4.0, XZ compression.
- SquashFS `bytes_used`: 45,507,146 bytes.
- SquashFS inode count: 1,827.
- SquashFS block size: 131,072 bytes (128 KiB).
- SquashFS creation timestamp: 2024-09-18 12:15:10 UTC.
- Remaining bytes after the SquashFS `bytes_used` region: 4,042 bytes, all zero in the supplied image.

## Kernel — confirmed by decompression and embedded version string

The LZMA-alone kernel payload was successfully decompressed from image offset `0x56` up to the SquashFS start.

- Decompressed kernel payload size: 5,276,608 bytes.
- Kernel version string: `Linux version 2.6.36.4brcmarm+`
- Build identity: `eric@186server`
- Compiler: `gcc version 4.5.3 (Buildroot 2012.02)`
- Kernel build timestamp: `Wed Sep 18 17:25:40 CST 2024`
- Kernel reports ARMv7 and SMP PREEMPT.
- Kernel SHA-256: `f97e0ddd9ea910d5aa6a6dcd5926b3667e0b681d3f363d28660269bd8e20fd2e`

### Security significance

The firmware image contains a Linux 2.6.36.4 kernel, a very old upstream kernel baseline. The Linux kernel project's own development-process documentation records 2.6.36.4 as the final stable update for the 2.6.36 series; the release announcement dated 2011-02-17 explicitly says the series is end-of-life. A 2024 vendor build timestamp does not mean the kernel code is current: it may include vendor patches, but those patches have not yet been audited.

This is the first major security finding. Before calling the router exploitable, we must inspect the vendor patch set/configuration and identify which kernel CVEs are actually applicable or backported. A full kernel jump is not a safe drop-in change because the firmware uses a Broadcom ARM platform and proprietary wireless components.

## Board ID — interpretation

The CHK header contains `U12H332T00_NETGEAR`, even though the official package is explicitly published for R6400v2. This is not sufficient evidence of a wrong firmware image. Public DD-WRT device code lists T00, T20 and T30 as accepted board-ID aliases for the R6400v2 family. The physical label/OTP board ID should still be confirmed before any flashing experiment.

## Additional vendor security-advisory finding (June 2026)

NETGEAR's security advisory (last updated 2026-11-04) lists R6400v2 as End-of-Support for two authenticated local-network issues: CVE-2026-9210 (input validation allowing unauthorized modification of router software/functionality) and CVE-2026-0417 (input validation allowing tampering with router integrity). For both, NETGEAR's table lists R6400v2 fixed version as 1.0.4.128 and marks it EoS, meaning no further security updates are planned.

The analyzed image is version 1.0.5.128, which is numerically different and appears newer, but this alone does not prove that the CVE-2026-9210 fix is present: firmware version numbering can follow different release branches. We must compare the exact source patch or affected binaries between the 1.0.4.128 fixed release and the analyzed 1.0.5.128 image. Until then, classify this as a vendor-confirmed model-level advisory with image-level applicability unresolved, not as a confirmed vulnerability in this exact image.

NETGEAR's GPL index lists source packages for R6400v2 1.0.5.128. Obtaining that exact archive is now the highest-priority next step.

## Current limitations

- The SquashFS image has been structurally identified but has not yet been extracted file-by-file in this environment. The available container lacks `unsquashfs`; package installation could not reach Debian mirrors, and loop-mounting is unavailable.
- No userland versions (BusyBox, OpenSSL, dnsmasq, httpd, dropbear, etc.) have yet been verified.
- No Wi-Fi calibration data, regulatory settings, driver versions or radio output-power settings have been changed.
- A reproducible extractor/validator at `tools/extract_kernel.py` was run successfully against the supplied CHK: it reproduced the expected CHK SHA-256, kernel length and kernel SHA-256.
- No firmware bytes have been modified; no custom image has been built.
- The GPL source archive is listed by NETGEAR for R6400v2 1.0.5.128, but it has not yet been obtained locally. The advisory's 1.0.4.128 fix level must be reconciled against this 1.0.5.128 image for both CVE-2026-9210 and CVE-2026-0417.

## Next technical steps

1. Obtain a compatible SquashFS 4.0 XZ extractor and extract the root filesystem.
2. Inventory all executables, libraries, package/version strings and init scripts.
3. Identify the Broadcom wireless driver modules and radio configuration for 2.4/5 GHz.
4. Compare embedded components against vendor advisories and upstream CVE data.
5. Separate safe userspace hardening from kernel/driver changes requiring the matching vendor source/toolchain.
