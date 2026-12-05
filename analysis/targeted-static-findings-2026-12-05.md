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

## 2. Port-443 NAT strings: multiple distinct filtering subsystems exist

The targeted scan found two different mechanisms. They must not be conflated.

### 2.1 Routerlogin-address DNAT templates in stock NAT components

The stock `/sbin/acos_service` and `/usr/lib/libacos_shared.so` contain DNAT command templates for TCP ports 80 and 443, matching only destination addresses `75.2.84.193` and `99.83.191.32`, then DNAT to a variable local destination. Current external DNS information lists those two addresses for `www.routerlogin.net`, the NETGEAR router-login hostname.

Sources:
- DNS/address evidence: https://www.ipaddress.com/website/www.routerlogin.net/ (A records 75.2.84.193 and 99.83.191.32; page updated 2026-10-23).
- NETGEAR R6400v2 manual: https://www.downloads.netgear.com/files/GDC/R6400v2/R6400v2_UM_EN.pdf

However, the strings in `acos_service` are adjacent to commands that load/start the Bitdefender payload, and a related copy appears in `libacos_shared.so` with the `bdbroker-client` identifier nearby. Therefore, the exact purpose is **not yet established**. It may be router-login hostname handling or part of the vendor security/parental-control integration. Disassembly and call-site tracing are required. What is established is that these rules match only two fixed destination IPs, not arbitrary HTTPS destination hosts; they do not prove generic HTTPS URL inspection.

### 2.2 Circle filtering has a separate IP-set redirect path for both HTTP and HTTPS

The stock rootfs includes `/bin/startcircle` (3,618 bytes; SHA-256 `abd764c82b4ac7a1426f0704e019c4e05a011da08bc22b6deb62eb025c17677a`). The script sets `DIR=/mnt/shares/usr/bin`, so its Circle payload is expected from a separate mounted share; the script's presence alone does not prove Circle is installed or active. Static commands in that script show it:
- loads `ip_set.ko`, `xt_set.ko`, and the `ip_set_hash_ip`, `ip_set_hash_net`, `ip_set_hash_ipportip` modules;
- creates a `circleservers` IP set and uses a `filtered` IP set;
- creates `filtered` as `hash:ip,port,ip timeout 60`, matching destination IP, destination port and source/client IP;
- rejects matching TCP connections with TCP reset and drops matching UDP;
- redirects matching TCP port 80 **and** TCP port 443 to a local REDIRECT path;
- redirects LAN UDP/53 to a local resolver; its IPv6 UDP/53 redirect line is commented out;
- sets up Circle service processes and updater scripts, and disables IPv6 forwarding at the end of the script.

The stock image also contains the `ipset` userspace binary (`/bin/ipset`, 385,852 bytes), `ip_set_hash_ip.ko`, `ip_set_hash_ipportip.ko`, `ip_set_hash_net.ko`, other hash-set modules and `skipctf.ko`. Thus the IP-set components referenced by Circle are actually present in the stock rootfs, not just mentioned by the script. This is meaningful evidence that the firmware contains a separate Circle parental-control mechanism capable of acting on IP-set-selected HTTPS connections. It is not evidence that the legacy Block Sites keyword engine does the same thing. IP-based matching also does not identify a hostname when many domains share an IP, and the actual Circle runtime path still needs to be traced/tested.

The Bitdefender archive `/opt/bit/bitdefender.tar` is a 21.2 MB tar payload with 312 regular members. Its embedded scripts create/attach a `GUSTER` chain for TCP 80/443, including IPv4 and IPv6 iptables operations, then start `bdcrashd`, `bdsetter`, `bdexchanged` and `bdcloudd`. Its detailed script/config inventory is in `filtering-payload-audit.txt` in the lab artifact. The exact rule population and runtime activation still need tracing.

### 2.3 Legacy Block Sites remains a distinct HTTP URL-filter path

The `/usr/sbin/httpd` binary contains `FW_HTTPURLFilterInspect*`, `Nat_HTTPURLFilterProcessOutPacket*` and `agApi_fwURLFilter*` symbols. NETGEAR's manual documents keyword/domain entries, 32-entry limit, schedule mode and trusted-IP exception (pages 49–53). A NETGEAR community answer for the R6400 family explicitly describes the legacy Block Sites feature as HTTP-only:
https://community.netgear.com/discussions/home-wifi-routers-general/how-to-block-a-specific-site/1213084/replies/1214051

