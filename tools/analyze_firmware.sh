#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
BASE="https://www.downloads.netgear.com/files"
WORK="$REPO_DIR/work"
mkdir -p "$WORK"
cd "$WORK"

echo "[1/7] Download official NETGEAR 1.0.5.128 firmware"
curl -fL --retry 3 "$BASE/GDC/R6400v2/R6400v2-V1.0.5.128_10.0.104.zip" -o firmware.zip
unzip -o firmware.zip -d firmware >/dev/null
CHK="$(find firmware -maxdepth 1 -name '*.chk' -print -quit)"
test -n "$CHK"
sha256sum "$CHK" | tee firmware.sha256

echo "[2/7] Inspect NETGEAR GPL index (do not assume a source archive is downloadable)"
curl -fL --retry 3 "https://www.downloads.netgear.com/files/GDC/2649_GPLv1.html" -o gpl-index.html
python3 - <<'PY'
s=open('gpl-index.html',encoding='utf-8',errors='replace').read()
p=s.find('R6400v2')
print('R6400v2 index position:',p)
print('HTML around model entry:')
print(s[max(0,p-1500):p+3500])
from html.parser import HTMLParser
class P(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k.lower() == 'href' and v and ('.zip' in v.lower() or 'gpl' in v.lower() or '6400' in v.lower()):
                print('CANDIDATE_HREF:',v)
P().feed(s)
PY
mkdir -p gpl-source
printf "Exact 1.0.5.128 GPL archive has not been verified or downloaded.\\n" > gpl-file-list.txt

echo "[3/7] Identify and extract SquashFS"
python3 - "$CHK" <<'PY'
import sys, struct, hashlib
p=sys.argv[1]
b=open(p,'rb').read()
assert b[:4] == bytes.fromhex('2a23245e')
trx=0x3a
kernel_rel, rootfs_rel, _=struct.unpack_from('<III',b,trx+16)
root=trx+rootfs_rel
assert b[root:root+4] == b'hsqs'
used=struct.unpack_from('<Q',b,root+40)[0]
assert 0 < used <= len(b)-root
squash=b[root:root+used]
open('rootfs.squashfs','wb').write(squash)
print('CHK sha256:', hashlib.sha256(b).hexdigest())
print('rootfs offset:', hex(root))
print('rootfs bytes_used:', used)
print('rootfs sha256:', hashlib.sha256(squash).hexdigest())
PY
unsquashfs -s rootfs.squashfs | tee squashfs-superblock.txt
unsquashfs -no-xattrs -d rootfs rootfs.squashfs >/dev/null
echo "Extracted files: $(find rootfs -type f | wc -l)"

echo "[4/7] Inventory binaries, libraries and services"
find rootfs -type f -print0 | xargs -0 file > file-types.txt
find rootfs -type f \( -name '*.so' -o -name '*.so.*' -o -name 'busybox' -o -name 'httpd' -o -name 'dropbear*' -o -name 'dnsmasq' -o -name 'openssl' -o -name 'wlc' \) -printf '%p %s bytes\n' | sort > component-candidates.txt
grep -RInaE 'OpenSSL|BusyBox|dnsmasq|dropbear|mini_httpd|httpd|Broadcom|wl[0-9]_|CVE-' rootfs/etc rootfs/usr rootfs/bin rootfs/sbin 2>/dev/null > service-strings.txt || true
find rootfs -type f -name '*.ko' -printf '%p %s bytes\n' | sort > kernel-modules.txt

echo "[5/7] Extract kernel and inspect version"
python3 "$SCRIPT_DIR/extract_kernel.py" "$CHK" -o kernel.bin
strings kernel.bin | grep -m 20 -E 'Linux version|gcc version|Buildroot|brcm|Broadcom|Northstar' > kernel-strings.txt || true

echo "[6/7] Source-tree status (source audit blocked until exact GPL archive is obtained)"
printf "No exact-version source tree available; no source build files inspected.\\n" > source-build-files.txt
: > source-version-hits.txt

echo "[7/7] Bundle analysis outputs (never include full rootfs or firmware)"
mkdir -p output
cp firmware.sha256 squashfs-superblock.txt gpl-file-list.txt file-types.txt component-candidates.txt service-strings.txt kernel-modules.txt kernel-strings.txt source-build-files.txt source-version-hits.txt output/
tar -czf reports-and-inventory.tar.gz output
mv reports-and-inventory.tar.gz output/

# Triggered analysis run after workflow registration.
