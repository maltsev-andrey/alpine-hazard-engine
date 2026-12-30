#!/usr/bin/env python3
"""Phase 1b: build the model grids and the DEM-of-difference (DoD) maps.

For each resolution in config.RESOLUTIONS, on one common LV95 grid:
  dtm_pre    swissALTI3D mosaic, bare earth, before the event
  dsm_pre19  Rapid Mapping surface model, 19 May 2025
  dsm_post   Rapid Mapping surface model, 30 May 2025
  dod_event  dsm_post - dsm_pre19   (surface vs surface: the clean event signal)
  dod_total  dsm_post - dtm_pre     (surface vs bare earth: has vegetation bias)
  ndsm       swissSURFACE3D - swissALTI3D, both pre-event LiDAR: object height
             (trees, houses). Independent of both flights: the land-cover mask.

Outputs in data/dem:
  grid_<res>m.npz       all arrays (float32, NaN = no data) + georeference
  dod_event_<res>m.tif  GeoTIFF for QGIS
  summary.json          volume balance and noise statistics per resolution
  provenance.json       git commit, package versions, config hash, time of the run

Run:  python build_dem.py
"""
import datetime
import hashlib
import json
import platform
import subprocess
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


def warp_to_grid(paths, res, valid=C.VALID_Z_M, merge_res=None):
    """Mosaic one or more rasters and resample (area average) to the grid.

    merge_res: optional coarser cell size for the mosaic step (memory saver).
    """
    transform, nx, ny = target_grid(res)
    out = np.full((ny, nx), np.nan, dtype=np.float32)
    if not paths:
        return out
    srcs = [rasterio.open(p) for p in paths]
    try:
        if len(srcs) > 1:
            kw = {"res": merge_res, "resampling": Resampling.average} if merge_res else {}
            mos, mtr = merge(srcs, nodata=np.nan, dtype="float32", **kw)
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


def provenance():
    """What produced the outputs: code version, environment, configuration."""
    def git(*args):
        try:
            return subprocess.run(("git",) + args, cwd=C.ROOT, capture_output=True,
                                  text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    return {
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "git_commit": git("rev-parse", "HEAD") or None,
        "git_dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "rasterio": rasterio.__version__,
        "config_sha256": hashlib.sha256((C.ROOT / "src" / "config.py").read_bytes()).hexdigest()
        if (C.ROOT / "src" / "config.py").exists() else None,
    }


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
    surf = sorted((C.RAW / "swisssurface3d").glob("*.tif"))
    print(f"swissALTI3D {C.ALTI_POST_YEAR} tiles (post candidates): {len(alti_post)}, "
          f"swissSURFACE3D tiles (land-cover mask): {len(surf)}")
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
        ndsm = warp_to_grid(surf, res, merge_res=C.SURF_MERGE_RES) - dtm_pre

        np.savez_compressed(
            C.DEM / f"grid_{tag}.npz",
            dtm_pre=dtm_pre, dsm_pre19=dsm_pre19, dsm_post=dsm_post,
            dod_event=dod_event, dod_total=dod_total, ref_diff=ref_diff,
            dtm_post=dtm_post, dod_dtm=dod_dtm, ndsm=ndsm,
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
        summary[tag]["ndsm_valid_fraction"] = float(np.isfinite(ndsm).mean())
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
    (C.DEM / "provenance.json").write_text(json.dumps(provenance(), indent=1))
    print(f"written: {C.DEM / 'summary.json'}")


if __name__ == "__main__":
    sys.exit(main())
