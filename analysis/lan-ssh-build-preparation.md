# LAN-only SSH build preparation

Date: 2026-12-05
Target: NETGEAR R6400v2, stock baseline 1.0.5.128_10.0.104
Development branch: feature/lan-ssh-prep
Status: guarded rootfs assembly stage committed; no Dropbear binary built; no SquashFS/CHK firmware image produced.

## User-confirmed scope

Direct SSH login to the router only (for example `ssh root@192.168.1.1`). No SSH jump host, proxy, client, forwarding, or tunneling to other LAN devices.

## Preparation added

- `tools/build_dropbear.sh`: guarded cross-build helper. Requires an unpacked source tree, exact target triplet, cross compiler, and empty staging directory supplied explicitly. Does not guess CPU flags, libc, ABI, or static linking. Builds only `dropbear` and `dropbearkey`.
- `firmware-overlay/ssh/ssh.conf.example`: default-off configuration contract.
- `firmware-overlay/ssh/README.md`: runtime and integration requirements. No init script is installed or registered yet.
- `tools/assemble_rootfs.sh`: copies an extracted stock rootfs into a fresh staging directory, applies a rootfs-relative overlay, and emits a SHA-256 file manifest. It explicitly does not pack SquashFS or create a CHK image.
- `firmware-overlay/rootfs/`: empty rootfs-relative overlay root. It intentionally contains no active files until target paths and runtime integration are verified.

The daemon runtime is intended to use public-key-only authentication (`-s`) and disable TCP forwarding (`-j -k`). It must bind to the exact LAN management address, not `0.0.0.0`, and the WAN/guest/DMZ firewall policy must be installed before daemon startup.

## Why no active init script yet

The extracted image's exact interface names, firewall chain/order, UI CGI contract, root shell/account details, persistent writable paths, entropy source and existing Dropbear status have not been verified. Writing a live init script before these facts are known risks locking out administration or exposing SSH on WAN. The overlay is therefore deliberately inert.

## Build inputs still required from static audit

- Exact architecture/endianness/ABI and CPU flags from the stock kernel and existing ELF files.
- Exact libc family/version and dynamic loader path.
- Matching compiler, binutils, headers and sysroot, ideally from the exact NETGEAR GPL source package.
- Dropbear source release selected after checking its compatibility with that toolchain and old kernel/userspace.
- Decision on static vs dynamic linking based on size, licensing and actual target runtime.

Dropbear supports cross compilation via its configure `--host` option and can be configured to omit optional facilities. That does not establish compatibility with this particular firmware. The current upstream configure script exposes build options, while the Dropbear project describes embedded/uClibc use; neither substitutes for testing against the R6400v2's actual userspace. References: https://github.com/mkj/dropbear/blob/main/configure and https://www.ucc.gu.uwa.edu.au/~matt/dropbear/dropbear.html

NETGEAR's official 1.0.5.128 page identifies the exact firmware release and download package: https://kb.netgear.com/000066379/R6400v2-Firmware-Version-1-0-5-128

## Acceptance checks before packaging

1. Inspect `file`, ELF headers, interpreter, NEEDED libraries and symbol versions for each staged binary.
2. Confirm no dependency is missing from the stock rootfs; test in an emulator/chroot harness where feasible.
3. Generate host keys only at first boot using a verified entropy source; persist with restrictive permissions.
4. Confirm root authorized_keys handling and reject password authentication.
5. Confirm daemon binds only to LAN management IP and forwarding is disabled.
6. Verify firewall blocks WAN, guest and DMZ; verify rules are applied before daemon starts and removed/updated consistently.
7. Verify UI toggle, port change, reboot persistence, disable/stop behavior and factory-reset default-off.
8. Verify web administration, DHCP, DNS, PPPoE, NAT, Wi-Fi and recovery are unaffected.
9. Rebuild and compare the firmware image; no flashable output until all release acceptance gates pass.

## Current outcome

Rootfs assembly scaffolding is committed on the isolated branch. The assembly script has not yet been executed in this session. No exact GPL source archive or compatible toolchain has been confirmed, no Dropbear binary has been compiled, and no SSH service has been added. No SquashFS or CHK image exists. Do not flash anything from this branch.
