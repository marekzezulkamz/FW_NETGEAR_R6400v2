#!/usr/bin/env python3
"""Extract and validate the LZMA kernel payload from a NETGEAR R6400v2 CHK image.

This script does not modify the firmware image or create a flashable image.
"""
from __future__ import annotations

import argparse
import hashlib
import lzma
import struct
from pathlib import Path

EXPECTED_CHK_SHA256 = "9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4"
CHK_HEADER_LEN = 0x3A
TRX_MAGIC = b"HDR0"
SQUASHFS_MAGIC = b"hsqs"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("firmware", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("kernel.bin"))
    parser.add_argument("--skip-known-hash", action="store_true")
    args = parser.parse_args()

    image = args.firmware.read_bytes()
    if image[:4] != bytes.fromhex("2a23245e"):
        raise SystemExit("Not a NETGEAR CHK image (bad magic)")
    if int.from_bytes(image[4:8], "big") != CHK_HEADER_LEN:
        raise SystemExit("Unexpected CHK header length")
    board = image[0x28:0x3A].split(b"\0", 1)[0].decode("ascii", "replace")
    if image[CHK_HEADER_LEN:CHK_HEADER_LEN + 4] != TRX_MAGIC:
        raise SystemExit("TRX HDR0 not found at CHK header end")

    image_hash = sha256(image)
    if not args.skip_known_hash and image_hash != EXPECTED_CHK_SHA256:
        raise SystemExit(f"Input hash mismatch: {image_hash}")

    trx = CHK_HEADER_LEN
    trx_len = int.from_bytes(image[trx + 4:trx + 8], "little")
    kernel_rel, rootfs_rel, _ = struct.unpack_from("<III", image, trx + 16)
    kernel_off = trx + kernel_rel
    rootfs_off = trx + rootfs_rel
    if image[rootfs_off:rootfs_off + 4] != SQUASHFS_MAGIC:
        raise SystemExit("TRX rootfs offset does not point to SquashFS")

    # LZMA-alone stream: 5-byte properties + 8-byte uncompressed size.
    expected_kernel_size = int.from_bytes(image[kernel_off + 5:kernel_off + 13], "little")
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    kernel = dec.decompress(image[kernel_off:rootfs_off], max_length=expected_kernel_size)
    if not dec.eof or len(kernel) != expected_kernel_size:
        raise SystemExit("Kernel LZMA stream did not validate to its declared size")

    # SquashFS v4 superblock: bytes_used is the 64-bit field at byte offset 40.
    squash = image[rootfs_off:]
    inode_count = struct.unpack_from("<I", squash, 4)[0]
    block_size = struct.unpack_from("<I", squash, 12)[0]
    compression = struct.unpack_from("<H", squash, 20)[0]
    bytes_used = struct.unpack_from("<Q", squash, 40)[0]
    if bytes_used > len(squash):
        raise SystemExit("SquashFS bytes_used exceeds available image data")

    args.output.write_bytes(kernel)
    print(f"CHK SHA-256:       {image_hash}")
    print(f"Board string:      {board}")
    print(f"TRX length field:  0x{trx_len:08x}")
    print(f"Kernel offset:     0x{kernel_off:x}")
    print(f"Kernel size:       {len(kernel):,} bytes")
    print(f"Kernel SHA-256:    {sha256(kernel)}")
    print(f"Rootfs offset:     0x{rootfs_off:x}")
    print(f"SquashFS bytes:    {bytes_used:,}")
    print(f"SquashFS inodes:   {inode_count:,}")
    print(f"SquashFS block:    {block_size:,} bytes")
    print(f"SquashFS codec ID: {compression} (4 = XZ)")
    print(f"Kernel output:     {args.output}")


if __name__ == "__main__":
    main()
