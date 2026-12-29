# 01 Phase 1: data and volume balance

Closed 29 Dec 2026 with 6/6 acceptance gates.

## Purpose

Prove that the project can be built on free public data, put all surfaces on one grid, and recover the released volume from our own differencing before any solver is written.

## Data sources

| Data | Provider | Access | Size |
|---|---|---|---|
| swissALTI3D 2 m, 98 tiles of 2024 (bare earth, pre-event) | swisstopo STAC, collection ch.swisstopo.swissalti3d | open government data | small |
| swissALTI3D 2025, 8 tiles (kept apart) | same | same | small |
| Surface model 19 May 2025, 0.5 m | swisstopo Rapid Mapping, item ram-2025-05-19t12570000 | open | 145 MB |
| Surface model 30 May 2025, 0.5 m, plus official difference map | item ram-2025-05-30t08090000 | open | |
| Reference reconstruction, Kang et al. 2026 | Zenodo record 21511788 | CC BY 4.0 | 1.29 GB |

Total: 110 files, 2.16 GB, no login and no fee. Every file is logged in data/raw/manifest.json with URL, size and SHA-256.

Second-event candidates probed, not downloaded: Bondo 2017 surface models of 25 Aug, 30 Aug and 5 Sep 2017 exist in the same collection.

## Pipeline

1. `fetch_data.py` queries the STAC API, lists all assets of each item, downloads elevation rasters only.
2. `build_dem.py` resamples everything (area average) to one LV95 grid at 10 m and 5 m, domain E 2624000 to 2633000, N 1136000 to 1143500.
3. Three difference maps:
   - `dod_event` = 30 May minus 19 May (surface vs surface)
   - `dod_total` = 30 May minus swissALTI3D 2024 (surface vs bare earth)
   - `dod_dtm` = swissALTI3D 2025 minus 2024 (bare earth vs bare earth)
4. Zone budget: source box E 2630200 to 2631400, N 1138300 to 1139600, elevation 2400 to 3400 m; deposit = gain below 2400 m; everything above 3400 m is treated as artefact.
5. `plot_dod.py` draws the maps and the balance per 200 m elevation band.

![DEM of difference](phase1_dod.png)

## Results

| Quantity | 10 m | 5 m | Comment |
|---|---|---|---|
| Source zone loss, dod_total | 9.00 Mm3 | 9.05 Mm3 | published 9.3 Mm3 (Kang et al. 2026) |
| Mean elevation of source loss | 2993 m | | |
| Source zone loss, dod_event | 4.36 Mm3 | 4.39 Mm3 | 19 May flight covers 70% of the zone |
| Deposit gain below 2400 m, dod_event | 18.14 Mm3 | 18.37 Mm3 | mean elevation 1784 m |
| Loss inside deposit zone, dod_event | 10.01 Mm3 | 10.36 Mm3 | forest and buildings removed |
| Apparent loss above 3400 m, dod_total | 9.81 Mm3 | 9.83 Mm3 | artefact |
| Apparent gain below 2400 m, dod_total | 149.5 Mm3 | 150.4 Mm3 | forest canopy, not deposit |
| Co-registration, stable terrain | median -0.01 m, NMAD 0.41 m | | |
| Official swisstopo diff minus dod_event | median 0.05 m, NMAD 1.36 m | 0.05 m, 1.23 m | same baseline, pipeline confirmed |

Volume balance by elevation band (5 m grid, Mm3):

| Band [m] | Event loss | Event gain | Total loss |
|---|---|---|---|
| 1200-1400 | 0.00 | 0.00 | 2.18 |
| 1400-1600 | 3.64 | 6.95 | 0.60 |
| 1600-1800 | 4.55 | 2.54 | 0.83 |
| 1800-2000 | 1.69 | 3.94 | 0.44 |
| 2000-2200 | 0.28 | 3.76 | 0.13 |
| 2200-2400 | 0.20 | 1.18 | 0.31 |
| 2400-2600 | 0.41 | 0.36 | 0.17 |
| 2600-2800 | 3.60 | 0.81 | 2.97 |
| 2800-3000 | 0.72 | 0.12 | 0.87 |
| 3000-3200 | 0.02 | 0.02 | 3.48 |
| 3200-3400 | 0.00 | 0.00 | 2.23 |
| 3400-3600 | 0.00 | 0.00 | 0.01 |
| 3600-3800 | 0.00 | 0.00 | 5.38 |
| 3800-4000 | 0.00 | 0.00 | 4.44 |
| sum | 15.10 | 19.68 | 24.05 |

## Acceptance gates

| Gate | Criterion | Result |
|---|---|---|
| T1 manifest integrity | all files present with recorded size | PASS, 110 files |
| T2 pre-event terrain | full coverage, plausible elevations | PASS, 1232 to 3930 m |
| T3 flight coverage | both flights valid at the event centre | PASS |
| T4 co-registration | median below 0.5 m, NMAD below 1.5 m | PASS, -0.01 m / 0.41 m |
| T5 volume balance | order of the published volume | PASS, 14.69 / 19.44 Mm3 |
| T6 zones | source within 0.7 to 1.4 of published, deposit above 0.7 of source, source 500 m above deposit | PASS, 9.00 Mm3 at 2993 m, 18.14 Mm3 at 1784 m |

