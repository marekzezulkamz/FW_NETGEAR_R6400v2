#!/bin/sh
# Static inspection only; does not execute target binaries.
set -eu

: "${STAGING_DIR:?Set STAGING_DIR to the Dropbear staging directory}"
: "${OUT_FILE:?Set OUT_FILE to the report output path}"

if ! command -v readelf >/dev/null 2>&1; then
    echo "ERROR: readelf is required (use the matching cross-binutils if possible)" >&2
    exit 2
fi
if [ ! -d "$STAGING_DIR" ]; then
    echo "ERROR: staging directory not found: $STAGING_DIR" >&2
    exit 2
fi

mkdir -p "$(dirname "$OUT_FILE")"
: > "$OUT_FILE"

found=0
for candidate in \
    "$STAGING_DIR/usr/sbin/dropbear" \
    "$STAGING_DIR/usr/bin/dropbearkey" \
    "$STAGING_DIR/usr/sbin/dropbearkey" \
    "$STAGING_DIR/usr/bin/dropbear"
do
    [ -f "$candidate" ] || continue
    found=1
    {
        echo "===== $candidate ====="
        echo "--- file ---"
        file "$candidate" 2>&1 || true
        echo "--- ELF header ---"
        readelf -h "$candidate" 2>&1 || true
        echo "--- program headers / interpreter ---"
        readelf -l "$candidate" 2>&1 || true
        echo "--- dynamic dependencies ---"
        readelf -d "$candidate" 2>&1 || true
        echo "--- symbol version information ---"
        readelf -V "$candidate" 2>&1 || true
        echo
    } >> "$OUT_FILE"
done

if [ "$found" -eq 0 ]; then
    echo "ERROR: no expected Dropbear binaries found under $STAGING_DIR" >&2
    exit 2
fi

echo "Static ELF report written to: $OUT_FILE"
echo "Compare machine, endianness, ABI, interpreter, NEEDED libraries and symbol versions against verified stock firmware files."
echo "This report does not prove runtime compatibility."
