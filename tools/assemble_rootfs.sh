#!/bin/sh
# Assemble a working rootfs tree from the verified stock extraction plus a
# rootfs-relative overlay. This does NOT create a SquashFS/CHK firmware image.
set -eu

if [ "$#" -ne 3 ]; then
  echo "Usage: $0 <extracted-stock-rootfs> <rootfs-overlay-dir> <new-output-dir>" >&2
  exit 2
fi

STOCK_ROOTFS=$1
OVERLAY=$2
OUTPUT=$3

[ -d "$STOCK_ROOTFS" ] || { echo "Missing stock rootfs: $STOCK_ROOTFS" >&2; exit 2; }
[ -d "$OVERLAY" ] || { echo "Missing overlay directory: $OVERLAY" >&2; exit 2; }

STOCK_ROOTFS=$(CDPATH= cd -- "$STOCK_ROOTFS" && pwd)
OVERLAY=$(CDPATH= cd -- "$OVERLAY" && pwd)
mkdir -p "$(dirname "$OUTPUT")"
OUTPUT_PARENT=$(CDPATH= cd -- "$(dirname "$OUTPUT")" && pwd)
OUTPUT="$OUTPUT_PARENT/$(basename "$OUTPUT")"

case "$OUTPUT/" in
  "$STOCK_ROOTFS/"*) echo "Output must not be inside stock rootfs" >&2; exit 2 ;;
esac
[ ! -e "$OUTPUT" ] || { echo "Output already exists; refusing to overwrite: $OUTPUT" >&2; exit 2; }

# Reject absolute or parent-traversing symlinks in the overlay. They could
# otherwise write outside the staging tree when later dereferenced.
if find "$OVERLAY" -type l -print | while IFS= read -r link; do
  target=$(readlink "$link")
  case "$target" in
    /*|../*|*/../*|*/..) echo "Unsafe overlay symlink: $link -> $target" >&2; exit 1 ;;
  esac
done; then
  :
else
  exit 2
fi

mkdir "$OUTPUT"
trap 'rm -rf "$OUTPUT"' HUP INT TERM
cp -a "$STOCK_ROOTFS/." "$OUTPUT/"
cp -a "$OVERLAY/." "$OUTPUT/"

(
  cd "$OUTPUT"
  find . -type f -print0 | sort -z | xargs -0 sha256sum
) > "$OUTPUT.manifest.sha256"

trap - HUP INT TERM
echo "Rootfs tree assembled: $OUTPUT"
echo "File manifest: $OUTPUT.manifest.sha256"
echo "STOP: this is an unpacked rootfs tree, not a flashable NETGEAR CHK image."