## Lessons

1. **dsm-diff trap.** The 30 May item holds `dsm-raster.tif` and `dsm-diff.tif`. A filter on "dsm" takes both, the mosaic then replaces elevations by differences. First run reported 16000 Mm3 of loss. Fix: exclude "diff", print the files used.
2. **Two fill values.** Nodata is -3.4e38, but values near +1e37 also occur. Filter by a physical window (-500 to 9000 m).
3. **Surface model vs bare earth.** Forest canopy gives about 150 Mm3 of fake gain against swissALTI3D. Swept forest gives about 10 Mm3 of fake loss in the valley. A centroid-based gate failed for this reason; zone-based gates replaced it.
4. **Artefact above the summit.** Kleines Nesthorn is 3342 m. The 9.8 Mm3 "lost" above 3400 m lie at the flight block edge next to a speckled region.
5. **19 May flight is partial.** It covers 11% of the domain and 70% of the source zone, and part of the rock had already fallen onto the glacier before it. The event map alone underestimates the source by half.
6. **No post-event bare-earth terrain.** The 8 swissALTI3D tiles of 2025 do not cover the event area.
7. **Extract location.** The package unpacks a top-level alpine-hazard-engine directory. Extract it in /nfs/shared/projects, not inside src.

## Decisions for phase 2

- Release mass = loss thickness of dod_total inside the source zone (above the treeline, so no canopy bias).
- Sliding surface in the source zone = 30 May surface. Terrain everywhere else = swissALTI3D 2024.

## Open points

- Deposit gain (18.1 Mm3) is about twice the source (9.0 Mm3). Candidates: entrainment along the path, the dammed Lonza lake surface, intact ice two days after the event. To be checked against the deposit reconstruction in the Zenodo dataset.
- swissALTI3D 2024 and the 30 May flight are a year apart; glacier change and May snow cover are inside the 9.0 Mm3.
- Phase 0 prior-art review.

## Reproduce

```bash
# srv-tesla-bme
cd /nfs/shared/projects/alpine-hazard-engine/src
source ~/alpine-hazard-engine/bin/activate
python fetch_data.py
python build_dem.py
python test_phase1.py
python plot_dod.py
```

## Code

### `config.py`

```python
"""Shared configuration for the Alpine Hazard Engine, phase 1 (data).

All paths and constants live here. Edit this file, not the scripts.
"""
import os
from pathlib import Path

# Project root: the directory that holds src/ and data/.
# Override with AHE_ROOT only for testing.
ROOT = Path(os.environ.get("AHE_ROOT", Path(__file__).resolve().parents[1]))

RAW = ROOT / "data" / "raw"
DEM = ROOT / "data" / "dem"
MANIFEST = RAW / "manifest.json"

# ---------------------------------------------------------------- domain
# Model domain in LV95 (EPSG:2056), metres: Birch glacier / Kleines Nesthorn
# source area, the avalanche path and the Loetschental floor around Blatten.
# Generous on purpose; it is cropped later once the DoD shows the real extent.
BBOX_LV95 = (2624000.0, 1136000.0, 2633000.0, 1143500.0)  # E_min, N_min, E_max, N_max
CRS = "EPSG:2056"

# Grids produced by build_dem.py (cell size in metres).
RESOLUTIONS = (10.0, 5.0)

# ---------------------------------------------------------------- sources
STAC_ROOTS = (
    "https://data.geo.admin.ch/api/stac/v1",
    "https://data.geo.admin.ch/api/stac/v0.9",
)

# Pre-event bare-earth terrain.
ALTI_COLLECTION = "ch.swisstopo.swissalti3d"
ALTI_MAX_YEAR = 2024          # never take a tile flown after the event
ALTI_POST_YEAR = 2025         # tiles of this year are kept apart as "post" candidates
ALTI_PREFERRED_SUFFIX = "_2_2056_5728.tif"     # 2 m GeoTIFF
ALTI_FALLBACK_SUFFIX = "_0.5_2056_5728.tif"    # 0.5 m GeoTIFF

# swisstopo Rapid Mapping flights (collection of special flights).
RAM_COLLECTION = "ch.swisstopo.spezialbefliegungen"
RAM_ITEMS = {
    "pre19": "ram-2025-05-19t12570000",   # 19 May 2025, 9 days before collapse
    "post30": "ram-2025-05-30t08090000",  # 30 May 2025, 2 days after collapse
}
# Items that are only listed (assets printed, nothing downloaded): candidates
# for the second-event transfer test in a later phase.
RAM_PROBE_ONLY = {
    "bondo_2017_08_25": "ram-2017-08-25t08270000",
    "bondo_2017_08_30": "ram-2017-08-30t11240000",
    "bondo_2017_09_05": "ram-2017-09-05t10070000",
}
# An asset is taken as an elevation model if its name has one of these tokens
# and none of the excluded ones.
ELEV_TOKENS = ("dsm", "dtm", "dom", "dgm", "dhm")
ELEV_EXCLUDE = ("hillshade", "relief", "diff")
# swisstopo's own difference product, kept as an independent cross-check.
REFERENCE_SUFFIX = "-dsm-diff.tif"
# Physical value windows; anything outside is fill or resampling garbage.
VALID_Z_M = (-500.0, 9000.0)
VALID_DIFF_M = (-1000.0, 1000.0)


def is_elevation(name):
    n = name.lower()
    return (n.endswith(".tif") and any(t in n for t in ELEV_TOKENS)
            and not any(t in n for t in ELEV_EXCLUDE))

# Reference reconstruction, Kang et al. 2026 (CC BY 4.0), 1.3 GB.
ZENODO_RECORD = "21511788"
FETCH_ZENODO = True

# ---------------------------------------------------------------- analysis
EVENT_CENTER_LV95 = (2628418.0, 1139861.0)  # map centre of the 30 May flight
LOSS_THRESHOLD_M = 5.0     # DoD below -5 m counts as source / erosion
GAIN_THRESHOLD_M = 3.0     # DoD above +3 m counts as deposit
QUIET_BAND_M = 2.0         # |DoD| below this is treated as stable terrain
PUBLISHED_VOLUME_MM3 = 9.3  # mobilised volume, Kang et al. 2026

# ---------------------------------------------------------------- zones
# Read off docs/figures/phase1_dod.png (run of 29 Dec 2026).
# Source: Birch glacier and the Kleines Nesthorn flank (summit 3342 m).
SOURCE_BOX_LV95 = (2630200.0, 1138300.0, 2631400.0, 1139600.0)
SOURCE_ELEV_M = (2400.0, 3400.0)
# Deposit: everything the event map gained below the glacier front.
DEPOSIT_ELEV_MAX_M = 2400.0
# Nothing failed above the Nesthorn summit: "loss" up there is DSM artefact.
ARTEFACT_ELEV_MIN_M = 3400.0
```

