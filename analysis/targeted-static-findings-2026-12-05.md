# R6400v2 1.0.5.128 — targeted static findings (2026-12-05)

Target: NETGEAR R6400v2, firmware 1.0.5.128_10.0.104.  
Branch: `feature/lan-ssh-prep`.  
Scope: read-only static inspection of the exact extracted stock root filesystem. No firmware binary was executed and no router was flashed.

## 1. Legacy Block Sites path is present in the stock web server

The first broad scan of the stock rootfs found these strings in `/usr/sbin/httpd`:

- `FW_HTTPURLFilterInspect`
- `FW_HTTPURLFilterInspect2`
- `Nat_HTTPURLFilterProcessOutPacket`
- `Nat_HTTPURLFilterProcessOutPacket2`
- `agApi_fwURLFilterSetTrustedIp`
- `agApi_fwURLFilterAddKeyword`
- `agApi_fwBlkServGetCnt`
- `agApi_fwBlkServAdd`

It also found the existing UI/config keys:

- `bs_enable_temp`
- `bs_trustedip_enable_temp`
- `bs_trustedip_temp`
- `h_BKS_keyword`
- `fw_bks_block_type`
- `block_allow_trustedip`

This proves the stock web server contains the legacy URL-filter API and configuration path. It does **not** prove the runtime packet-matching behavior by itself. The new targeted report generator is `tools/audit_filtering_deep.py`; the workflow run should produce `filtering-deep-audit.txt` with byte offsets and surrounding strings for these symbols.

## 2. The observed port-443 DNAT strings are not evidence of general HTTPS site filtering

The broad binary scan found in `/sbin/acos_service` a command template matching two destination IPv4 addresses, `75.2.84.193` and `99.83.191.32`, with TCP destination ports 80 and 443 and DNAT to a variable local destination.

Current external DNS information for `www.routerlogin.net` lists exactly those two IPv4 addresses. The same source describes `www.routerlogin.net` as NETGEAR's router login/setup site and reports HTTPS support. NETGEAR's own R6400v2 manual repeatedly directs the user to `www.routerlogin.net` to access the router UI.

Sources:
- DNS/address evidence: https://www.ipaddress.com/website/www.routerlogin.net/ (observed A records 75.2.84.193 and 99.83.191.32; page updated 2026-10-23).
- NETGEAR R6400v2 manual: https://www.downloads.netgear.com/files/GDC/R6400v2/R6400v2_UM_EN.pdf
- Manual's access-control section documents keyword blocking, 32 entries, schedules and trusted-IP exceptions (pages 49–53).

**Interpretation, with a confidence boundary:** the two-address/ports-80-and-443 DNAT template is consistent with intercepting traffic to the routerlogin.net management hostname and redirecting it to the router's local management service. It is not a generic rule that matches arbitrary HTTPS destination hosts, and therefore must not be presented as evidence that the stock Block Sites engine can inspect or block arbitrary HTTPS websites. The exact call site and target variable still need disassembly/control-flow analysis of `acos_service`.

A separate Netgear community answer for the R6400 family explicitly describes the legacy Block Sites feature as HTTP-only:
https://community.netgear.com/discussions/home-wifi-routers-general/how-to-block-a-specific-site/1213084/replies/1214051

That matches the legacy `HTTPURLFilter` naming and the documented limitation that HTTPS encrypts URL paths and page content.

## 3. SSH-related files are likely mDNS service advertisements, not SSH daemons

The rootfs filename search found only:

- `/usr/etc/ssh.service`
- `/usr/etc/sftp-ssh.service`

Their content uses Avahi/mDNS service descriptors:

- service type `_ssh._tcp`, port 22;
- service type `_sftp-ssh._tcp`, port 22.

These XML service records advertise an SSH/SFTP service on the local network; they are not init scripts or SSH server binaries. The initial filename search found no `dropbear`, `sshd` or `authorized_keys` paths. This makes it important to inspect the full service discovery setup and all executable strings before concluding whether any SSH daemon is bundled under a non-obvious name. No working SSH server has been verified.

## 4. GPL source probe

The GitHub Actions workflow tested the candidate exact-version archive:

`https://www.downloads.netgear.com/files/GPL/R6400v2-V1.0.5.128_10.0.104_src.zip`

Result: HTTP 404. The workflow did not upload a GPL source artifact. This proves only that this candidate URL did not resolve to the requested archive; it does not prove that NETGEAR has no matching source package elsewhere.

## 5. Next technical steps

1. Review `filtering-deep-audit.txt` from the latest GitHub Actions artifact and record exact offsets/contexts for the URL filter API, config keys and DNAT template.
2. Use ARM-aware `readelf`/disassembly on `/sbin/acos_service` and `/usr/sbin/httpd` to map the string references to call sites and establish whether the 443 DNAT path is solely routerlogin interception.
3. Identify the exact kernel module and packet path used by `Nat_HTTPURLFilterProcessOutPacket`; check whether it parses plaintext HTTP request lines/Host headers or any TLS metadata. Do not infer HTTPS capability from function names alone.
4. Inspect the full CGI/UI forms and NVRAM save/apply path for keyword count, schedule mode and trusted-IP precedence.
5. Inventory dnsmasq startup arguments, version, config files and IPv6 behavior before designing DNS-based HTTPS domain blocking.
6. For SSH, inspect Avahi service discovery, startup scripts, all ELF strings and listeners; then determine whether any existing daemon is present before adding Dropbear.
7. Keep new features disabled by default and do not create a flashable image until the image format and recovery path are validated.

## 6. Current status

- Static evidence now identifies the original Block Sites API in `httpd`.
- The observed port-443 DNAT rule is tied to the two current routerlogin.net addresses; it is not proof of general HTTPS URL filtering.
- Existing SSH-named XML files are mDNS service descriptors, not proven daemon components.
- Exact GPL archive candidate returned 404.
- A targeted deep-audit script has been added and wired into GitHub Actions; its run result is pending.
- No custom firmware, active SSH service, HTTPS blocking code, or flashable CHK image exists.