This matches the HTTP URL-filter function names and the fact that HTTPS encrypts URL paths and page content. The legacy feature should not be assumed to inspect arbitrary HTTPS traffic.



### 2.4 ARM disassembly confirms the legacy URL filter parses plaintext HTTP

The latest read-only ARM disassembly of the exact stock module
`/lib/modules/2.6.36.4brcmarm+/kernel/lib/acos_nat.ko` provides stronger evidence than symbol names alone:

- `FW_HTTPURLFilterInspect` at text address `0x4a08` reads the IPv4/TCP packet payload, checks for an HTTP request method marker, searches the request text, then invokes `Get_URL_Host_String` and compares extracted host/path strings against the configured keyword table using case-insensitive string searches (`acosNat_Stristr`).
- The module's `.rodata.str1.1` contains the literal strings `HOST`, `Host:`, and ` HTTP/1` alongside the HTTP filtering code.
- `extract_url` at `0x60a4` searches a textual HTTP request target, finds the CRLF line ending, and copies the request-target text into a 1 KiB buffer. This is a plaintext HTTP parser, not a TLS record or ClientHello parser.
- `Nat_HTTPURLFilterProcessOutPacket` at `0x557c` and its second variant call the URL-filter inspection path from the outbound TCP packet-processing code. The function also checks the configured trusted-IP exception before applying filtering.
- The module contains no identified TLS ClientHello/SNI parser in this path. The strings and control flow inspected are HTTP request/header parsing; HTTPS payloads are encrypted TLS records and do not contain a plaintext HTTP `Host:` header.

Conclusion: the stock legacy Block Sites keyword/domain feature is **not a general HTTPS filter**. The disassembly directly supports HTTP request inspection, not arbitrary HTTPS hostname/path inspection. Do not attempt to enable HTTPS blocking by simply changing the existing UI flag or keyword list. A separate domain-aware path (e.g. DNS policy enforcement with explicit IPv4/IPv6 and encrypted-DNS limitations) is required. No TLS interception/MITM is justified or needed for the planned design.

The disassembly outputs are preserved in the successful lab artifact from workflow run `47505558624`, artifact `15926482168`; selected files:
- `work/urlfilter-kernel/acos_nat.ko.FW_HTTPURLFilterInspect.asm`
- `work/urlfilter-kernel/acos_nat.ko.Nat_HTTPURLFilterProcessOutPacket.asm`
- `work/urlfilter-kernel/acos_nat.ko.Nat_HTTPURLFilterProcessOutPacket2.asm`
- `work/urlfilter-kernel/acos_nat.ko.extract_url.asm`
- `work/urlfilter-kernel/urlfilter-kernel-audit.txt`


### 2.5 The embedded Bitdefender Guster engine has TLS/SNI inspection capability

The latest inspection of the complete `/opt/bit/bitdefender.tar` payload changes the HTTPS investigation materially:

**Evidence of TLS-aware inspection in the Guster binary**
- `guster/guster` is an ARM EABI5 ELF shared object with its own runtime loader under `guster/runtime/ld.so`.
- Its strings/symbol names include `num_tls_connections`, `num_tls_v1_3_connections`, `num_tls_esni_connections`, `SNI_NOT_SET_IN_CLIENTHELLO`, `guster_on_https_handshake_done`, `guster_on_https_certificate`, `tls_fingerprint`, `tls_anomaly`, `tls_blacklist`, `http_host`, `match_host`, `urlstatus`, and `block_flow`.
- This is strong evidence that Guster understands TLS handshakes and can use visible hostname metadata (including SNI when present). It is not evidence that it can decrypt HTTPS application content or inspect encrypted URL paths. The ESNI counter is not proof of support for modern ECH.
- `etc/jsonrules/bdgusterd/urlstatus.json` defines `urlstatus.*` with action `block_flow`, and notification matching includes `dst_ip` and `http_host`. The Guster `urlstatus.json` maps `$extra.http_host` to the reported domain.
- `guster/guster.yaml` has `urlstatus_enable: true` and `iot_only: true`; the latter is an important scope limitation to investigate.

