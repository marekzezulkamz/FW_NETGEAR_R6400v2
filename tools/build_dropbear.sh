#!/bin/sh
# Build-only helper. It does not install into or modify a firmware image.
set -eu

: "${DROPBEAR_SRC:?Set DROPBEAR_SRC to an unpacked, reviewed Dropbear source tree}"
: "${TARGET_HOST:?Set TARGET_HOST to the exact compiler target from the verified toolchain}"
: "${CC:?Set CC to the matching cross-compiler}"
: "${STAGING_DIR:?Set STAGING_DIR to an empty staging directory}"

if [ ! -f "$DROPBEAR_SRC/configure" ]; then
    echo "ERROR: DROPBEAR_SRC does not contain configure" >&2
    exit 2
fi
if [ ! -x "$CC" ] && ! command -v "$CC" >/dev/null 2>&1; then
    echo "ERROR: cross compiler not found: $CC" >&2
    exit 2
fi

mkdir -p "$STAGING_DIR"
if [ -n "$(find "$STAGING_DIR" -mindepth 1 -print -quit)" ]; then
    echo "ERROR: STAGING_DIR is not empty; use a fresh staging directory" >&2
    exit 2
fi

BUILD_DIR=${BUILD_DIR:-"$PWD/build/dropbear"}
mkdir -p "$BUILD_DIR"
BUILD_DIR=$(CDPATH= cd -- "$BUILD_DIR" && pwd)
DROPBEAR_SRC=$(CDPATH= cd -- "$DROPBEAR_SRC" && pwd)

# Deliberately do not guess CPU flags, libc, ABI, or static-link settings.
# Those must come from the exact NETGEAR-compatible toolchain audit.
CFLAGS=${CFLAGS:-"-Os"}
LDFLAGS=${LDFLAGS:-}
export CC CFLAGS LDFLAGS

cd "$BUILD_DIR"
"$DROPBEAR_SRC/configure" \
    --host="$TARGET_HOST" \
    --prefix=/usr \
    --disable-zlib \
    --disable-syslog \
    --disable-lastlog \
    --disable-utmp \
    --disable-utmpx \
    --disable-wtmp \
    --disable-wtmpx \
    --disable-loginfunc \
    --disable-pututline \
    --disable-pututxline

make clean
make PROGRAMS="dropbear dropbearkey"
make PROGRAMS="dropbear dropbearkey" DESTDIR="$STAGING_DIR" install

echo "Build staged at: $STAGING_DIR"
echo "STOP: inspect ELF architecture, ABI, interpreter, NEEDED libraries and symbol versions before packaging."
