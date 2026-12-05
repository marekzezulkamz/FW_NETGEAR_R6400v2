# HTTPS-aware site blocking design

Target: NETGEAR R6400v2, stock baseline 1.0.5.128_10.0.104
Branch: feature/lan-ssh-prep
Status: design and investigation scope; no filtering code installed or enabled.

## User requirement

Repair and improve the existing Block Sites feature because its current keyword/URL matching does not reliably block modern HTTPS sites. Preserve the NETGEAR web UI and existing schedule/trusted-host semantics where feasible.

## Confirmed limitation

The R6400v2 manual describes Block Sites as keyword/domain matching (up to 32 entries), with Always/Per Schedule modes and a trusted-IP exception. It does not document HTTPS hostname filtering. NETGEAR support/community material for this product family explicitly describes legacy Block Sites as HTTP-only. HTTPS encrypts URL paths and page content, so a router without TLS interception cannot reliably match full URLs or arbitrary keywords inside encrypted pages.

References:
- R6400v2 manual, Block Sites: https://www.downloads.netgear.com/files/GDC/R6400v2/R6400v2_UM_EN.pdf
- NETGEAR support: https://kb.netgear.com/24053/How-do-I-block-Internet-sites-from-the-router-web-interface
- NETGEAR community response describing HTTP-only limitation: https://community.netgear.com/discussions/home-wifi-routers-general/how-to-block-a-specific-site/1213084

## Proposed compatibility-first behavior

1. Keep the existing Block Sites page and legacy list, but clarify that URL-path/keyword matching applies only where visible (HTTP); do not claim HTTPS path inspection.
2. Add a separate domain-blocking engine for HTTPS-capable domain enforcement:
   - Normalize exact hostnames and optional subdomain matching.
   - Enforce through router-controlled DNS resolution (DNS deny/sinkhole response) and, where technically validated, firewall rules for resolved destination IPs.
   - Prevent simple DNS bypass by optionally forcing LAN DNS to the router; make this behavior explicit and configurable.
   - Support IPv4 and IPv6 consistently or clearly report unsupported paths; never claim coverage while IPv6 bypass remains.
   - Consider encrypted DNS (DoH/DoT), hard-coded resolver IPs, VPNs and ECH as known bypasses. Do not silently break legitimate connectivity.
3. Preserve schedule and trusted-IP exceptions with explicit precedence and tests.
4. Add diagnostics showing which mechanism blocked a request and whether a client bypassed router DNS.

## Technical investigation before implementation

- Inspect the stock Block Sites CGI/backend and identify exactly how its keyword list becomes firewall/proxy rules.
- Inspect dnsmasq version/configuration, init order, resolver path and whether local DNS is authoritative for LAN clients.
- Inspect iptables/ip6tables versions, extensions, chain ordering and existing NAT/filter rules.
- Identify IPv6 forwarding and router advertisements/DHCPv6 behavior.
- Determine whether kernel conntrack/helper support and memory/flash budgets allow safe IP-set enforcement.
- Determine whether HTTPS SNI can be observed in this kernel/network stack; treat ECH and QUIC/HTTP3 as bypass/visibility constraints. Do not rely on TLS interception or install a custom CA.
- Test existing UI semantics: Always, Per Schedule, Never, 32-entry limit, trusted IP, add/delete/clear and reboot persistence.

## Design choices and constraints

- Preferred initial implementation: DNS-based exact-domain blocking using router DNS, with explicit anti-bypass controls and IPv4/IPv6 tests.
- Optional network-layer enforcement may supplement DNS only after safely handling shared CDN IPs; never block a shared CDN address globally based on one hostname.
- SNI inspection may be an optional later layer only if packet visibility and TLS/QUIC behavior are demonstrated on the actual device.
- Do not decrypt TLS, perform MITM, or require client certificate installation.
- No changes to proprietary Broadcom Wi-Fi driver, calibration/NVRAM or bootloader.
- Fail-safe behavior: if the new engine fails, restore the original filtering state rather than accidentally permitting everything or blocking all traffic.

## Acceptance matrix

- HTTPS domain blocked over IPv4 and IPv6 when using router DNS.
- HTTP domain blocked as before.
- Subdomains and exact-host rules behave as documented.
- DNS cache flush / TTL behavior understood and displayed.
- Alternate DNS, DoT, DoH, VPN, QUIC and ECH limitations documented and tested.
- Trusted IP exception and schedule work across both engines.
- LAN DNS, DHCP, PPPoE, NAT, Wi-Fi, guest isolation and admin UI remain functional.
- No shared-CDN collateral blocking.
- Reboot, config save/restore and factory reset behavior verified.
- No TLS interception or client-side CA installation.

## Current state

This file is a design/verification plan only. The stock rootfs has not yet been audited sufficiently to implement this safely. No HTTPS filtering code has been added to the image and no flashable firmware exists.
