#!/usr/bin/env bash
set -euo pipefail

ROOTFS="${1:?usage: audit_urlfilter_kernel.sh ROOTFS OUTPUT_DIR}"
OUT="${2:?usage: audit_urlfilter_kernel.sh ROOTFS OUTPUT_DIR}"
mkdir -p "$OUT"
OBJDUMP="${ARM_OBJDUMP:-arm-linux-gnueabi-objdump}"
READELF="${ARM_READELF:-arm-linux-gnueabi-readelf}"

MODULE_DIR="$ROOTFS/lib/modules/2.6.36.4brcmarm+/kernel/lib"
ACOS="$MODULE_DIR/acos_nat.ko"
HTTP="$MODULE_DIR/nf_conntrack_http.ko"
GUSTER="$MODULE_DIR/guster.ko"
DNSHIJACK="$MODULE_DIR/br_dns_hijack.ko"

for tool in "$OBJDUMP" "$READELF"; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing ARM binutils tool: $tool"; exit 2; }
done

{
  echo "R6400v2 stock URL filter kernel module audit"
  echo "No module executed; static ELF/symbol/disassembly only."
  for module in "$ACOS" "$HTTP" "$GUSTER" "$DNSHIJACK"; do
    echo
    echo "===== $module ====="
    if [[ ! -f "$module" ]]; then
      echo "MISSING"
      continue
    fi
    sha256sum "$module"
    "$READELF" -h "$module" | grep -E 'Class:|Data:|Machine:|Flags:' || true
    echo "-- URL/HTTP related symbols --"
    "$READELF" -Ws "$module" | grep -Ei 'HTTP|URL|extract_url|conntrack|inspect|packet|host|tls|ssl|https' || true
    if [[ "$(basename "$module")" == "guster.ko" || "$(basename "$module")" == "br_dns_hijack.ko" ]]; then
      full="$OUT/$(basename "$module").full.asm"
      "$OBJDUMP" -drwC "$module" > "$full" 2>&1 || true
      echo "-- full disassembly saved: $full --"
    fi
    echo "-- selected function disassembly --"
    for symbol in \
      FW_HTTPURLFilterInspect FW_HTTPURLFilterInspect2 \
      Nat_HTTPURLFilterProcessOutPacket Nat_HTTPURLFilterProcessOutPacket2 \
      Nat_HTTPURLFilterInitialize extract_url \
      nf_conntrack_http_init nf_conntrack_http_fini; do
      dump="$OUT/$(basename "$module").${symbol}.asm"
      "$OBJDUMP" -drwC --disassemble="$symbol" "$module" > "$dump" 2>&1 || true
      if grep -qE '^[[:xdigit:]]+ <|^[[:space:]]*[[:xdigit:]]+:' "$dump"; then
        echo "### $symbol"
        sed -n '1,180p' "$dump"
      else
        rm -f "$dump"
      fi
    done
    "$OBJDUMP" -t "$module" | grep -Ei 'HTTP|URL|extract_url|conntrack|inspect|packet|host|tls|ssl|https' || true
  done
} | tee "$OUT/urlfilter-kernel-audit.txt"

shopt -s nullglob
ASM_FILES=("$OUT"/*.asm)
if (( ${#ASM_FILES[@]} )); then
  tar -czf "$OUT/urlfilter-kernel-disassembly.tar.gz" "${ASM_FILES[@]}"
else
  tar -czf "$OUT/urlfilter-kernel-disassembly.tar.gz" --files-from /dev/null
fi