### `fetch_data.py`

```python
#!/usr/bin/env python3
"""Phase 1a: download all open input data for the Blatten 2025 case.

Sources (all free, no login):
  1. swissALTI3D tiles (pre-event bare-earth terrain)      -> data/raw/swissalti3d
  2. swisstopo Rapid Mapping elevation models, 19 + 30 May -> data/raw/rapidmapping
  3. Zenodo record of Kang et al. 2026 (reference data)    -> data/raw/zenodo

Idempotent: a file that is already complete is skipped. Every file is logged
in data/raw/manifest.json with URL, size and SHA-256.

Run:  python fetch_data.py
"""
import hashlib
import json
import re
import sys
import time

import requests
from rasterio.warp import transform_bounds

import config as C

S = requests.Session()
S.headers["User-Agent"] = "alpine-hazard-engine/0.1 (research, open data)"


def get_json(url, **params):
    for attempt in range(4):
        r = S.get(url, params=params or None, timeout=60)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
    r.raise_for_status()


def stac_get(path, **params):
    """Try the STAC roots in order; return (json, root_used)."""
    last = None
    for root in C.STAC_ROOTS:
        try:
            return get_json(f"{root}/{path}", **params), root
        except requests.RequestException as e:  # try the next API version
            last = e
    raise SystemExit(f"STAC request failed for {path}: {last}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, manifest, group):
    dest.parent.mkdir(parents=True, exist_ok=True)
    key = str(dest.relative_to(C.RAW))
    head = S.head(url, timeout=60, allow_redirects=True)
    size = int(head.headers.get("Content-Length", 0))
    if dest.exists() and key in manifest and (size == 0 or dest.stat().st_size == size):
        print(f"  skip   {key}")
        return
    print(f"  get    {key}  ({size / 1e6:.1f} MB)")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with S.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    if size and tmp.stat().st_size != size:
        raise SystemExit(f"size mismatch for {url}")
    tmp.rename(dest)
    manifest[key] = {
        "group": group,
        "url": url,
        "bytes": dest.stat().st_size,
        "sha256": sha256(dest),
    }
    save_manifest(manifest)


def load_manifest():
    if C.MANIFEST.exists():
        return json.loads(C.MANIFEST.read_text())
    return {}


def save_manifest(manifest):
    C.RAW.mkdir(parents=True, exist_ok=True)
    C.MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))


# ---------------------------------------------------------------- swissALTI3D
def fetch_swissalti3d(manifest):
    print("[1/3] swissALTI3D (pre-event terrain)")
    w, s, e, n = transform_bounds(C.CRS, "EPSG:4326", *C.BBOX_LV95)
    data, _ = stac_get(
        f"collections/{C.ALTI_COLLECTION}/items",
        bbox=f"{w:.6f},{s:.6f},{e:.6f},{n:.6f}",
        limit=100,
    )
    items = list(data.get("features", []))
    while True:  # follow pagination
        nxt = [l["href"] for l in data.get("links", []) if l.get("rel") == "next"]
        if not nxt:
            break
        data = get_json(nxt[0])
        items += data.get("features", [])

    # item id looks like swissalti3d_2024_2628-1139 : keep newest year <= limit
    best = {}
    post = {}
    seen_years = set()
    for it in items:
        m = re.match(r"swissalti3d_(\d{4})_(\d{4}-\d{4})$", it["id"])
        if not m:
            continue
        year, tile = int(m.group(1)), m.group(2)
        seen_years.add(year)
        if year == C.ALTI_POST_YEAR:
            post[tile] = (year, it)
        if year > C.ALTI_MAX_YEAR:
            continue
        if tile not in best or year > best[tile][0]:
            best[tile] = (year, it)
    if not best:
        raise SystemExit("no swissALTI3D tiles found for the bounding box")
    print(f"  {len(best)} tiles, years available: {sorted(seen_years)}, "
          f"used: {sorted({y for y, _ in best.values()})}")

    print(f"  {len(post)} tiles of {C.ALTI_POST_YEAR} kept apart in swissalti3d_post")
    jobs = [("swissalti3d", v) for _, v in sorted(best.items())] + \
           [("swissalti3d_post", v) for _, v in sorted(post.items())]
    for group, (year, it) in jobs:
        hrefs = [a["href"] for a in it["assets"].values()]
        pick = [h for h in hrefs if h.endswith(C.ALTI_PREFERRED_SUFFIX)] or \
               [h for h in hrefs if h.endswith(C.ALTI_FALLBACK_SUFFIX)]
        if not pick:
            raise SystemExit(f"no GeoTIFF asset in {it['id']}: {hrefs}")
        url = pick[0]
        download(url, C.RAW / group / url.rsplit("/", 1)[1], manifest, group)


# ---------------------------------------------------------------- rapid mapping
def fetch_rapidmapping(manifest):
    print("[2/3] swisstopo Rapid Mapping elevation models")
    for tag, item_id in C.RAM_ITEMS.items():
        it, _ = stac_get(f"collections/{C.RAM_COLLECTION}/items/{item_id}")
        names = {a["href"].rsplit("/", 1)[1]: a["href"] for a in it["assets"].values()}
        print(f"  {tag}: {item_id}, assets:")
        for nm in sorted(names):
            print(f"      {nm}")
        elev = {nm: h for nm, h in names.items() if C.is_elevation(nm)}
        if not elev:
            raise SystemExit(f"no elevation asset recognised in {item_id}; "
                             f"adjust ELEV_TOKENS in config.py")
        for nm, url in sorted(elev.items()):
            download(url, C.RAW / "rapidmapping" / tag / nm, manifest, f"rapidmapping/{tag}")
        for nm, url in sorted(names.items()):
            if nm.endswith(C.REFERENCE_SUFFIX):
                download(url, C.RAW / "rapidmapping" / tag / nm, manifest,
                         f"rapidmapping/{tag}/reference")

    print("  probe only (second-event candidates, nothing downloaded):")
    for tag, item_id in C.RAM_PROBE_ONLY.items():
        try:
            it, _ = stac_get(f"collections/{C.RAM_COLLECTION}/items/{item_id}")
        except SystemExit as e:
            print(f"    {tag}: NOT reachable ({e})")
            continue
        elev = sorted(a["href"].rsplit("/", 1)[1] for a in it["assets"].values()
                      if C.is_elevation(a["href"].rsplit("/", 1)[1]))
        print(f"    {tag}: elevation assets = {elev or 'none'}")


# ---------------------------------------------------------------- zenodo
def fetch_zenodo(manifest):
    print("[3/3] Zenodo reference dataset (Kang et al. 2026)")
    if not C.FETCH_ZENODO:
        print("  disabled in config.py")
        return
    rec = get_json(f"https://zenodo.org/api/records/{C.ZENODO_RECORD}")
    lic = (rec.get("metadata", {}).get("license") or {}).get("id", "?")
    print(f"  licence: {lic}")
    for f in rec.get("files", []):
        url = f["links"]["self"]
        download(url, C.RAW / "zenodo" / f["key"], manifest, "zenodo")


def main():
    manifest = load_manifest()
    fetch_swissalti3d(manifest)
    fetch_rapidmapping(manifest)
    fetch_zenodo(manifest)
    total = sum(v["bytes"] for v in manifest.values())
    print(f"done: {len(manifest)} files, {total / 1e9:.2f} GB, manifest {C.MANIFEST}")


if __name__ == "__main__":
    sys.exit(main())
```

