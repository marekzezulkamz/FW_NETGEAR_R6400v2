#!/usr/bin/env python3
"""Parse a NETGEAR CHK/TRX image and carve out its SquashFS root filesystem."""
import argparse, hashlib, json, lzma, struct
from pathlib import Path

EXPECTED = "9e39f9bbc9294ef7f90506a32679b6bf0a5065f968ed9c08ec0e31948e1501c4"

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("image", type=Path)
    p.add_argument("--out", type=Path, default=Path("work"))
    a=p.parse_args()
    raw=a.image.read_bytes()
    if raw[:4] != bytes.fromhex("2a23245e") or int.from_bytes(raw[4:8],"big") != 0x3a:
        raise SystemExit("Unexpected NETGEAR CHK header")
    if sha(raw) != EXPECTED:
        raise SystemExit("CHK SHA-256 mismatch; refusing to analyze unexpected image")
    trx=0x3a
    if raw[trx:trx+4] != b"HDR0": raise SystemExit("TRX magic missing")
    krel,rrel,_=struct.unpack_from("<III",raw,trx+16)
    koff=trx+krel; roff=trx+rrel
    if raw[roff:roff+4] != b"hsqs": raise SystemExit("SquashFS magic missing at TRX rootfs offset")
    lz=raw[koff:roff]
    expected_kernel=int.from_bytes(lz[5:13],"little")
    kernel=lzma.decompress(lz,format=lzma.FORMAT_ALONE)
    if len(kernel)!=expected_kernel: raise SystemExit("Kernel decompressed size mismatch")
    rootfs=raw[roff:]
    used=struct.unpack_from("<Q",rootfs,40)[0]
    if used > len(rootfs): raise SystemExit("SquashFS bytes_used exceeds carved image")
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"kernel.bin").write_bytes(kernel)
    (a.out/"rootfs.sqfs").write_bytes(rootfs[:used])
    meta={
      "firmware":"NETGEAR R6400v2 1.0.5.128_10.0.104",
      "chk_sha256":sha(raw),"chk_bytes":len(raw),
      "board_id":raw[0x28:0x3a].split(b"\\0",1)[0].decode("ascii","replace"),
      "kernel_offset":koff,"kernel_bytes":len(kernel),"kernel_sha256":sha(kernel),
      "kernel_version":next((s.decode("ascii","replace") for s in kernel.split(b"\\0") if s.startswith(b"Linux version ")),None),
      "rootfs_offset":roff,"rootfs_bytes_used":used,
      "squashfs_inode_count":struct.unpack_from("<I",rootfs,4)[0],
      "squashfs_block_size":struct.unpack_from("<I",rootfs,12)[0],
      "squashfs_compression_id":struct.unpack_from("<H",rootfs,20)[0]
    }
    (a.out/"firmware-metadata.json").write_text(json.dumps(meta,indent=2)+"\\n")
    print(json.dumps(meta,indent=2))

if __name__=="__main__": main()
