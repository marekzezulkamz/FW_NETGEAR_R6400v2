#!/usr/bin/env python3
"""Parse a NETGEAR CHK/TRX image and carve out its SquashFS root filesystem."""
import argparse
import hashlib
import json
import lzma
import struct
from pathlib import Path

EXPECTED = "9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4"
NUL = bytes([0])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--out", type=Path, default=Path("work"))
    args = parser.parse_args()

    raw = args.image.read_bytes()
    if raw[:4] != bytes.fromhex("2a23245e") or int.from_bytes(raw[4:8], "big") != 0x3A:
        raise SystemExit("Unexpected NETGEAR CHK header")
    image_hash = sha(raw)
    if image_hash != EXPECTED:
        raise SystemExit(f"CHK SHA-256 mismatch: {image_hash}")
    trx = 0x3A
    if raw[trx:trx + 4] != b"HDR0":
        raise SystemExit("TRX magic missing")

    kernel_rel, rootfs_rel, _ = struct.unpack_from("<III", raw, trx + 16)
    kernel_offset = trx + kernel_rel
    rootfs_offset = trx + rootfs_rel
    if raw[rootfs_offset:rootfs_offset + 4] != b"hsqs":
        raise SystemExit("SquashFS magic missing at TRX rootfs offset")

    lzma_payload = raw[kernel_offset:rootfs_offset]
    expected_kernel_size = int.from_bytes(lzma_payload[5:13], "little")
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
    kernel = decoder.decompress(lzma_payload, max_length=expected_kernel_size)
    if not decoder.eof or len(kernel) != expected_kernel_size:
        raise SystemExit("Kernel LZMA stream did not validate to declared size")

    rootfs = raw[rootfs_offset:]
    used = struct.unpack_from("<Q", rootfs, 40)[0]
    if used > len(rootfs):
        raise SystemExit("SquashFS bytes_used exceeds carved image")
    squashfs = rootfs[:used]

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "kernel.bin").write_bytes(kernel)
    (args.out / "rootfs.sqfs").write_bytes(squashfs)
    kernel_version = next(
        (item.decode("ascii", "replace") for item in kernel.split(NUL)
         if item.startswith(b"Linux version ")),
        None,
    )
    metadata = {
        "firmware": "NETGEAR R6400v2 1.0.5.128_10.0.104",
        "chk_sha256": image_hash,
        "chk_bytes": len(raw),
        "board_id": raw[0x28:0x3A].split(NUL, 1)[0].decode("ascii", "replace"),
        "kernel_offset": kernel_offset,
        "kernel_bytes": len(kernel),
        "kernel_sha256": sha(kernel),
        "kernel_version": kernel_version,
        "rootfs_offset": rootfs_offset,
        "rootfs_bytes_used": used,
        "rootfs_sha256": sha(squashfs),
        "squashfs_inode_count": struct.unpack_from("<I", rootfs, 4)[0],
        "squashfs_block_size": struct.unpack_from("<I", rootfs, 12)[0],
        "squashfs_compression_id": struct.unpack_from("<H", rootfs, 20)[0],
    }
    (args.out / "firmware-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