### `build_dem.py`

```python
#!/usr/bin/env python3
"""Phase 1b: build the model grids and the DEM-of-difference (DoD) maps.

For each resolution in config.RESOLUTIONS, on one common LV95 grid:
  dtm_pre    swissALTI3D mosaic, bare earth, before the event
  dsm_pre19  Rapid Mapping surface model, 19 May 2025
  dsm_post   Rapid Mapping surface model, 30 May 2025
  dod_event  dsm_post - dsm_pre19   (surface vs surface: the clean event signal)
  dod_total  dsm_post - dtm_pre     (surface vs bare earth: has vegetation bias)

Outputs in data/dem:
  grid_<res>m.npz       all arrays (float32, NaN = no data) + georeference
  dod_event_<res>m.tif  GeoTIFF for QGIS
  summary.json          volume balance and noise statistics per resolution

Run:  python build_dem.py
"""
import json
import sys

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import reproject

import config as C


def target_grid(res):
    e0, n0, e1, n1 = C.BBOX_LV95
    nx = int(round((e1 - e0) / res))
    ny = int(round((n1 - n0) / res))
    return from_origin(e0, n1, res, res), nx, ny


def warp_to_grid(paths, res, valid=C.VALID_Z_M):
    """Mosaic one or more rasters and resample (area average) to the grid."""
    transform, nx, ny = target_grid(res)
    out = np.full((ny, nx), np.nan, dtype=np.float32)
    if not paths:
        return out
    srcs = [rasterio.open(p) for p in paths]
    try:
        if len(srcs) > 1:
            mos, mtr = merge(srcs, nodata=np.nan, dtype="float32")
            data, src_tr, src_crs, src_nd = mos[0], mtr, srcs[0].crs, np.nan
        else:
            s = srcs[0]
            data = s.read(1).astype(np.float32)
            src_tr, src_crs, src_nd = s.transform, s.crs, s.nodata
            if src_nd is not None and not np.isnan(src_nd):
                data[data == src_nd] = np.nan
                src_nd = np.nan
        # fill values and resampling garbage (seen: -3.4e38 and +1e37)
        data[~((data > valid[0]) & (data < valid[1]))] = np.nan
        reproject(
            source=data, destination=out,
            src_transform=src_tr, src_crs=src_crs or C.CRS, src_nodata=np.nan,
            dst_transform=transform, dst_crs=C.CRS, dst_nodata=np.nan,
            resampling=Resampling.average,
        )
    finally:
        for s in srcs:
            s.close()
    return out


def nmad(x):
    med = np.nanmedian(x)
    return float(1.4826 * np.nanmedian(np.abs(x - med)))


def balance(dod, z, res):
    """Volume balance of one DoD map. Volumes in million m3."""
    cell = res * res
    valid = np.isfinite(dod)
    loss = valid & (dod < -C.LOSS_THRESHOLD_M)
    gain = valid & (dod > C.GAIN_THRESHOLD_M)
    quiet = valid & (np.abs(dod) < C.QUIET_BAND_M)
    out = {
        "valid_fraction": float(valid.mean()),
        "loss_volume_Mm3": float(-np.nansum(dod[loss]) * cell / 1e6),
        "gain_volume_Mm3": float(np.nansum(dod[gain]) * cell / 1e6),
        "loss_area_km2": float(loss.sum() * cell / 1e6),
        "gain_area_km2": float(gain.sum() * cell / 1e6),
        "max_loss_m": float(-np.nanmin(dod)) if valid.any() else None,
        "max_gain_m": float(np.nanmax(dod)) if valid.any() else None,
        "quiet_median_m": float(np.nanmedian(dod[quiet])) if quiet.any() else None,
        "quiet_nmad_m": nmad(dod[quiet]) if quiet.any() else None,
    }
    zz = np.where(np.isfinite(z), z, np.nan)
    for name, mask in (("loss", loss), ("gain", gain)):
        if mask.any():
            w = np.abs(dod[mask])
            out[f"{name}_mean_elev_m"] = float(np.nansum(zz[mask] * w) / np.nansum(w))
        else:
            out[f"{name}_mean_elev_m"] = None
    return out


def zones(g, res):
    """Zone-based budget. g: dict of grids. Volumes in million m3."""
    cell = res * res / 1e6
    z = g["dtm_pre"]
    ny, nx = z.shape
    E = C.BBOX_LV95[0] + (np.arange(nx) + 0.5) * res
    N = C.BBOX_LV95[3] - (np.arange(ny) + 0.5) * res
    EE, NN = np.meshgrid(E, N)
    e0, n0, e1, n1 = C.SOURCE_BOX_LV95
    src = ((EE > e0) & (EE < e1) & (NN > n0) & (NN < n1)
           & (z > C.SOURCE_ELEV_M[0]) & (z < C.SOURCE_ELEV_M[1]))
    dep = (z < C.DEPOSIT_ELEV_MAX_M) & np.isfinite(g["dsm_post"])
    art = z > C.ARTEFACT_ELEV_MIN_M

    def loss(d, m):
        k = m & np.isfinite(d) & (d < -C.LOSS_THRESHOLD_M)
        v = float(-d[k].sum() * cell)
        ze = float((z[k] * -d[k]).sum() / -d[k].sum()) if k.any() else None
        return v, ze

    def gain(d, m):
        k = m & np.isfinite(d) & (d > C.GAIN_THRESHOLD_M)
        v = float(d[k].sum() * cell)
        ze = float((z[k] * d[k]).sum() / d[k].sum()) if k.any() else None
        return v, ze

    out = {}
    for name in ("dod_total", "dod_event", "dod_dtm"):
        d = g[name]
        sv, sz = loss(d, src)
        dv, dz = gain(d, dep)
        out[name] = {
            "source_coverage": float(np.isfinite(d[src]).mean()) if src.any() else 0.0,
            "source_loss_Mm3": sv, "source_mean_elev_m": sz,
            "deposit_gain_Mm3": dv, "deposit_mean_elev_m": dz,
            "deposit_zone_loss_Mm3": loss(d, dep)[0],
            "artefact_loss_Mm3": loss(d, art)[0],
        }
    return out


def write_tif(path, arr, transform):
    with rasterio.open(
        path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1],
        count=1, dtype="float32", crs=C.CRS, transform=transform,
        nodata=np.nan, compress="deflate",
    ) as dst:
        dst.write(arr, 1)


def main():
    C.DEM.mkdir(parents=True, exist_ok=True)
    alti = sorted((C.RAW / "swissalti3d").glob("*.tif"))
    alti_post = sorted((C.RAW / "swissalti3d_post").glob("*.tif"))
    print(f"swissALTI3D {C.ALTI_POST_YEAR} tiles (post candidates): {len(alti_post)}")
    def elev(tag):
        return sorted(p for p in (C.RAW / "rapidmapping" / tag).glob("*.tif")
                      if C.is_elevation(p.name))
    pre19, post = elev("pre19"), elev("post30")
    ref = sorted((C.RAW / "rapidmapping" / "post30").glob("*" + C.REFERENCE_SUFFIX))
    print(f"inputs: {len(alti)} swissALTI3D tiles, {len(pre19)} pre19, {len(post)} post30, "
          f"{len(ref)} swisstopo reference diff")
    for p in pre19 + post:
        print(f"   elevation: {p.name}")
    if not alti or not post:
        raise SystemExit("missing inputs, run fetch_data.py first")

    summary = {"bbox_lv95": C.BBOX_LV95, "published_volume_Mm3": C.PUBLISHED_VOLUME_MM3}
    for res in C.RESOLUTIONS:
        tag = f"{res:g}m"
        transform, nx, ny = target_grid(res)
        print(f"[{tag}] grid {nx} x {ny}")
        dtm_pre = warp_to_grid(alti, res)
        dsm_pre19 = warp_to_grid(pre19, res)
        dsm_post = warp_to_grid(post, res)
        dtm_post = warp_to_grid(alti_post, res)
        dod_dtm = dtm_post - dtm_pre      # bare earth vs bare earth, if 2025 is post-event
        dod_event = dsm_post - dsm_pre19
        dod_total = dsm_post - dtm_pre

        ref_diff = warp_to_grid(ref, res, valid=C.VALID_DIFF_M)

        np.savez_compressed(
            C.DEM / f"grid_{tag}.npz",
            dtm_pre=dtm_pre, dsm_pre19=dsm_pre19, dsm_post=dsm_post,
            dod_event=dod_event, dod_total=dod_total, ref_diff=ref_diff,
            dtm_post=dtm_post, dod_dtm=dod_dtm,
            e_min=C.BBOX_LV95[0], n_max=C.BBOX_LV95[3], res=res,
        )
        write_tif(C.DEM / f"dod_event_{tag}.tif", dod_event, transform)
        write_tif(C.DEM / f"dod_total_{tag}.tif", dod_total, transform)

        summary[tag] = {
            "nx": nx, "ny": ny,
            "dtm_valid_fraction": float(np.isfinite(dtm_pre).mean()),
            "dtm_min_m": float(np.nanmin(dtm_pre)),
            "dtm_max_m": float(np.nanmax(dtm_pre)),
            "event": balance(dod_event, dtm_pre, res),
            "total": balance(dod_total, dtm_pre, res),
        }
        write_tif(C.DEM / f"dod_dtm_{tag}.tif", dod_dtm, transform)
        summary[tag]["dtm_post_valid_fraction"] = float(np.isfinite(dtm_post).mean())
        summary[tag]["zones"] = zones(
            {"dtm_pre": dtm_pre, "dsm_post": dsm_post, "dod_total": dod_total,
             "dod_event": dod_event, "dod_dtm": dod_dtm}, res)
        for k, v in summary[tag]["zones"].items():
            print(f"   zones {k}: source {v['source_loss_Mm3']:.2f} Mm3 "
                  f"(coverage {v['source_coverage']:.2f}), deposit {v['deposit_gain_Mm3']:.2f} Mm3, "
                  f"deposit-zone loss {v['deposit_zone_loss_Mm3']:.2f}, "
                  f"artefact {v['artefact_loss_Mm3']:.2f}")
        # swisstopo's own diff vs ours: tells which baseline they used
        xc = {}
        for name, ours in (("event", dod_event), ("total", dod_total)):
            d = ref_diff - ours
            m = np.isfinite(d)
            xc[name] = ({"cells": int(m.sum()), "median_m": float(np.median(d[m])),
                         "nmad_m": nmad(d[m])} if m.any() else None)
        summary[tag]["reference_minus_ours"] = xc
        print(f"   swisstopo diff minus ours: {xc}")
        ev = summary[tag]["event"]
        print(f"   event DoD: loss {ev['loss_volume_Mm3']:.2f} Mm3, "
              f"gain {ev['gain_volume_Mm3']:.2f} Mm3, "
              f"quiet NMAD {ev['quiet_nmad_m']}")

    (C.DEM / "summary.json").write_text(json.dumps(summary, indent=1))
    print(f"written: {C.DEM / 'summary.json'}")


if __name__ == "__main__":
    sys.exit(main())
```

