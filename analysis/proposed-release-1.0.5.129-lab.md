# Proposed custom firmware line — R6400v2

Status: design proposal only. No firmware source or binary has been modified.

## Candidate version label

Use **1.0.5.129-lab** as an internal project label for the first experimental build. This is not a NETGEAR release number and must never be represented as an official release. Do not generate or publish a flashable CHK until all acceptance gates below pass.

## Compatibility invariants

The first custom build should preserve:
- NETGEAR stock web interface and its CGI/backend contracts.
- Existing Broadcom wireless driver `wl.ko`, calibration/NVRAM data, regulatory settings and radio configuration.
- Existing bootloader, kernel ABI, flash layout, CHK/TRX structure and board identity.
- Existing WAN/LAN, VLAN, DHCP, PPPoE, USB/ReadyShare and recovery behavior unless a specific tested fix requires a change.

No wholesale kernel replacement is proposed. The extracted image uses a vendor-built 2.6.36.4 ARM kernel and a proprietary Broadcom wireless module; replacing that stack before obtaining matching source and toolchain would create disproportionate compatibility risk.

## Proposed repair order

### P0 — management-plane security
1. Map every web management route, CGI executable and configuration-changing handler.
2. Check authentication and authorization on every state-changing action, including alternate endpoints and legacy handlers.
3. Check command construction for shell injection; replace shell interpolation with fixed executable paths and argument arrays where source permits.
4. Validate lengths, types, ranges and encoding at the server boundary; reject malformed input rather than silently truncating.
5. Add CSRF protection to state-changing web actions where compatible with the stock UI.
6. Ensure management services bind only to intended LAN interfaces; verify remote administration defaults and firewall rules.

### P1 — userland components
1. Establish exact versions and build options for BusyBox, OpenSSL/TLS, dnsmasq, Dropbear/SSH and HTTP server.
2. Identify vendor backports before assigning CVEs.
3. Update only components with a compatible ARM ABI/toolchain and a demonstrated security or reliability benefit.
4. Preserve required applets, config paths, init behavior and shared-library ABI.

### P2 — reliability and maintainability
1. Audit startup ordering, watchdog behavior, WAN reconnect and DHCP/PPPoE recovery.
2. Add bounded logging and avoid filling persistent flash.
3. Check process supervision, temporary-file handling and permissions.
4. Add regression tests for Wi-Fi 2.4/5 GHz, LAN switching, NAT, DHCP, DNS, USB sharing and reboot recovery.

## Mandatory acceptance gates

A candidate build is not ready to flash until all are true:
- Source provenance and license obligations are documented.
- Reproducible build inputs/toolchain and baseline hashes are recorded.
- CHK/TRX headers, board ID, offsets, partition sizes and checksums validate.
- No unexpected change to kernel, `wl.ko`, calibration or NVRAM defaults.
- Static checks and unit/integration tests pass.
- The image boots in an emulator or equivalent harness where feasible; hardware validation uses a recoverable spare device and documented serial/recovery path.
- Full backup and tested recovery route exist.
- A clean diff against the original image explains every changed byte/partition.

## Current blockers

- The exact 1.0.5.128 GPL archive is listed by NETGEAR's GPL index but is not exposed as a clickable link there. A candidate URL could not be verified by the available web retrieval interface; that is inconclusive, not proof of absence.
- The detailed extracted-rootfs audit is pending. The analysis runtime is temporarily unavailable; do not claim component versions or source-level fixes until the extracted artifact can be inspected.
- No matching source tree, toolchain or reproducible full firmware build has been established.

## Current decision

Proceed with source acquisition and source/binary audit before implementing P0 fixes. The first release target is a narrowly patched stock firmware labelled `1.0.5.129-lab`, not a kernel modernization project. Until the blockers are cleared, there is no safe basis for producing a flashable image.
