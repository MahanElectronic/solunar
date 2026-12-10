#!/usr/bin/env bash
# Cross-compiles this tree for the MahanPi boards (armhf), statically linked:
# the same binary runs on Ubuntu 24.04 and on the old boards' system. On the
# board it goes to /usr/local/bin/solunar (IoTCPlusPlus: os-image/overlay/).
#
#   bash scripts/build-armhf.sh [--out FILE]
#
#   --out FILE   where the binary goes (default: solunar-armhf in the current
#                folder)
#
# Needs make and arm-linux-gnueabihf-gcc (sudo apt install
# gcc-arm-linux-gnueabihf); with qemu-arm-static (sudo apt install
# qemu-user-static) the binary is also run once as a check. No root needed;
# the tree is copied to a temporary folder and built there.
set -euo pipefail

CROSS=arm-linux-gnueabihf
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

die() { echo "error: $*" >&2; exit 1; }
say() { echo "==> $*"; }

OUT=$PWD/solunar-armhf
while (($#)); do
    case $1 in
        --out) OUT=${2:?}; shift 2 ;;
        -h|--help) sed -n '2,/^set -euo/p' "$0" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
        *) die "unknown option: $1 (see --help)" ;;
    esac
done
for tool in make $CROSS-gcc $CROSS-ar; do
    command -v "$tool" >/dev/null || die "$tool is missing (sudo apt install make gcc-$CROSS)"
done
OUT=$(readlink -f "$OUT")

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
tar -C "$ROOT" --exclude=./.git --exclude=./build --exclude=./solunar \
    --exclude='*.a' --exclude='*.o' -c . | tar -x -C "$WORK"

# CC and AR given on the command line reach klib/ and libsolunar/ too.
say "compiling for armhf (static)"
make -C "$WORK" -s CC=$CROSS-gcc AR=$CROSS-ar EXTRA_LDFLAGS=-static >"$WORK/build.log" 2>&1 ||
    { tail -20 "$WORK/build.log" >&2; die "make failed"; }
BIN=$WORK/solunar
[ -x "$BIN" ] || die "make made no solunar binary"
head -c 20 "$BIN" | od -An -tx1 | tr -d ' \n' | grep -q '^7f454c46010101' ||
    die "not a 32-bit little-endian ELF file"
[ "$(od -An -tu2 -j18 -N2 "$BIN" | tr -d ' ')" = 40 ] || die "not an ARM binary"
if $CROSS-readelf -l "$BIN" 2>/dev/null | grep -q 'Requesting program interpreter'; then
    die "the binary is not static"
fi

if command -v qemu-arm-static >/dev/null; then
    say "test run (Bandar Abbas, 2026-12-11)"
    json=$(TZ=UTC qemu-arm-static "$BIN" -f -j -l 27.18 -o 56.27 -d 2026-12-11 -t Asia/Tehran)
    for want in '"high noon":"11:37"' '"transits":["13:32"]' '"lower transits":["01:07"]' \
                '"moon declination":-26.66' '"moon distance":406348'; do
        grep -qF "$want" <<<"$json" || { echo "$json" >&2; die "unexpected output (no $want)"; }
    done
else
    say "qemu-arm-static is missing: the binary is not test-run"
fi

install -m 755 "$BIN" "$OUT"
say "done: $OUT ($(stat -c %s "$OUT") bytes, md5 $(md5sum "$OUT" | cut -d' ' -f1))"
