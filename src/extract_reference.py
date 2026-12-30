#!/usr/bin/env python3
"""Phase 1c: extract the needed files of the published reference dataset.

Source: data/raw/zenodo/blatten_clean.zip (Kang et al. 2026, Zenodo 21511788,
CC BY 4.0), downloaded by fetch_data.py. The archive is 13 GB unpacked; only
the files matching config.REF_PATTERNS (about 60 MB) are extracted to data/ref.

Idempotent: files that already exist with the right size are skipped.

Run:  python extract_reference.py
"""
import fnmatch
import shutil
import sys
import zipfile

import config as C


def main():
    if not C.REF_ZIP.exists():
        raise SystemExit(f"{C.REF_ZIP} not found, run fetch_data.py first")
    out_root = C.REF.parent
    done = skipped = size = 0
    with zipfile.ZipFile(C.REF_ZIP) as z:
        for info in z.infolist():
            name = info.filename
            if info.is_dir() or name.startswith("__MACOSX/"):
                continue
            if not any(fnmatch.fnmatch(name, pat) for pat in C.REF_PATTERNS):
                continue
            dest = out_root / name
            if dest.exists() and dest.stat().st_size == info.file_size:
                skipped += 1
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            done += 1
            size += info.file_size
    print(f"extracted {done} files ({size / 1e6:.1f} MB), {skipped} already present, "
          f"target {C.REF}")
    for must in (C.REF_DEPOSIT, C.REF_MISFITS, C.REF_SHALTOP / "m.d", C.REF_SHALTOP / "z.d"):
        print(f"   {'ok     ' if must.exists() else 'MISSING'} {must.relative_to(out_root)}")


if __name__ == "__main__":
    sys.exit(main())
