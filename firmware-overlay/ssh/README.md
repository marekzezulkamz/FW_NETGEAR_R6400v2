# Router SSH overlay (inactive template)

Nothing in this directory is installed or enabled by the current firmware build. It is an integration contract for the R6400v2 1.0.5.128 baseline, not a ready-to-run init script.

## Intended runtime

- Server: Dropbear, exact binary built against the verified vendor-compatible toolchain.
- Account: router's existing administrative root account; no new default password.
- Authentication: public keys only (`dropbear -s`); authorized keys must be writable only by root.
- Forwarding: disabled in daemon options (`-j -k`).
- Listener: exact LAN management IPv4 address and configured TCP port; never wildcard bind.
- Firewall: explicit WAN/guest/DMZ deny and LAN-only allow, installed before daemon start.
- Default: disabled, including after factory reset.
- UI: enable/disable only through the authenticated existing NETGEAR UI/CGI path.

## Required facts before writing an active init script

1. Confirm Dropbear version and configure options against the firmware's libc and kernel ABI.
2. Confirm LAN/WAN/guest/DMZ interface names and LAN management address acquisition.
3. Map firewall initialization and shutdown order; confirm iptables syntax/features present in the stock image.
4. Map the authenticated UI/CGI configuration path and persistence mechanism.
5. Confirm the root account, shell, home directory, key path, filesystem writability, entropy source and host-key persistence.
6. Confirm the daemon can bind to the LAN address before it is exposed and that firewall rules fail closed.

Do not copy this directory into a live rootfs until all six items are verified. No active service registration is supplied intentionally.
