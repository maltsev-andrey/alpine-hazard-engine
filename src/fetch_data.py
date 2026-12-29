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
