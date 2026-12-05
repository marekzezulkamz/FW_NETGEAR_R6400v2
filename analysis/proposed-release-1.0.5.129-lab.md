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

## Web UI and website-blocking audit — first pass (2026-12-05)

### What is confirmed from the R6400v2 manual

The stock UI exposes separate controls under **ADVANCED > Security**:

- **Block Sites**: keyword/domain list, modes Always or Per Schedule, add/delete/clear operations, maximum 32 entries, and an optional trusted-IP exemption.
- **Block Services**: protocol and port ranges, applied to one IP, an IP range, or all LAN IPs; it shares the schedule with Block Sites.
- **Access Control**: a separate MAC-address-based network admission list. It is not a website filter.
- **Schedule**: days and time window used by both Block Sites and Block Services.

References:
- R6400v2 User Manual, Block Sites / Block Services / trusted IP / schedule: https://www.downloads.netgear.com/files/GDC/R6400v2/R6400v2_UM_EN.pdf (pages 49–53; PDF pages as printed).
- NETGEAR support description of Block Sites: https://kb.netgear.com/24053/How-do-I-block-Internet-sites-on-my-NETGEAR-router-from-the-router-web-interface
- NETGEAR support description of Block Services: https://kb.netgear.com/24054/How-do-I-block-services-from-the-internet-on-my-router-using-the-netgear-genie

### Important limitation / unresolved behavior

The R6400v2 manual describes URL/keyword blocking with examples using `http://`, but it does not explicitly guarantee HTTPS hostname blocking. A newer NETGEAR manual for a different product explicitly says keyword/domain blocking does not work for HTTPS. That is a warning about the legacy feature family, **not proof of the exact R6400v2 1.0.5.128 behavior**. We must test the actual image before claiming HTTPS protection.

Do not describe Block Sites as a modern parental-control/content-filtering system. It may be a legacy HTTP URL/keyword matcher. Modern HTTPS, encrypted DNS (DoH/DoT), IPv6, cached DNS and alternate clients are mandatory bypass tests. Port blocking in Block Services is not a substitute for domain filtering.

### Required binary/source audit of the actual 1.0.5.128 image

Still not verified from the extracted web UI or CGI binaries:
- Actual page assets, form names, JavaScript handlers, endpoints and CGI mapping for Block Sites, Block Services, Schedule and Access Control.
- Server-side parsing and persistence of the keyword list; whether the 32-entry limit is enforced in UI, backend, or both.
- Firewall rule generation and ordering; whether rules are installed on apply, at boot, and after WAN reconnect.
- Whether matching occurs against HTTP Host/URL, DNS responses, destination IPs, or a combination.
- Correct handling of subdomains, case, trailing dots, wildcard-like strings, IPv4/IPv6, trusted IP exemption and schedule transitions.
- Input escaping, command injection, CSRF, authentication/authorization and malformed/oversized entries.
- Whether deleting one entry or clearing the list removes all corresponding runtime rules and persistent configuration.

### Regression test matrix (must be run in an isolated lab)

1. Add one exact domain, apply, reboot, and verify it remains configured and enforced.
2. Test the same site over HTTP and HTTPS; record separately whether each is blocked.
3. Test apex domain, www host, subdomain, mixed-case host, trailing dot, and a keyword appearing in an unrelated hostname/path.
4. Test Always, Never, Per Schedule, day boundary, midnight crossing, time-zone and daylight-saving transitions.
5. Test trusted-IP exemption and confirm it does not exempt other clients.
6. Test 32 entries and the 33rd entry; verify clear/delete updates both persistent config and live enforcement.
7. Test DNS cache, alternate DNS, DoH/DoT, QUIC/HTTP3 and IPv6. Record bypasses rather than claiming success.
8. Test Block Services separately for TCP, UDP, port ranges and each target-IP mode.
9. Confirm settings survive reboot and WAN reconnect without duplicate or stale firewall rules.
10. Verify the management page reports saved state only after the backend has accepted and persisted the change.

### Status

**Documentation-level review completed; implementation-level review and functional tests not yet performed.** The current repository contains the firmware extraction and inventory tools, not the extracted web assets or CGI source. No claim is made that the current firmware successfully blocks HTTPS or that its firewall rules have passed these tests. Do not change the live firmware or flash a candidate on the basis of this first pass.

## Verified manual details — refined findings (2026-12-05)

The official R6400v2 manual provides several implementation-relevant facts:

