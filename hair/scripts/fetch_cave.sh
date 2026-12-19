#!/bin/sh
# Fetches the CAVE multispectral "skin and hair" hair image (Columbia University, Yasuma, Mitsunaga, Iso,
# Nayar, "Generalized Assorted Pixel Camera", IEEE TIP 2010; "made available to the research community").
# No licence beyond that statement, so the images are not committed: only spectra derived from them
# (reports/validate_cave.md) are. 31 bands 400-700 nm, 16-bit PNG.
set -eu
here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$here/data/cave"
cd "$here/data/cave"
[ -f hairs_ms.zip ] || curl -fsSL -m 300 -o hairs_ms.zip \
  https://cave.cs.columbia.edu/old/databases/multispectral/zip/hairs_ms.zip
unzip -q -o hairs_ms.zip 'hairs_ms/hairs_ms_*.png'
echo "CAVE hairs_ms: $(ls hairs_ms | wc -l) bands"
