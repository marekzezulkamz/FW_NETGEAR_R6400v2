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

The analyzed image is version 1.0.5.128, which is numerically different and appears newer, but this alone does not prove that either fix is present: firmware version numbering can follow different release branches. We must compare the exact source patches or affected binaries between the 1.0.4.128 fixed release and the analyzed 1.0.5.128 image. Until then, classify these as vendor-confirmed model-level advisories with image-level applicability unresolved, not as confirmed vulnerabilities in this exact image.

NETGEAR's GPL index lists source packages for R6400v2 1.0.5.128. Obtaining that exact archive is now the highest-priority next step.

## Current status and remaining limitations

- The SquashFS root filesystem has now been extracted successfully in GitHub Actions; the earlier statement that extraction was pending is obsolete.
- A file inventory, file-type report, superblock report and broad version-string scan were generated. These are raw discovery outputs, not yet a validated component-version or vulnerability audit.
- The proprietary Broadcom wireless module is present at `lib/modules/2.6.36.4brcmarm+/kernel/drivers/net/wl/wl.ko`. No driver, calibration data, regulatory setting or radio power setting has been modified.
- BusyBox, OpenSSL, dnsmasq, Dropbear/SSH and HTTP service versions have not yet been individually confirmed.
- Init scripts, default service exposure, ELF dependencies, kernel configuration and vendor kernel patches have not yet been audited.
- The exact 1.0.5.128 GPL source archive has not yet been obtained and compared with the firmware.

The official NETGEAR GPL index lists R6400v2 firmware 1.0.5.128 in the version list. On the rendered index, however, this particular version appears as plain text rather than a clickable download link (unlike several neighboring model/version entries). This confirms that NETGEAR documents the version in its GPL index, but it does not by itself prove that a downloadable archive is currently linked or accessible. A community technical write-up documents the archive naming convention for an older R6400v2 release (`R6400v2-V1.0.4.120_10.0.91_src.zip`); applying that naming pattern to 1.0.5.128 yields only an unverified candidate URL, not a confirmed download. Source acquisition therefore remains open.
- No firmware bytes have been modified, no custom image has been built, and nothing has been flashed.

## Next technical steps

1. Inspect the extracted inventory and version-string output to identify exact userland binaries and libraries.
2. Confirm component versions from executable metadata, embedded strings and package/build records; do not infer versions from filenames alone.
3. Review init scripts and service configuration for unnecessary network listeners, unsafe defaults and exposed management paths.
4. Identify ELF architecture, ABI and dynamic dependencies before considering replacement binaries.
5. Obtain the exact 1.0.5.128 GPL source and compare kernel configuration, vendor patches and Broadcom driver build details.
6. Map confirmed component versions and source code to applicable vulnerabilities, accounting for vendor backports.
7. Propose narrowly scoped changes first. Preserve the stock kernel, proprietary Broadcom driver and NETGEAR web UI unless source/toolchain evidence supports a safe alternative.

## Root filesystem extraction — completed 2026-12-05

A reproducible GitHub Actions run successfully downloaded the official NETGEAR 1.0.5.128 package, verified the extracted CHK SHA-256 against the supplied baseline, carved the SquashFS partition, and extracted the filesystem with `unsquashfs`.

Confirmed extraction results:

- CHK SHA-256: `9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4` (exact baseline match).
- SquashFS SHA-256: `eb3757e39b1a95e6999469ca874257b5ae7879b11adfcfff6b28ce7a9e8d6461`.
- SquashFS: 4.0, XZ, 128 KiB blocks, 1,827 inodes, 153 fragments, 2 xattr IDs.
- Extracted tree: 1,435 regular files and 287 symbolic links.
- Expanded extracted tree occupies approximately 147 MiB.
- Proprietary Broadcom wireless module is present at `lib/modules/2.6.36.4brcmarm+/kernel/drivers/net/wl/wl.ko`, size approximately 4.4 MiB. This confirms why replacing the kernel/platform stack is a high-risk route.
- The root filesystem contains a 17 MiB `www` tree, 21 MiB `opt/bit/bitdefender.tar`, and large vendor libraries including `libreadycloud.so` and `rclibrary.so`. Their purpose and versions still require inspection.