### `test_phase1.py`

```python
#!/usr/bin/env python3
"""Phase 1 acceptance test: is the open data complete and physically sane?

Six gates. Phase 1 closes only at 6/6.

Run:  python test_phase1.py
"""
import json
import sys

import numpy as np

import config as C

RES_TAG = f"{C.RESOLUTIONS[0]:g}m"
results = []


def check(name, ok, detail):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def main():
    # 1 ---- every downloaded file is present with the recorded size
    if not C.MANIFEST.exists():
        raise SystemExit("no manifest, run fetch_data.py first")
    man = json.loads(C.MANIFEST.read_text())
    bad = [k for k, v in man.items()
           if not (C.RAW / k).exists() or (C.RAW / k).stat().st_size != v["bytes"]]
    groups = {v["group"] for v in man.values()}
    need = {"swissalti3d", "rapidmapping/pre19", "rapidmapping/post30"}
    check("T1 manifest integrity", not bad and need <= groups,
          f"{len(man)} files, {len(bad)} broken, groups {sorted(groups)}")

    summ = json.loads((C.DEM / "summary.json").read_text())[RES_TAG]
    g = np.load(C.DEM / f"grid_{RES_TAG}.npz")
    res = float(g["res"])

    # 2 ---- pre-event terrain covers the whole domain, elevations plausible
    ok = (summ["dtm_valid_fraction"] > 0.99
          and 1000.0 < summ["dtm_min_m"] < 1800.0
          and 3000.0 < summ["dtm_max_m"] < 4100.0)
    check("T2 pre-event DTM", ok,
          f"valid {summ['dtm_valid_fraction']:.3f}, "
          f"z {summ['dtm_min_m']:.0f}..{summ['dtm_max_m']:.0f} m")

    # 3 ---- both flights cover the event centre
    ce, cn = C.EVENT_CENTER_LV95
    j = int((ce - float(g["e_min"])) / res)
    i = int((float(g["n_max"]) - cn) / res)
    win = (slice(max(i - 20, 0), i + 20), slice(max(j - 20, 0), j + 20))
    c19 = float(np.isfinite(g["dsm_pre19"][win]).mean())
    c30 = float(np.isfinite(g["dsm_post"][win]).mean())
    check("T3 flights cover event centre", c19 > 0.9 and c30 > 0.9,
          f"19 May {c19:.2f}, 30 May {c30:.2f} (valid fraction, 400 m window)")

    ev = summ["event"]

    # 4 ---- the two surface models are co-registered on stable terrain
    med, nm = ev["quiet_median_m"], ev["quiet_nmad_m"]
    ok = med is not None and abs(med) < 0.5 and nm < 1.5
    check("T4 co-registration (stable terrain)", ok,
          f"median {med} m, NMAD {nm} m")

    # 5 ---- volume balance is of the published order of magnitude
    loss, gain = ev["loss_volume_Mm3"], ev["gain_volume_Mm3"]
    ref = C.PUBLISHED_VOLUME_MM3
    ok = 0.3 * ref < loss < 2.5 * ref and 0.3 * ref < gain < 4.0 * ref
    check("T5 volume balance", ok,
          f"loss {loss:.2f} Mm3, gain {gain:.2f} Mm3 (published {ref} Mm3)")

    # 6 ---- zone budget: source scar matches the published volume and
    #        sits well above the deposit
    zt = summ["zones"]["dod_total"]
    ze = summ["zones"]["dod_event"]
    src, dep = zt["source_loss_Mm3"], ze["deposit_gain_Mm3"]
    zs, zd = zt["source_mean_elev_m"], ze["deposit_mean_elev_m"]
    ok = (0.7 * ref < src < 1.4 * ref and dep > 0.7 * src
          and zs is not None and zd is not None and zs - zd > 500.0)
    check("T6 source and deposit zones", ok,
          f"source {src:.2f} Mm3 at {zs:.0f} m (published {ref}), "
          f"deposit {dep:.2f} Mm3 at {zd:.0f} m")

    n = sum(results)
    print(f"\nphase 1 acceptance: {n}/{len(results)}")
    return 0 if n == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
```

