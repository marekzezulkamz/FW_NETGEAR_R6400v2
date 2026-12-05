# AI handoff — NETGEAR R6400v2 custom firmware

Last updated: 2026-12-05  
Repository: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2  
Working branch: `feature/lan-ssh-prep`  
Baseline branch: `main`

This document is the handoff point for another AI agent. Read it together with the linked analysis files before changing anything.

## 1. How to connect to the repository

### Preferred: GitHub connection inside the AI product
1. Sign in to the AI product with the GitHub account that has access to this repository.
2. Enable/connect the GitHub integration (sometimes called GitHub connector or GitHub app).
3. Grant it access to **marekzezulkamz/FW_NETGEAR_R6400v2**. If repository selection is offered, select this repository explicitly.
4. Ask the agent to open the repository and work on branch `feature/lan-ssh-prep`.
5. The agent should verify it can read the repository before attempting any write. For commits, it needs repository Contents: Read and write permission. For Actions inspection it needs Actions: Read; triggering/rerunning workflows requires the relevant Actions write permission.

The exact UI varies by AI product. Do not assume that merely pasting the URL grants access. The user must authorize the GitHub connection.

### Alternative: local Git clone
Use a terminal on a machine where GitHub access is already authenticated:

```bash
git clone https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2.git
cd FW_NETGEAR_R6400v2
git fetch --all --prune
git switch feature/lan-ssh-prep
git pull --ff-only origin feature/lan-ssh-prep
```

For a private repository, HTTPS clone requires an authenticated Git credential manager or a GitHub token supplied securely by the user. Never put a token in a URL, source file, commit, issue, chat transcript, or this handoff document. SSH clone is also possible if the user's SSH key is already registered with GitHub.

### Direct links
- Repository: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2
- Working branch: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/tree/feature/lan-ssh-prep
- Main branch: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/tree/main
- Actions: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions
- Latest successful lab workflow run (run ID `47503663588`): https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47503663588
- Latest lab artifact: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47503663588/artifacts/15925292841

## 2. Project goal and user requirements

Target device: **NETGEAR R6400v2**.  
Exact stock firmware baseline: **1.0.5.128_10.0.104**.  
Original package name: `R6400v2-V1.0.5.128_10.0.104.zip`.

The goal is to investigate and safely improve the stock NETGEAR firmware while retaining:
- the original NETGEAR web administration interface;
- the proprietary Broadcom wireless driver and firmware;
- existing router functions and configuration compatibility.

Do **not** replace the firmware with OpenWrt. Do not spend time on obsolete firmware 1.0.4.128. The user wants work on the exact 1.0.5.128_10.0.104 baseline.

Two requested improvements:
1. Add optional, secure **LAN-only SSH administration to the router itself**.
2. Repair/improve the stock **Block Sites** functionality because legacy URL/keyword blocking is unreliable for modern HTTPS websites.

The user prefers concrete technical progress and autonomous investigation. Ask only when an actual decision or missing user input blocks safe progress. Do not claim background work continues between conversations.

## 3. Verified stock firmware facts

- CHK image size: 47,657,018 bytes.
- CHK SHA-256: `9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4`.
- Board ID: `U12H332T00_NETGEAR`.
- Kernel absolute offset: 86 (`0x56`).
- Kernel size: 5,276,608 bytes.
- Kernel SHA-256: `f97e0ddd9ea910d5aa6a6dcd5926b3667e0b681d3f363d28660269bd8e20fd2e`.
- Kernel: Linux `2.6.36.4brcmarm+`, GCC 4.5.3 / Buildroot 2012.02, build date 2024-09-18.
- Rootfs absolute offset: 2,145,830 (`0x20be26`).
- Rootfs bytes used: 45,507,146.
- Rootfs SHA-256: `eb3757e39b1a95e6999469ca874257b5ae7879b11adfcfff6b28ce7a9e8d6461`.
- Filesystem: SquashFS 4.0, XZ compression, 131,072-byte blocks.
- Expanded root filesystem: about 147 MB, 1,435 regular files and 287 symlinks.
- Broadcom wireless module: `/lib/modules/2.6.36.4brcmarm+/kernel/drivers/net/wl/wl.ko` (about 4.4 MB). Preserve it.
- ABI evidence: ARM EABI5; dynamically linked target programs use `/lib/ld-uClibc.so.0`; target libc path `/lib/libc.so.0`.