The successful extraction artifact is attached to GitHub Actions run:
https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47491953841

Artifact name: `r6400v2-1.0.5.128-rootfs-analysis` (retention 14 days). It contains the extracted rootfs archive, file inventory, file-type report, superblock metadata and version-string scan.

## Important analysis caveat

The first two extraction attempts failed because the initial parser used `lzma.decompress()` on a padded LZMA payload and a later workflow checkout did not yet contain the corrected script. The corrected parser now uses `LZMADecompressor` and validates the declared uncompressed kernel length. The successful run is the one above, at commit `e9f7c278b4ac15e58c458ddc92b3121575ad2a23`.

The GPL source archive has not yet been downloaded or audited. No component has been patched and no flashable firmware has been built.


## GPL archive URL probe — 2026-12-05

A candidate URL was constructed from the documented R6400v2 GPL archive naming pattern:
`https://www.downloads.netgear.com/files/GPL/R6400v2-V1.0.5.128_10.0.104_src.zip`

This exact URL was probed through the available web retrieval interface, but the interface returned an internal access error. That result is inconclusive: it does not establish whether the file exists, is missing, or is blocked from retrieval. Exact archive availability therefore remains unverified. Do not treat the candidate as a confirmed download link.

The official GPL index still lists R6400v2 1.0.5.128, but renders the version as plain text without a visible link. The older 1.0.4.120 archive pattern is documented by a community write-up. No source archive has been downloaded, unpacked or compared.

The next safe step is to obtain a definitive HTTP status and content length for the candidate URL from a normal download-capable environment, then verify the archive contents and checksums before relying on it.


## Vendor security-advisory cross-check — 2026-12-05

A review of NETGEAR's published advisories identified the following model-level fixes relevant to R6400v2. This is a release-threshold comparison only; it is not proof that every fix is present in the extracted 1.0.5.128 binaries.

| Advisory | NETGEAR-stated R6400v2 fixed version | Status relative to analyzed 1.0.5.128 |
|---|---:|---|
| PSV-2021-0204 / CVE-2021-40847, remote code execution | 1.0.4.120 | Later version; patch expected, binary/source verification pending |
| PSV-2021-0128, post-authentication stack overflow | 1.0.4.118 | Later version; patch expected, verification pending |
| PSV-2021-0035, security misconfiguration | 1.0.4.118 | Later version; patch expected, verification pending |
| PSV-2021-0325 / CVE-2022-27645, information disclosure | 1.0.4.126 | Later version; patch expected, verification pending |
| PSV-2021-0263, pre-authentication command injection | 1.0.4.122 | Later version; patch expected, verification pending |
| PSV-2020-0596, stored XSS | 1.0.4.126 | Later version; patch expected, verification pending |
| June 2026 advisory CVE-2026-9210, authenticated administrator can modify router software/functionality | 1.0.4.128 (EoS) | 1.0.5.128 is numerically later, but source/binary patch presence is not yet verified |
| June 2026 advisory CVE-2026-0417, authenticated administrator can tamper with router integrity | 1.0.4.128 (EoS) | 1.0.5.128 is numerically later, but source/binary patch presence is not yet verified |

The June 2026 advisory explicitly lists R6400v2 for both CVE-2026-9210 and CVE-2026-0417 and lists 1.0.4.128 as its fixed version while marking the model End-of-Support. It does not list 1.0.5.128 as a separate fixed version. Therefore, do not claim either CVE is confirmed in 1.0.5.128, and do not claim the 1.0.5.128 image contains the fixes until the relevant handler/code paths are compared.

NETGEAR's 1.0.5.128 release note itself only says that the release addresses security vulnerabilities; it does not enumerate CVEs. The advisories above establish useful audit targets, especially the web-management/input-validation code. Exact source archive acquisition and code-level comparison remain blockers.

A community report dated 2025-01-27 describes intermittent WAN connectivity after upgrading to 1.0.5.128. This is one user report, not a confirmed firmware defect or reproducible test result; retain it only as a regression-test scenario for WAN reconnect/DHCP/PPPoE stability.

No advisory threshold comparison replaces component-version inspection or a test on the target hardware.