### `plot_dod.py`

```python
#!/usr/bin/env python3
"""Phase 1c: map and elevation profile of the DEM-of-difference.

Writes docs/figures/phase1_dod.png and prints the volume balance per
200 m elevation band. This is the picture used to define the source and
deposit zones (and it becomes the first figure of the wiki).

Run:  python plot_dod.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config as C

RES_TAG = f"{C.RESOLUTIONS[-1]:g}m"   # finest grid
BAND_M = 200.0
CLIM_M = 60.0


def hillshade(z, res, az=315.0, alt=45.0):
    gy, gx = np.gradient(np.nan_to_num(z, nan=np.nanmin(z)), res)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, h = np.radians(az), np.radians(alt)
    return np.sin(h) * np.sin(slope) + np.cos(h) * np.cos(slope) * np.cos(a - aspect)


def bands(dod, z, res):
    cell = res * res / 1e6
    edges = np.arange(np.floor(np.nanmin(z) / BAND_M) * BAND_M,
                      np.nanmax(z) + BAND_M, BAND_M)
    loss, gain = [], []
    for lo in edges[:-1]:
        m = np.isfinite(dod) & (z >= lo) & (z < lo + BAND_M)
        d = dod[m]
        loss.append(-d[d < -C.LOSS_THRESHOLD_M].sum() * cell)
        gain.append(d[d > C.GAIN_THRESHOLD_M].sum() * cell)
    return edges[:-1], np.array(loss), np.array(gain)


def main():
    g = np.load(C.DEM / f"grid_{RES_TAG}.npz")
    res = float(g["res"])
    z, ev, tot = g["dtm_pre"], g["dod_event"], g["dod_total"]
    e0, n1 = float(g["e_min"]), float(g["n_max"])
    ny, nx = z.shape
    ext = [e0 / 1e3, (e0 + nx * res) / 1e3, (n1 - ny * res) / 1e3, n1 / 1e3]
    hs = hillshade(z, res)

    fig, ax = plt.subplots(1, 3, figsize=(21, 7), width_ratios=[1.2, 1.2, 0.8])
    for a, d, title in ((ax[0], ev, "Event DoD: 30 May minus 19 May 2025 (surface vs surface)"),
                        (ax[1], tot, "Total DoD: 30 May 2025 minus swissALTI3D (has vegetation bias)")):
        a.imshow(hs, cmap="gray", extent=ext, vmin=-0.2, vmax=1.0)
        im = a.imshow(np.where(np.abs(d) > 1.0, d, np.nan), cmap="RdBu", extent=ext,
                      vmin=-CLIM_M, vmax=CLIM_M, alpha=0.85)
        a.contour(np.isfinite(d).astype(float), levels=[0.5], colors="k",
                  linewidths=0.8, extent=ext, origin="upper")
        cs = a.contour(z, levels=np.arange(1400, 4000, 200), colors="k",
                       linewidths=0.25, alpha=0.5, extent=ext, origin="upper")
        a.clabel(cs, cs.levels[::2], fontsize=6, fmt="%d")
        a.plot(C.EVENT_CENTER_LV95[0] / 1e3, C.EVENT_CENTER_LV95[1] / 1e3, "k+", ms=12)
        a.set_title(title, fontsize=10)
        a.set_xlabel("E LV95 [km]"); a.set_ylabel("N LV95 [km]")
        fig.colorbar(im, ax=a, shrink=0.7, label="elevation change [m] (red = loss)")

    lo, l_ev, g_ev = bands(ev, z, res)
    _, l_tot, _ = bands(tot, z, res)
    h = BAND_M * 0.28
    ax[2].barh(lo + BAND_M / 2 + h, -l_ev, h, color="firebrick", label="event loss")
    ax[2].barh(lo + BAND_M / 2 + h, g_ev, h, color="steelblue", label="event gain")
    ax[2].barh(lo + BAND_M / 2 - h, -l_tot, h, color="salmon", label="total loss (vs swissALTI3D)")
    ax[2].axvline(0, color="k", lw=0.6)
    ax[2].set_xlabel("volume per 200 m band [Mm3]"); ax[2].set_ylabel("elevation [m]")
    ax[2].set_title("Volume balance by elevation", fontsize=10)
    ax[2].legend(fontsize=8)

    out = C.ROOT / "docs" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out / "phase1_dod.png", dpi=130)
    print(f"written: {out / 'phase1_dod.png'}\n")

    print("band [m]      event loss  event gain  total loss   [Mm3]")
    for b, a1, a2, a3 in zip(lo, l_ev, g_ev, l_tot):
        print(f"{b:5.0f}-{b + BAND_M:<5.0f}  {a1:10.2f}  {a2:10.2f}  {a3:10.2f}")
    print(f"{'sum':11s}  {l_ev.sum():10.2f}  {g_ev.sum():10.2f}  {l_tot.sum():10.2f}")


if __name__ == "__main__":
    main()
```