These values were extracted from the exact stock image and checked by GitHub Actions. Do not substitute values from another R6400 variant or firmware release.

## 4. Current build and analysis state

Latest workflow run:
- Run ID: `47503663588`
- Commit: `20b2f828722d5d12c8b800454e3dbd33cf468c31`
- Workflow: `.github/workflows/build-lab-rootfs.yml`
- Result: **SUCCESS**.
- Artifact ID: `15925292841`
- Artifact name: `r6400v2-1.0.5.128-lab-rootfs`
- Artifact link: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47503663588/artifacts/15925292841

The run completed the following steps successfully:
- downloaded and verified the exact stock firmware;
- extracted kernel and root filesystem;
- identified target ABI/libc and searched for existing SSH components;
- audited web UI, firewall, DNS and SSH evidence;
- generated a web/firewall audit with 593 evidence records (`work/web-firewall-audit.json`);
- generated runtime component inventory with 25 records (`work/runtime-components-audit.txt`);
- assembled an unchanged stock rootfs plus an empty overlay;
- uploaded the lab rootfs and audit reports.

The conditional GPL-source upload step was **skipped**. This does not, by itself, prove why the candidate archive was unavailable. Inspect the workflow log and exact HTTP/ZIP validation output before concluding whether the archive exists.

The artifact is a **lab rootfs and analysis output**, not a firmware update. The workflow explicitly stops before creating a flashable NETGEAR CHK image.

Earlier successful extraction run:
- https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47491953841
- Artifact name: `r6400v2-1.0.5.128-rootfs-analysis`
- Artifact ID: `15920554163`

Artifacts expire according to GitHub Actions retention. Download them from GitHub while available; do not assume they remain accessible forever.

## 5. Branches and important files

Only these branches were present at the last check:
- `main`: baseline analysis and workflows.
- `feature/lan-ssh-prep`: isolated SSH preparation and HTTPS blocking design. Continue development here.

Important files:
- `.github/workflows/analyze-firmware.yml` — exact stock firmware extraction/analysis.
- `.github/workflows/build-lab-rootfs.yml` — lab rootfs assembly and audit workflow.
- `tools/analyze_firmware.py` — CHK/TRX/SquashFS parser and validation.
- `tools/extract_kernel.py` — kernel extraction helper.
- `tools/inventory_rootfs.py` — rootfs inventory.
- `tools/audit_web_firewall.py` — read-only discovery scanner for Block Sites/web UI/firewall evidence.
- `tools/assemble_rootfs.sh` — copies stock rootfs and applies a rootfs-relative overlay; writes a SHA-256 manifest. It does not create SquashFS or CHK.
- `tools/build_dropbear.sh` — guarded Dropbear cross-build helper; preparation only.
- `tools/audit_dropbear_elf.sh` — ELF inspection helper for a built Dropbear binary.
- `firmware-overlay/ssh/README.md` — intended SSH runtime and safety contract.
- `firmware-overlay/ssh/ssh.conf.example` — default-off example configuration.
- `firmware-overlay/rootfs/.keep` — intentionally empty overlay root.
- `analysis/initial_static_analysis.md` — initial findings.
- `analysis/web-firewall-audit-plan.md` — web/firewall audit plan.
- `analysis/lan-ssh-build-preparation.md` — SSH implementation gates.
- `analysis/https-site-blocking-design.md` — HTTPS domain-blocking design.

Read these files from the working branch before modifying code. Treat the audit scanner output as discovery evidence, not proof that a code path is active.

