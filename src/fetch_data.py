#!/usr/bin/env python3
"""Phase 1a: download all open input data for the Blatten 2025 case.

Sources (all free, no login):
  1. swissALTI3D tiles (pre-event bare-earth terrain)      -> data/raw/swissalti3d
  2. swisstopo Rapid Mapping elevation models, 19 + 30 May -> data/raw/rapidmapping
  3. Zenodo record of Kang et al. 2026 (reference data)    -> data/raw/zenodo
  4. swissSURFACE3D Raster tiles (pre-event LiDAR surface)  -> data/raw/swisssurface3d

Idempotent: a file that is already complete is skipped. Every file is logged
in data/raw/manifest.json with URL, size, our SHA-256 and, where the provider
publishes one, the provider's checksum (verified by test_phase1.py, gate T7).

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


def provider_checksum(asset):
    """Checksum published by the data provider, as {"sha256": hex} or {"md5": hex}.

    swisstopo STAC: multihash in "file:checksum" (v1) or "checksum:multihash"
    (v0.9); the prefix 1220 means SHA-256. Zenodo: "checksum": "md5:<hex>".
    """
    if not asset:
        return {}
    mh = asset.get("file:checksum") or asset.get("checksum:multihash")
    if isinstance(mh, str) and mh.lower().startswith("1220") and len(mh) == 68:
        return {"sha256": mh[4:].lower()}
    ck = asset.get("checksum")
    if isinstance(ck, str) and ck.startswith("md5:"):
        return {"md5": ck[4:].lower()}
    return {}


def download(url, dest, manifest, group, asset=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    key = str(dest.relative_to(C.RAW))
    prov = provider_checksum(asset)
    head = S.head(url, timeout=60, allow_redirects=True)
    size = int(head.headers.get("Content-Length", 0))
    if dest.exists() and key in manifest and (size == 0 or dest.stat().st_size == size):
        if prov and manifest[key].get("provider") != prov:
            manifest[key]["provider"] = prov      # add checksum to an old entry
            save_manifest(manifest)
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
    if prov:
        manifest[key]["provider"] = prov
    save_manifest(manifest)


def load_manifest():
    if C.MANIFEST.exists():
        return json.loads(C.MANIFEST.read_text())
    return {}


def save_manifest(manifest):
    C.RAW.mkdir(parents=True, exist_ok=True)
    C.MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))


# ---------------------------------------------------------------- tiled products
def stac_tiles(collection, bbox_lv95):
    """All items of a tiled collection in a box: {tile: {year: item}}."""
    w, s, e, n = transform_bounds(C.CRS, "EPSG:4326", *bbox_lv95)
    data, _ = stac_get(
        f"collections/{collection}/items",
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
    tiles = {}
    for it in items:   # item id ends with _<year>_<tile>, e.g. swissalti3d_2024_2628-1139
        m = re.search(r"_(\d{4})_(\d{4}-\d{4})$", it["id"])
        if m:
            tiles.setdefault(m.group(2), {})[int(m.group(1))] = it
    return tiles


def fetch_tile(it, group, suffixes, manifest):
    assets = {a["href"]: a for a in it["assets"].values()}
    for suf in suffixes:
        pick = [h for h in assets if h.endswith(suf)]
        if pick:
            url = pick[0]
            download(url, C.RAW / group / url.rsplit("/", 1)[1], manifest, group, assets[url])
            return
    raise SystemExit(f"no asset ending with {suffixes} in {it['id']}: {sorted(assets)}")


# ---------------------------------------------------------------- swissALTI3D
def fetch_swissalti3d(manifest):
    print("[1/4] swissALTI3D (pre-event terrain)")
    tiles = stac_tiles(C.ALTI_COLLECTION, C.BBOX_LV95)
    years = sorted({y for t in tiles.values() for y in t})
    best = {t: max(y for y in ys if y <= C.ALTI_MAX_YEAR)
            for t, ys in tiles.items() if any(y <= C.ALTI_MAX_YEAR for y in ys)}
    post = [t for t, ys in tiles.items() if C.ALTI_POST_YEAR in ys]
    if not best:
        raise SystemExit("no swissALTI3D tiles found for the bounding box")
    print(f"  {len(best)} tiles, years available: {years}, used: {sorted(set(best.values()))}")
    print(f"  {len(post)} tiles of {C.ALTI_POST_YEAR} kept apart in swissalti3d_post")
    suffixes = (C.ALTI_PREFERRED_SUFFIX, C.ALTI_FALLBACK_SUFFIX)
    for t in sorted(best):
        fetch_tile(tiles[t][best[t]], "swissalti3d", suffixes, manifest)
    for t in sorted(post):
        fetch_tile(tiles[t][C.ALTI_POST_YEAR], "swissalti3d_post", suffixes, manifest)


# ---------------------------------------------------------------- swissSURFACE3D
def fetch_swisssurface3d(manifest):
    print("[4/4] swissSURFACE3D Raster (pre-event LiDAR surface, land-cover mask)")
    tiles = stac_tiles(C.SURF_COLLECTION, C.SURF_BBOX_LV95)
    years = sorted({y for t in tiles.values() for y in t})
    best = {t: max(y for y in ys if y <= C.SURF_MAX_YEAR)
            for t, ys in tiles.items() if any(y <= C.SURF_MAX_YEAR for y in ys)}
    if not best:
        print("  no tiles found: land-cover mask unavailable, gate T9 will be skipped")
        return
    print(f"  {len(best)} tiles, years available: {years}, used: {sorted(set(best.values()))}")
    first = tiles[sorted(best)[0]][best[sorted(best)[0]]]
    print("  assets of the first tile:")
    for a in first["assets"].values():
        print(f"      {a['href'].rsplit('/', 1)[1]}")
    if not any(a["href"].endswith(".tif") for a in first["assets"].values()):
        print("  no GeoTIFF in this collection: land-cover mask unavailable, "
              "gate T9 will be skipped (check SURF_COLLECTION in config.py)")
        return
    for t in sorted(best):
        fetch_tile(tiles[t][best[t]], "swisssurface3d", ("_0.5_2056_5728.tif", ".tif"), manifest)


# ---------------------------------------------------------------- rapid mapping
def fetch_rapidmapping(manifest):
    print("[2/4] swisstopo Rapid Mapping elevation models")
    for tag, item_id in C.RAM_ITEMS.items():
        it, _ = stac_get(f"collections/{C.RAM_COLLECTION}/items/{item_id}")
        names = {a["href"].rsplit("/", 1)[1]: a["href"] for a in it["assets"].values()}
        by_name = {a["href"].rsplit("/", 1)[1]: a for a in it["assets"].values()}
        print(f"  {tag}: {item_id}, assets:")
        for nm in sorted(names):
            print(f"      {nm}")
        elev = {nm: h for nm, h in names.items() if C.is_elevation(nm)}
        if not elev:
            raise SystemExit(f"no elevation asset recognised in {item_id}; "
                             f"adjust ELEV_TOKENS in config.py")
        for nm, url in sorted(elev.items()):
            download(url, C.RAW / "rapidmapping" / tag / nm, manifest, f"rapidmapping/{tag}",
                     by_name[nm])
        for nm, url in sorted(names.items()):
            if nm.endswith(C.REFERENCE_SUFFIX):
                download(url, C.RAW / "rapidmapping" / tag / nm, manifest,
                         f"rapidmapping/{tag}/reference", by_name[nm])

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
    print("[3/4] Zenodo reference dataset (Kang et al. 2026)")
    if not C.FETCH_ZENODO:
        print("  disabled in config.py")
        return
    rec = get_json(f"https://zenodo.org/api/records/{C.ZENODO_RECORD}")
    lic = (rec.get("metadata", {}).get("license") or {}).get("id", "?")
    print(f"  licence: {lic}")
    for f in rec.get("files", []):
        url = f["links"]["self"]
        download(url, C.RAW / "zenodo" / f["key"], manifest, "zenodo", f)


def main():
    manifest = load_manifest()
    fetch_swissalti3d(manifest)
    fetch_rapidmapping(manifest)
    fetch_zenodo(manifest)
    fetch_swisssurface3d(manifest)
    nprov = sum(1 for v in manifest.values() if v.get("provider"))
    print(f"provider checksums recorded for {nprov} of {len(manifest)} files")
    total = sum(v["bytes"] for v in manifest.values())
    print(f"done: {len(manifest)} files, {total / 1e9:.2f} GB, manifest {C.MANIFEST}")


if __name__ == "__main__":
    sys.exit(main())
