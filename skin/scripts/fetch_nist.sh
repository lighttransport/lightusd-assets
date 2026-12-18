#!/bin/sh
# Fetches the NIST reference data set of human skin reflectance (Barnes, Allen, Tsai, J. Res. NIST 122, 2017,
# doi:10.6028/jres.122.026) into data/nist/ (gitignored). NIST data/works of employees are not copyrighted in
# the US (17 USC 105); NIST asks for attribution and a change notice on derived works: https://www.nist.gov/open/license
set -e
d="$(dirname "$0")/../data/nist"; mkdir -p "$d"
curl -fsSL 'https://opendata.nist.gov/1832_Data_JResNIST_skinrefl%20v3.txt' -o "$d/skinrefl_v3.csv"
echo "wrote $d/skinrefl_v3.csv"