## 6. SSH requirement — exact interpretation

The user clarified: **"Jen do routeru"** — SSH is for direct administration of the router only, e.g.:

```bash
ssh root@192.168.1.1
```

It is not a request for:
- SSH tunneling to LAN hosts;
- port forwarding;
- a jump host/proxy;
- an SSH client for connecting from the router to other machines.

Desired security properties:
- SSH disabled by default and enabled/configured through the existing authenticated NETGEAR web UI if feasible.
- LAN management interface only; never WAN.
- Bind to the exact LAN management IP, never wildcard `0.0.0.0`.
- Prefer public-key-only authentication; no shared/default password.
- Disable TCP forwarding.
- No Telnet.
- Firewall must deny WAN, guest and DMZ access before the daemon starts.
- Key generation/persistence must use a verified entropy source and safe permissions.
- Factory reset must return SSH to disabled.
- UI disable/stop and reboot persistence must be tested.

Current SSH files are scaffolding only. No Dropbear binary has been compiled or integrated. No active init script, firewall rule or UI/CGI integration has been created. The rootfs overlay is intentionally empty.

The rootfs inventory found service files named `usr/etc/ssh.service` and `usr/etc/sftp-ssh.service`; their contents and whether they start an actual daemon still need inspection. No filenames matching `*dropbear*` were found in the initial inventory. Do not assume the stock firmware has a working SSH daemon until binaries, scripts and listeners are inspected.

Before writing an active service, verify:
- actual interface names and LAN management address behavior;
- firewall implementation, chain order and boot sequencing;
- authenticated web UI/CGI configuration contract;
- root account/shell and authorized_keys path;
- persistent writable storage and reset behavior;
- exact compiler, target flags, uClibc ABI and dynamic dependencies;
- entropy source and host-key generation mechanism.

## 7. HTTPS / Block Sites requirement

The user reports that the stock Block Sites feature does not work reliably for HTTPS sites.

Important technical limitation: without TLS interception, a router cannot see encrypted URL paths, page text or arbitrary keywords inside HTTPS traffic. Do not promise full-URL or page-keyword blocking for HTTPS.

Preferred compatibility-first design:
- retain the NETGEAR UI and legacy behavior where possible;
- add exact hostname/domain blocking through router-controlled DNS;
- decide and document whether subdomains are included;
- preserve schedule and trusted-IP exceptions with explicit precedence;
- optionally force LAN DNS to the router, only after testing and with a clear setting;
- test IPv4 and IPv6; no claim of full protection if IPv6 bypasses;
- document DoH, DoT, hard-coded DNS, VPN, QUIC/HTTP3 and ECH bypass/visibility limitations;
- never globally block shared CDN IPs based on one hostname;
- no TLS MITM and no client CA installation;
- add diagnostics and safe fallback behavior.

No HTTPS filtering code has been added. `analysis/https-site-blocking-design.md` is a design and investigation plan only.

## 8. GPL source and toolchain

Official NETGEAR GPL index:
https://www.downloads.netgear.com/files/GDC/2649_GPLv1.html

It contains a direct anchor for R6400v2 1.0.5.128. The linked candidate URL was probed by GitHub Actions and returned HTTP 404. The workflow is also probing the nearest 1.0.4.128 source archive as a fallback, not as an exact-version source tree. Candidate URL:
`https://www.downloads.netgear.com/files/GPL/R6400v2-V1.0.5.128_10.0.104_src.zip`

The latest workflow's GPL upload step was skipped. Check the job log for the probe's HTTP status and ZIP test result. Do not state that the exact source archive was obtained unless the artifact actually contains it and its contents have been validated.

A matching GPL package/toolchain would materially improve the ability to build against the target's old ARM/uClibc environment. Do not guess compiler flags, target triplet, libc version or static/dynamic linking choices.

## 9. Security research caveat

