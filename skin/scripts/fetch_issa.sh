#!/bin/sh
# Fetches the International Skin Spectra Archive (ISSA; Lu et al., Scientific Data 12, 487 (2025),
# doi:10.1038/s41597-025-04857-5; data doi:10.6084/m9.figshare.28228571). The figshare record states no
# licence, so the spreadsheet is not committed: only numbers derived from it (reports/validate_issa.md) are.
set -eu
here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$here/data/issa"
[ -f "$here/data/issa/issa.xlsx" ] || curl -fsSL -m 300 -o "$here/data/issa/issa.xlsx" \
  https://ndownloader.figshare.com/files/52744241
echo "ISSA: $(wc -c < "$here/data/issa/issa.xlsx") bytes"
