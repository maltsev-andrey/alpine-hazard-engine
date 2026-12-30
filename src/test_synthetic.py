#!/usr/bin/env python3
"""T16: the DEM pipeline on synthetic rasters with analytically known volumes.

Needs no downloaded data. Builds small GeoTIFFs in a temporary directory and
runs them through the same functions as the real data (build_dem.warp_to_grid
and build_dem.balance), at 5, 10 and 20 m.

Body: a box 100 m x 200 m x 10 m = 200 000 m3 exactly.

  a  flat ground, box aligned with all grids
  b  inclined ground (30 % and 50 % slope), same box
  c  box shifted by (3 m, 7 m): cells are cut, tests area-average resampling
  d  20 m x 20 m no-data hole inside the box: expected 196 000 m3
  e  fill values (-3.4e38 block, +1e37 pixels) must not change the volume
  f  a difference product next to the elevation raster must not be selected

Two volume measures are reported:
  net        sum of all elevation change x cell area (no threshold)
  threshold  build_dem.balance(), counts only cells above GAIN_THRESHOLD_M

Run:  python test_synthetic.py
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

import config as C

C.BBOX_LV95 = (2600000.0, 1200000.0, 2601000.0, 1201000.0)   # 1 km test tile
import build_dem as B   # noqa: E402  (after the bbox override)

E0, N0, E1, N1 = C.BBOX_LV95
SRC_RES = 1.0
V_BOX = 100.0 * 200.0 * 10.0
TOL_EXACT = 0.001
TOL_THRESHOLD_5M = 0.05
results = []


def check(name, ok, detail):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def coords():
    n = int((E1 - E0) / SRC_RES)
    e = E0 + (np.arange(n) + 0.5) * SRC_RES
    nn = N1 - (np.arange(n) + 0.5) * SRC_RES
    return np.meshgrid(e, nn)


def write(path, arr, nodata=-3.4028234663852886e38):
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1],
                       count=1, dtype="float32", crs=C.CRS, nodata=nodata,
                       transform=from_origin(E0, N1, SRC_RES, SRC_RES)) as d:
        d.write(arr.astype("float32"), 1)


def box(EE, NN, de=0.0, dn=0.0):
    return ((EE > E0 + 400 + de) & (EE < E0 + 500 + de)
            & (NN > N0 + 400 + dn) & (NN < N0 + 600 + dn))


def volumes(pre_path, post_path, res):
    pre = B.warp_to_grid([pre_path], res)
    post = B.warp_to_grid([post_path], res)
    dod = post - pre
    net = float(np.nansum(dod) * res * res)
    thr = B.balance(dod, pre, res)["gain_volume_Mm3"] * 1e6
    return net, thr


def main():
    EE, NN = coords()
    tmp = Path(tempfile.mkdtemp(prefix="ahe_t16_"))
    grounds = {
        "a flat": np.full(EE.shape, 1500.0),
        "b slope 30%": 1500.0 + 0.3 * (EE - E0),
        "b slope 50%": 1500.0 + 0.5 * (NN - N0) + 0.1 * (EE - E0),
    }
    for name, ground in grounds.items():
        write(tmp / "pre.tif", ground)
        write(tmp / "post.tif", ground + 10.0 * box(EE, NN))
        for res in (5.0, 10.0, 20.0):
            net, thr = volumes(tmp / "pre.tif", tmp / "post.tif", res)
            check(f"{name}, aligned box, {res:g} m",
                  abs(net / V_BOX - 1) < TOL_EXACT and abs(thr / V_BOX - 1) < TOL_EXACT,
                  f"net {net:.0f}, threshold {thr:.0f} (exact {V_BOX:.0f} m3)")

    ground = grounds["b slope 30%"]
    write(tmp / "pre.tif", ground)
    write(tmp / "post.tif", ground + 10.0 * box(EE, NN, 3.0, 7.0))
    for res in (5.0, 10.0, 20.0):
        net, thr = volumes(tmp / "pre.tif", tmp / "post.tif", res)
        ok = abs(net / V_BOX - 1) < TOL_EXACT
        if res == 5.0:
            ok = ok and abs(thr / V_BOX - 1) < TOL_THRESHOLD_5M
        check(f"c shifted box, {res:g} m", ok,
              f"net {net:.0f} ({net / V_BOX - 1:+.2%}), "
              f"threshold {thr:.0f} ({thr / V_BOX - 1:+.2%}, edge cells below "
              f"{C.GAIN_THRESHOLD_M:g} m are dropped)")

    post = ground + 10.0 * box(EE, NN)
    hole = (EE > E0 + 440) & (EE < E0 + 460) & (NN > N0 + 500) & (NN < N0 + 520)
    post_h = post.copy()
    post_h[hole] = -3.4028234663852886e38
    write(tmp / "post.tif", post_h)
    for res in (5.0, 10.0, 20.0):
        net, thr = volumes(tmp / "pre.tif", tmp / "post.tif", res)
        want = V_BOX - 20 * 20 * 10
        check(f"d no-data hole, {res:g} m", abs(net / want - 1) < TOL_EXACT,
              f"net {net:.0f} (expected {want:.0f}: the hole is excluded, not filled)")

    post_f = post.copy()
    post_f[:50, :] = -3.4028234663852886e38          # block of declared fill
    post_f[700:703, 700:703] = 1.5e37                # undeclared positive garbage
    pre_f = ground.copy()
    pre_f[:50, :] = -3.4028234663852886e38
    write(tmp / "pre_f.tif", pre_f)
    write(tmp / "post.tif", post_f, nodata=None)     # nodata flag missing on purpose
    net, thr = volumes(tmp / "pre_f.tif", tmp / "post.tif", 5.0)
    check("e fill values, 5 m", abs(net / V_BOX - 1) < TOL_EXACT,
          f"net {net:.0f} (exact {V_BOX:.0f})")

    names = ["ram-x-dsm-raster.tif", "ram-x-dsm-diff.tif", "ram-x-dsm-hillshade.tif"]
    picked = [n for n in names if C.is_elevation(n)]
    check("f asset selection", picked == ["ram-x-dsm-raster.tif"], f"selected {picked}")

    print(f"\nT16 synthetic pipeline: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