The stock kernel is old (2.6.36.4 vendor tree). Do not replace it casually. Preserve the proprietary Broadcom driver, wireless firmware, calibration data, NVRAM layout and bootloader.

NETGEAR advisory research has identified historical fixes in releases 1.0.4.118–1.0.4.126 and two 2026 advisories (CVE-2026-9210 / CVE-2026-0417) whose advisory tables list 1.0.4.128 as fixed for R6400v2. Do not infer the status of 1.0.5.128 solely from version numbering. Verify the exact firmware code or vendor source before claiming a vulnerability is fixed or present.

## 10. Mandatory safety rules

1. Never flash the router during analysis or experimentation.
2. Never produce or label an image as flashable until the exact NETGEAR CHK format, board/header fields, checksums, partition layout and recovery path are validated.
3. Do not replace the kernel or Broadcom wireless components without compelling evidence and a tested recovery plan.
4. Keep stock baseline immutable and record hashes for every derived artifact.
5. Make narrow, reviewable commits on `feature/lan-ssh-prep`; do not force-push.
6. Do not merge to `main` or change the default branch without the user's approval.
7. Do not add secrets, keys, passwords, tokens or private configuration to Git.
8. Do not treat static string matches as proof of runtime behavior.
9. Test failure modes, reboot behavior, factory reset, WAN isolation and preservation of existing router functions.
10. Report exactly what was tested, what was not tested, and what remains uncertain.

## 11. Recommended next actions for the next AI

1. Verify the current branch head and read the complete workflow logs for run `47503663588`, especially the GPL probe and the 593-record web/firewall audit summary.
2. Download and inspect artifact `r6400v2-1.0.5.128-lab-rootfs`; extract the audit reports and inspect actual service files, init scripts, binaries, firewall and DNS configuration.
3. Identify the stock `ssh.service` and `sftp-ssh.service` contents and determine whether an SSH daemon exists under a different name/path.
4. Audit dnsmasq, iptables/ip6tables, Block Sites CGI/backend, schedule/trusted-host handling and startup ordering.
5. Resolve the exact GPL archive/toolchain question with evidence.
6. Only after the above, propose minimal implementation patches and add tests. Keep all new functionality inactive by default.
7. Build reproducible lab artifacts first; do not create or flash an unverified firmware image.

## 12. How the user expects collaboration

The user wants the AI to continue from repository state rather than restart the project or ask for information already present here. Avoid repeatedly asking permission for routine read-only analysis. Do not ask the user to repeat the device model, firmware version, SSH scope or requested HTTPS blocking behavior. Ask only for a genuinely necessary decision or permission.

**Current truth:** analysis and preparation files exist; the latest lab workflow succeeded; no custom firmware, no integrated SSH, no HTTPS blocking implementation and no flashable CHK image exist.


## 13. New findings from the 2026-12-05 deep audit

Read [analysis/targeted-static-findings-2026-12-05.md](../analysis/targeted-static-findings-2026-12-05.md).

- `/usr/sbin/httpd` contains the stock URL-filter API symbols (`FW_HTTPURLFilterInspect*`, `Nat_HTTPURLFilterProcessOutPacket*`, `agApi_fwURLFilter*`) and legacy Block Sites NVRAM/UI keys.
- `/sbin/acos_service` contains TCP DNAT templates for ports 80/443 targeting only 75.2.84.193 and 99.83.191.32. Those are currently listed as the A records for `www.routerlogin.net`; the rule is consistent with redirecting the router-login hostname to the local UI, not arbitrary HTTPS site inspection. Confirm the call site by disassembly before stating this as proven.
- `/usr/etc/ssh.service` and `sftp-ssh.service` are Avahi/mDNS XML service advertisements for `_ssh._tcp` and `_sftp-ssh._tcp`, not SSH daemon binaries or init scripts.
- Candidate exact GPL source URL returned HTTP 404.
- New targeted scanner: `tools/audit_filtering_deep.py`; latest workflow run should publish `filtering-deep-audit.txt`.