**Evidence that the R6400v2 stock startup knows about the agent**
- `/sbin/autoconfig_wan_up` is a symlink to the stock `/sbin/acos_service`.
- ARM disassembly of `acos_service` shows the normal router-mode startup calls a helper at `0x16a38`; that helper checks `enable_ap_mode`, stops the Bitdefender agent in AP mode, and in router mode invokes `/opt/bitdefender/bin/bd start` and loads `/lib/modules/2.6.36.4brcmarm+/kernel/lib/guster.ko`.
- The extracted `/opt/bitdefender/bin/bd` shell script creates a `GUSTER` chain for IPv4 and IPv6, attaches TCP ports 80 and 443 to it, and starts `bdgusterd` plus the related services. `guster/scripts/create_chain.sh` uses NFQUEUE and the vendor `ctf_flags` match to send selected packets to the Guster engine.
- The firmware therefore contains more than an unused tarball: the stock startup binary contains a router-mode path that starts the Bitdefender stack and loads its Guster kernel module. Runtime activation on this exact device still needs verification.

**Important restrictions / unresolved compatibility**
- The payload's `etc/storage.data` identifies `app_id=com.netgear.boxlight`, `device_model=phase1`, `partner_id=com.netgear`, and `/global/protection/enabled=0`.
- `etc/updater.conf` names update location `netgear_r7000p_boxlight`; the package may be a shared or product-family payload, and the protection flag is statically disabled in the embedded default data.
- `urlstatus` has `min_subscription_level: basic`; subscription/cloud policy may determine which detection rules are actually delivered.
- We have not proved that the R6400v2 UI exposes a supported way to enable this feature, that the Guster runtime is actually running on a live R6400v2, or that its TLS host detection can enforce arbitrary user-specified domain blocklists without cloud/subscription services.
- Do not copy the Bitdefender package or turn on its global protection flag blindly. Its lifecycle, update behavior, product identity, memory use, kernel hooks, and UI/API contract must be understood first.

**Updated direction:** investigate whether the stock Guster stack can safely provide the HTTPS hostname-blocking engine already desired, while preserving the original UI. Prefer reusing a verified vendor-supported mechanism over writing a new TLS packet inspector. First prove its exact runtime/config path and whether a local custom host/domain policy can be supplied without cloud entitlement. This is still static evidence, not a live router test.


### 2.6 Guster's local policy parser is not yet a ready-made domain deny-list

Further inspection of Guster's embedded strings found a `block_rules` configuration parser and validation messages for runtime rules. In particular, it contains the explicit validation text:

`domain match only supported for domain-only rules with whitelist action`

The same parser lists rule actions such as `whitelist`, `whitelist_reply`, `block`, `suspicious`, and `scan`, and validates a `domain` field. This is a warning against assuming that a local `block_rules` entry with a domain and `action: block` will work. The visible validation message suggests the direct domain matcher is restricted to whitelist rules; exact schema and control flow still need disassembly or source-level confirmation.

The binary also exposes `hosts_stream`, `match_host`, and host/domain caches, but no verified local host-blocklist file or supported config contract has been found yet. The shipped `guster.yaml` does not define a user blocklist. The included `urlstatus` detection rules use `http_host` as report metadata and `block_flow` for cloud/status detections; that is not proof of an arbitrary local hostname deny-list.

The web UI evidence is incomplete too: `www/DashBoard.htm` shows an Armor tile and calls `setArmorState()`, then navigates to `NetgearArmor.htm`; that target page is absent from the extracted `www` directory. The UI contains Armor modal/CSS/string-table remnants and an `armor_enable` server token, but the missing page means a usable local Armor management UI has not been demonstrated.

Practical consequence: Guster is a promising vendor TLS/SNI inspection component, but it is **not yet proven to support the requested local custom domain blocklist**. Continue tracing cloud-delivered detection rules, runtime-rule validation, and the backend NVRAM/CGI contract before considering reuse.

## 3. DNS engine constraint discovered in the stock image

The stock `/usr/sbin/dnsmasq` binary contains the version string `dnsmasq-2.78`. It also contains the exact diagnostic:

`recompile with HAVE_IPSET defined to enable ipset directives`

