#!/bin/sh
# Build the EXR/knot encoder shared with the physlight converter. Needs $LIGHTRT_ROOT (LightRT checkout).
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
: "${LIGHTRT_ROOT:?set LIGHTRT_ROOT to the LightRT checkout}"
m="$LIGHTRT_ROOT/examples/mtlxrender"
mkdir -p "$here/.cache"
cc -std=c11 -O2 -D_POSIX_C_SOURCE=200809L -DEXR_NO_ZSTD -DEXR_USE_THREADS -I"$m" -I"$m/deps/tinyexr/include" \
   -o "$here/.cache/physlight_encode" "$here/../physlight/tools/physlight_encode.c" "$m/spectrum_fit.c" \
   $(ls "$m"/deps/tinyexr/src/*.c) -lm -pthread
# stack2exr needs the Fourier/HTJ2K writer of the current TinyEXR v3 ($TINYEXR_ROOT; LightRT's vendored copy may be older)
t="${TINYEXR_ROOT:-$m/deps/tinyexr}"
# JPEG XL (lossless / mantissa-quantised EXR compression) needs the plain-C codec in deps/nanojpxl of a current TinyEXR
JXL=""; JXLSRC=""
if [ -d "$t/deps/nanojpxl/src" ]; then JXL="-DEXR_ENABLE_JXL_ENCODE -DEXR_ENABLE_JXL_DECODE -I$t/deps/nanojpxl"; JXLSRC=$(ls "$t"/deps/nanojpxl/src/nanojpxl_*.c); fi
cc -std=c11 -O2 -D_POSIX_C_SOURCE=200809L -DEXR_NO_ZSTD -DEXR_USE_THREADS -I"$t/include" -I"$t/src" -I"$t/deps/math" -I"$t/deps/zstd" $JXL \
   -o "$here/.cache/stack2exr" "$here/scripts/stack2exr.c" $(ls "$t"/src/*.c | grep -v exr_zstd.c) $JXLSRC -lm -pthread
cc -std=c11 -O2 -D_POSIX_C_SOURCE=200809L -DEXR_NO_ZSTD -DEXR_USE_THREADS -I"$t/include" -I"$t/src" -I"$t/deps/math" -I"$t/deps/zstd" $JXL \
   -o "$here/.cache/exrcheck" "$here/scripts/exrcheck.c" $(ls "$t"/src/*.c | grep -v exr_zstd.c) $JXLSRC -lm -pthread
