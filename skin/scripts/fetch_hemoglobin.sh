#!/bin/sh
# Fetches S. Prahl's haemoglobin molar extinction table (Gratzer, Kollias; omlc.org) into
# data/hemoglobin_summary.html (gitignored: redistribution terms not confirmed). skin_optics.py reads it.
set -e
d="$(dirname "$0")/../data"; mkdir -p "$d"
curl -fsSL 'https://omlc.org/spectra/hemoglobin/summary.html' -o "$d/hemoglobin_summary.html"
echo "wrote $d/hemoglobin_summary.html"