In dnsmasq's option parser, that diagnostic is inside the `#ifndef HAVE_IPSET` compile-time branch. Its presence in the shipped binary is strong evidence that this build was compiled **without DNS-to-ipset directive support**. The option list extracted from the binary likewise does not advertise `ipset`.

Reference for the conditional in dnsmasq's source: https://fossies.org/linux/dnsmasq/src/option.c (case `LOPT_IPSET`, `#ifndef HAVE_IPSET`).

Practical consequence: the stock Circle/Bitdefender IP-set machinery exists, but do not assume dnsmasq can populate those sets using `ipset=/domain/set`. That would require a separately verified resolver-side helper or a rebuilt compatible dnsmasq. DNS-based sinkhole/domain answers remain a separate possible path; its config injection, IPv6 behavior, cache semantics and startup order still need inspection.


## 4. SSH-related files are likely mDNS service advertisements, not SSH daemons

The rootfs filename search found only:

- `/usr/etc/ssh.service`
- `/usr/etc/sftp-ssh.service`

Their content uses Avahi/mDNS service descriptors:

- service type `_ssh._tcp`, port 22;
- service type `_sftp-ssh._tcp`, port 22.

These XML service records advertise an SSH/SFTP service on the local network; they are not init scripts or SSH server binaries. The initial filename search found no `dropbear`, `sshd` or `authorized_keys` paths. This makes it important to inspect the full service discovery setup and all executable strings before concluding whether any SSH daemon is bundled under a non-obvious name. No working SSH server has been verified.

## 5. GPL source probe

The GitHub Actions workflow tested the candidate exact-version archive:

`https://www.downloads.netgear.com/files/GPL/R6400v2-V1.0.5.128_10.0.104_src.zip`

Result: HTTP 404. The workflow also probed the official-index links for 1.0.4.128, 1.0.4.126 and 1.0.4.120; all returned HTTP 404. No GPL source artifact was uploaded. This proves those tested links are unavailable at present; it does not prove NETGEAR has no source archive elsewhere.

## 6. Next technical steps

1. Review `filtering-deep-audit.txt` from the latest GitHub Actions artifact and record exact offsets/contexts for the URL filter API, config keys and DNAT template.
2. Use ARM-aware `readelf`/disassembly on `/sbin/acos_service` and `/usr/sbin/httpd` to map the string references to call sites and establish whether the 443 DNAT path is solely routerlogin interception.
3. Identify the exact kernel module and packet path used by `Nat_HTTPURLFilterProcessOutPacket`; check whether it parses plaintext HTTP request lines/Host headers or any TLS metadata. Do not infer HTTPS capability from function names alone.
4. Inspect the full CGI/UI forms and NVRAM save/apply path for keyword count, schedule mode and trusted-IP precedence.
5. Inspect `/bin/startcircle` and the Bitdefender archive scripts/configs to distinguish their IP-set/HTTPS handling from legacy Block Sites. The stock `ipset` binary and kernel modules are present, but dnsmasq 2.78 is built without `HAVE_IPSET`; verify resolver config injection and IPv6 behavior before designing DNS-based HTTPS domain blocking.
6. For SSH, inspect Avahi service discovery, startup scripts, all ELF strings and listeners; then determine whether any existing daemon is present before adding Dropbear.
7. Keep new features disabled by default and do not create a flashable image until the image format and recovery path are validated.

## 7. Current status

- Static evidence now identifies the original Block Sites API in `httpd`.
- The observed port-443 DNAT templates match only two fixed addresses currently listed for `www.routerlogin.net`; their exact caller/purpose remains unresolved and they are not proof of general HTTPS URL filtering.
- Existing SSH-named XML files are mDNS service descriptors, not proven daemon components.
- Exact 1.0.5.128 GPL link and the 1.0.4.128 / 1.0.4.126 / 1.0.4.120 fallback links all returned 404.
- Targeted deep audit completed successfully: 97 files had relevant evidence. Circle/Bitdefender payload inspection also completed in run `47505255940`; artifact `r6400v2-1.0.5.128-lab-rootfs`, ID `15926392308`: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47505255940/artifacts/15926392308.
- No custom firmware, active SSH service, HTTPS blocking code, or flashable CHK image exists.