Latest targeted scanner workflow commit: `2aa28e6c479e5533cae5ca85baabe71275f788dc`. At handoff time run `47504807609` was in progress. Inspect its completion and artifact before relying on its detailed offsets.


### 13.1 Circle / Bitdefender and DNS findings

- The stock rootfs includes `/bin/startcircle`, a Circle Smart Parental Controls boot script. It loads `ip_set.ko`, `xt_set.ko`, several `ip_set_hash_*.ko` modules and `skipctf.ko`; creates IP sets including `filtered`; rejects/drops matching TCP/UDP and redirects matching TCP ports 80 and 443 to a local REDIRECT path. It also redirects LAN UDP/53 to a local resolver path. Its IPv6 UDP/53 redirect line is commented out and the script later sets IPv6 forwarding to 0. This is a separate Circle subsystem, not proof that legacy Block Sites handles HTTPS. Do not enable it as a shortcut.
- The Bitdefender archive `/opt/bit/bitdefender.tar` has 312 regular members. Static strings show a `GUSTER` chain for TCP 80/443 with IPv4 and IPv6 iptables operations. Full script/config inventory is being produced by `tools/audit_filtering_payloads.py` as `filtering-payload-audit.txt`.
- Stock dnsmasq is version `2.78`. Its binary contains the diagnostic `recompile with HAVE_IPSET defined to enable ipset directives`; in dnsmasq source this text is in the `#ifndef HAVE_IPSET` path. Treat stock dnsmasq as built without the DNS `ipset=/domain/set` directive. Do not assume it can feed Circle's IP sets directly.
- `/sbin/acos_service` and `/usr/lib/libacos_shared.so` contain DNAT templates for TCP 80/443 to only 75.2.84.193 and 99.83.191.32 (currently listed as `www.routerlogin.net` A records). These strings are adjacent to Bitdefender/bdbroker references, so exact purpose remains unresolved; do not call them generic HTTPS URL filtering.

### 13.2 Latest workflow artifacts and GPL status

- Targeted deep audit run `47505097655` succeeded. Artifact `r6400v2-1.0.5.128-lab-rootfs`, ID `15925434556`: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47505097655/artifacts/15925434556. It includes `filtering-deep-audit.txt` and `filtering-payload-audit.txt`.
- The official GPL index has a direct anchor for the exact 1.0.5.128 archive, but the linked URL returned HTTP 404. The nearest 1.0.4.128 archive URL also returned HTTP 404.
- Older 1.0.4.126 and 1.0.4.120 archive probes are now being added to the lab workflow. They are fallback reference sources only, not exact-version source trees.
- The older inventory workflow now extracts exactly the SquashFS `bytes_used`, disables xattr restoration, and packages reports outside the directory being archived. Run `47505142993` succeeded; artifact ID `15926521137`: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47505142993/artifacts/15926521137.

## 14. Superseding update — 2026-12-05 afternoon

This section supersedes older workflow/artifact references above where they conflict.

Current working branch head after the latest documentation commit:
- Branch: `feature/lan-ssh-prep`
- Commit: `34b9a7d86cdd855c09feda4dd99fba538ae5297a`
- Parent analysis/build commit: `643910f6bb72abcf9f2cd4f727c575b28827241f`

Latest successful Actions runs for that parent commit:
- Lab rootfs + targeted ARM kernel disassembly: run `47505558624`, artifact ID `15926482168`: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47505558624/artifacts/15926482168
- Stock firmware analysis: run `47505558621`, artifact ID `15927115300`: https://github.com/marekzezulkamz/FW_NETGEAR_R6400v2/actions/runs/47505558621/artifacts/15927115300
- Both jobs completed successfully. The lab artifact contains the disassembly files for `acos_nat.ko`, plus `filtering-deep-audit.txt` and `filtering-payload-audit.txt`. It is still an analysis/rootfs artifact, not a flashable image.

New confirmed static findings (full detail in `analysis/targeted-static-findings-2026-12-05.md`):

