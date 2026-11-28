#!/usr/bin/env python3
"""Synchronize the canonical comparison tools into a LightUSD checkout."""
import argparse
from pathlib import Path
import shutil
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('lightusd_root', type=Path)
p.add_argument('--check', action='store_true')
a = p.parse_args()
source = Path(__file__).resolve().parent / 'render_compare'
target = a.lightusd_root.resolve() / 'tools/render_compare'
if not (a.lightusd_root / 'src/lightusd-core.hh').exists():
    p.error('lightusd_root must be a LightUSD checkout')
changed = []
files = [(src, src.relative_to(source)) for src in source.rglob('*') if src.is_file()]
material_source = source.parents[1] / 'usd-wg/extensions/materials'
if material_source.is_dir():
    files += [(src, Path('materials') / src.relative_to(material_source))
              for src in material_source.rglob('*') if src.is_file()]
for src, relative in sorted(files, key=lambda pair: str(pair[1])):
    if not src.is_file() or '__pycache__' in src.parts or src.suffix == '.pyc':
        continue
    dst = target / relative
    if not dst.exists() or src.read_bytes() != dst.read_bytes():
        changed.append(str(relative))
        if not a.check:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
print(('Different: ' if a.check else 'Updated: ') + (', '.join(changed) if changed else 'none'))
sys.exit(1 if a.check and changed else 0)