- The Block Sites UI has three user-visible states/options: **Never**, **Per Schedule**, and **Always** (the procedure explicitly documents Per Schedule and Always; Never is the disabled state shown in the legacy UI family).
- The entry field accepts a **keyword or domain name**, not just a canonical hostname.
- NETGEAR's own example says keyword `XXX` blocks `http://www.badstuff.com/xxx.html`. This is evidence that the feature was designed around matching URL/keyword text; it is not evidence that TLS-encrypted HTTPS requests can be inspected.
- The manual says `.com` can be entered to allow only domains with suffixes such as `.edu` or `.gov`, and a single period `.` blocks all Internet browsing. This broad matching behavior must be treated as intentional legacy behavior and carefully preserved or explicitly changed in any redesigned UI.
- The documented list limit is **32 entries**.
- A change is not effective merely by adding an entry: the user must press **Apply**, after which the manual says keyword blocking takes effect.
- Deleting one entry or clearing the list is followed by **Apply** to save the change.
- The trusted-IP exception is a single fixed IP address.
- Block Sites and Block Services share one schedule. A schedule change can therefore affect both types of filtering.
- Block Services supports predefined services or user-defined TCP, UDP, or TCP/UDP port ranges and target scope of one IP, an IP range, or all LAN IP addresses.

Primary source: official R6400v2 User Manual, Chapter 4, printed pages 49–53:
https://www.downloads.netgear.com/files/GDC/R6400v2/R6400v2_UM_EN.pdf
Relevant extracted manual lines in the web review: 1427–1441 (Block Sites), 1457–1462 (delete/clear), 1464–1504 (service blocking), 1509–1525 (trusted IP), 1526–1544 (shared schedule).

### Concrete compatibility requirements for a replacement Block Sites implementation

1. Preserve the existing form field names, CGI action names, response format and configuration keys until they have been mapped from the actual firmware files.
2. Preserve the existing 32-entry limit in the compatibility layer unless a migration path and storage bounds are proven.
3. Preserve Never / Always / Per Schedule semantics and the shared schedule dependency, or make a deliberate documented change with explicit UI wording.
4. Ensure Add, Delete, Clear and Apply have distinct, deterministic semantics. The displayed list must be reloaded from persisted backend state after Apply; do not treat a client-side row change as proof of enforcement.
5. Validate entry length, character set and count on the server side. Escape values when rendered back into HTML. Never concatenate an untrusted keyword into a shell command.
6. Treat a literal period and suffix-like values as high-impact patterns. Add confirmation text for any future UI redesign, but do not silently change stock semantics in a compatibility patch.
7. Make trusted-IP parsing strict: accept one valid LAN IPv4 address only, require it to be fixed/reserved, and ensure the exception cannot accidentally bypass unrelated firewall protections.
8. Test the common schedule once across both site and service filtering, including time-zone and daylight-saving transitions.
9. Do not promise HTTPS site filtering unless packet-level tests prove the implementation blocks it. If HTTPS/domain filtering is a goal, use a separate design based on enforceable DNS policy and explain bypass limitations (DoH/DoT, VPN, alternate resolvers, IPv6 and hard-coded IPs).
10. Keep the existing web UI appearance and CGI contracts; isolate any new filtering engine behind the existing backend interface.

### Updated conclusion

The manual confirms the legacy feature's documented contract and its limitations as a keyword/domain list with 32 entries and shared scheduling. It does **not** reveal the actual 1.0.5.128 CGI names, JavaScript, firewall chains, matching mechanism or HTTPS behavior. Those remain binary-audit tasks. The next code-level step is to inspect the `/www` assets, CGI executables and firewall/init scripts in the extracted artifact; no implementation claim is made until that inspection is complete.

## LAN-only SSH management — confirmed scope (2026-12-05)

The user confirmed that SSH is required **only for direct administration of the router itself**. Example target: `ssh root@192.168.1.1`.

- No SSH jump-host, client, proxy, port forwarding, or tunneling to other LAN devices.
- SSH disabled by default and explicitly enabled/disabled in the authenticated NETGEAR administration UI.
- Prefer key-based authentication; ship no default credential or private key.
- Bind to LAN management interface/address only; explicitly deny WAN ingress and verify guest/DMZ isolation.
- No Telnet.
- Dropbear is the proposed daemon, but its presence, version, build options, linked libraries, and compatibility with this firmware have **not** yet been verified.
- UI/CGI integration, firewall ordering, service lifecycle, key storage, and persistence must be audited before implementation.

Detailed requirements and acceptance tests: [analysis/lan-ssh-management-design.md](lan-ssh-management-design.md).

This is a confirmed feature requirement, not an implemented feature. No SSH binary or service has been added to the firmware, and no flashable image exists.