1. ARM disassembly of stock `acos_nat.ko` confirms the legacy Block Sites implementation parses plaintext HTTP request/header data (including `Host:` and `HTTP/1`) and calls string matching against the configured URL/keyword table. It is not a generic HTTPS filter and does not parse TLS ClientHello/SNI in that path.
2. The Bitdefender Guster engine embedded in `/opt/bit/bitdefender.tar` is a separate TLS-aware inspection engine. Its ARM binary contains TLS 1.3, ClientHello SNI, HTTPS-handshake, certificate, `http_host`, `urlstatus`, and `block_flow` evidence. The Guster shell scripts route TCP 80/443 through NFQUEUE for IPv4 and IPv6.
3. The stock `acos_service` startup path calls the Bitdefender startup helper in router mode, starts `/opt/bitdefender/bin/bd`, and loads `guster.ko`. AP mode takes a different path and stops the agent. The `bd` script creates the GUSTER iptables chains and starts `bdgusterd` and related services. This proves a vendor startup path exists in the exact R6400v2 firmware; it does not yet prove the engine is running or enforcing rules on a live router.
4. The embedded Bitdefender default storage data has `/global/protection/enabled=0`, `app_id=com.netgear.boxlight`, `device_model=phase1`; its updater config says `netgear_r7000p_boxlight`. The Guster config has `iot_only: true`, `urlstatus_enable: true`; the URL-status rule requires at least `basic` subscription. These are major gating/compatibility questions. Do not flip the protection flag or copy/enable the package blindly.
5. The UI has an Armor dashboard tile and references `NetgearArmor.htm`, but that page is absent from the extracted `www` tree. Treat the UI integration as potentially stale or incomplete until CGI/NVRAM behavior is mapped.

Updated next actions:
- Trace the Guster lifecycle end-to-end in `acos_service`, `bd`, `bdgusterd`, and `guster`: what starts automatically, which flags suppress it, whether its config is downloaded from cloud, and whether it can accept a local domain policy without subscription/cloud access.
- Identify the source/format for Guster's `hosts` / `hosts_stream` policy and the semantics of `iot_only`. Determine whether it can safely block a user-supplied hostname list for all LAN clients.
- Inspect the missing Armor page references, CGI tokens, NVRAM keys (`armor_enable`, `bd_enable_status`, `bd_enabled_target`) and UI status rendering. Do not create a replacement UI until the backend contract is understood.
- Verify Guster's NFQUEUE/kernel dependencies, IPv4/IPv6 rules, CTF acceleration interactions, and memory/CPU footprint before considering reuse.
- Continue SSH work separately: no Dropbear build or SSH integration has been verified; keep SSH disabled by default and LAN-only.
- No router was accessed or flashed. Do not flash; no CHK image is built or validated.

Important distinction: Guster's TLS/SNI capability is a promising discovery, not yet a working custom HTTPS blocklist. The immediate task is to determine whether the vendor engine can be safely repurposed using local policy, rather than implementing a second TLS inspector or assuming DNS-only filtering is the only option.

Additional Guster finding from the same afternoon:
- Guster has a `block_rules` parser, but its binary contains the explicit validation message `domain match only supported for domain-only rules with whitelist action`. Do not assume a local domain rule with `action: block` is accepted. Its shipped `urlstatus` rules appear tied to cloud/status detections, not a proven custom deny-list.
- `guster.yaml` contains `hosts_stream`/host-policy related behavior in the binary, but no verified local blocklist file/schema has been found.
- `www/DashBoard.htm` references the Armor tile and navigates to `NetgearArmor.htm`, but that page is absent from the stock `www` tree. Treat the UI remnants as incomplete until CGI/NVRAM mapping confirms a usable control surface.
- This strengthens the conclusion that Guster's TLS/SNI capability is promising but cannot yet be used as the requested local hostname blocker. See section 2.6 in `analysis/targeted-static-findings-2026-12-05.md`.
