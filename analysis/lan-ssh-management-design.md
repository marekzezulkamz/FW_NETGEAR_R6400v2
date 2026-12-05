# LAN-only SSH management for R6400v2

Status: design specification only. This is not implemented, built, or tested in firmware.

Target firmware baseline: NETGEAR R6400v2 1.0.5.128_10.0.104.
Candidate development label: 1.0.5.129-lab.

## Confirmed user requirement

Provide SSH access **to the router itself only** from the trusted local network, for example:

```sh
ssh root@192.168.1.1
```

This feature is not an SSH jump host, tunnel broker, port-forwarding feature, or proxy to other LAN devices.

## Security and behavior requirements

1. SSH server is disabled by default after installation and after factory reset.
2. The service is enabled/disabled through the existing authenticated NETGEAR administration UI, subject to confirming a safe integration point.
3. Listen only on the router's LAN management address/interface. Do not listen on WAN, guest, or DMZ interfaces. If interface-specific binding cannot be made reliable, enforce an explicit firewall allow-list and verify it before starting the daemon.
4. Explicitly deny the SSH TCP port on WAN ingress. Do not rely solely on obscurity or a non-standard port.
5. Prefer public-key authentication. No embedded/default password, private key, or shared credential may be shipped.
6. Password authentication, if retained as a fallback, must use the existing router account/password database and be disabled unless its security behavior is verified.
7. No Telnet service and no SSH forwarding/tunneling to other hosts.
8. Keep the configured port constrained to a valid unprivileged or privileged TCP port, validate input server-side, and prevent command injection in UI/CGI handling.
9. Service startup must fail closed: do not expose SSH before LAN/WAN interface classification and firewall policy are ready. Stop the service when disabled.
10. Logging must not disclose credentials or private key material and must not grow without bounds.

## Compatibility gates before implementation

- Inspect the extracted 1.0.5.128 root filesystem for an existing Dropbear binary, version, compile options, linked libraries, init scripts, and SSH host-key handling.
- If Dropbear is absent, determine whether a compatible build can be produced for the exact vendor userland/toolchain and ABI. Do not assume a current upstream Dropbear binary will run on this 2.6.36-era firmware.
- Identify the actual LAN, WAN, guest, and DMZ interface names and the vendor firewall initialization order from source/scripts and runtime-independent static evidence.
- Identify the existing authenticated UI/CGI settings mechanism; do not add a separate unauthenticated configuration endpoint.
- Preserve the original NETGEAR web UI, kernel, Broadcom Wi-Fi driver, calibration data, NVRAM layout, bootloader expectations, and CHK/TRX packaging unless separately justified and validated.

## Required verification (before any flashable candidate)

- Static review of daemon binary, libraries, startup scripts, UI/CGI handlers, and firewall rules.
- Confirm default-off behavior and factory-reset behavior.
- Confirm SSH works from an allowed LAN client.
- Confirm SSH is unreachable from WAN, guest, and DMZ networks.
- Confirm changing the port updates both daemon and firewall consistently.
- Confirm disabling SSH terminates the listener and survives reboot.
- Confirm public-key authentication and rejection of unauthorized keys.
- Confirm no forwarding to other LAN hosts is enabled.
- Regression-test router web administration, LAN, WAN, DHCP, DNS, PPPoE, NAT, Wi-Fi, USB, reboot, and recovery.
- Validate image structure, checksums, flash layout, and recovery path. Do not flash an unverified image.

## Current blockers

- The Dropbear binary/version and runtime dependencies in the extracted image have not yet been verified.
- Interface names, vendor firewall order, and UI integration points have not yet been statically audited.
- No exact-version GPL source archive, matching reproducible toolchain, or flashable custom image has been established.
- The root filesystem analysis capability was temporarily unavailable during the last investigation; no claim of a completed binary audit or runtime test is made.

## Implementation decision

Implement SSH only after the compatibility gates above are met. The user confirmed the scope is direct access to the router only. Do not add SSH client, forwarding, proxy, or jump-host functionality.
