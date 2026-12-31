#!/usr/bin/env python3
"""Phase 1 addendum: our difference maps against the published deposit map.

Reference: Kang et al. 2026, Zenodo 21511788, deposit_all_5m.tiff.
Answers: why is our deposit gain (18 Mm3) twice the published one (9.3 Mm3)?

Writes docs/figures/phase1_deposit_vs_ref.png and prints the budget.

Run:  python compare_ref.py
"""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject
from scipy.ndimage import binary_dilation

import config as C
from build_dem import nmad, target_grid

RES = C.FINE_RES


def main():
    g = np.load(C.DEM / f"grid_{RES:g}m.npz")
    z, ev, tot = g["dtm_pre"], g["dod_event"], g["dod_total"]
    transform, nx, ny = target_grid(RES)
    cell_area_m2 = RES * RES
    cell_area_km2 = cell_area_m2 / 1e6     # thickness [m] x area [km2] = volume [Mm3]
    M = {"resolution_m": RES}      # metrics for the acceptance gates

    ref = np.full((ny, nx), np.nan, dtype=np.float32)
    with rasterio.open(C.REF_DEPOSIT) as s:
        a = s.read(1).astype(np.float32)
        if s.nodata is not None:
            a[a == s.nodata] = np.nan
        a[~np.isfinite(a) | (np.abs(a) > 1e4)] = np.nan
        ref_bounds = s.bounds
        reproject(a, ref, src_transform=s.transform, src_crs=s.crs, src_nodata=np.nan,
                  dst_transform=transform, dst_crs=C.CRS, dst_nodata=np.nan,
                  resampling=Resampling.average)
    cover = np.isfinite(ref)                       # extent of their raster
    foot = cover & (ref > C.REF_THICKNESS_MIN_M)   # their deposit footprint
    low = z < C.DEPOSIT_ELEV_MAX_M

    M["ref_deposit_Mm3"] = float(np.nansum(ref[foot]) * cell_area_km2)
    M["ref_footprint_km2"] = float(foot.sum() * cell_area_km2)
    print(f"reference raster extent {tuple(round(v) for v in ref_bounds)}")
    print(f"reference deposit: {np.nansum(ref[foot]) * cell_area_km2:.2f} Mm3 on "
          f"{foot.sum() * cell_area_km2:.2f} km2, max {np.nanmax(ref):.1f} m, "
          f"elevation {np.nanmin(z[foot]):.0f}..{np.nanmax(z[foot]):.0f} m\n")

    def vol(d, m, thr=None):
        k = m & np.isfinite(d)
        if thr is not None:
            k &= d > thr
        return float(d[k].sum() * cell_area_km2), float(k.sum() * cell_area_km2)

    print("our event map (30 May minus 19 May), gain above "
          f"{C.GAIN_THRESHOLD_M:g} m, below {C.DEPOSIT_ELEV_MAX_M:g} m:")
    rows = (("inside their footprint", foot & low),
            ("outside footprint, inside their raster", cover & ~foot & low),
            ("outside their raster", ~cover & low))
    for name, m in rows:
        v, a = vol(ev, m, C.GAIN_THRESHOLD_M)
        print(f"   {name:42s} {v:6.2f} Mm3 on {a:5.2f} km2")
    v, a = vol(ev, foot)
    print(f"   net change inside footprint (no threshold)  {v:6.2f} Mm3 on {a:5.2f} km2")
    print(f"   footprint covered by the 19 May flight: "
          f"{np.isfinite(ev[foot]).mean():.2f}\n")

    k = foot & np.isfinite(ev)
    d = ev[k] - ref[k]
    print("cell by cell inside the footprint, ours minus theirs:")
    print(f"   median {np.median(d):+.2f} m, NMAD {nmad(d):.2f} m, "
          f"correlation {np.corrcoef(ev[k], ref[k])[0, 1]:.3f}")
    for lo, hi in ((0, 5), (5, 15), (15, 40)):
        kk = k & (ref >= lo) & (ref < hi)
        if kk.any():
            print(f"   where theirs is {lo:2d}-{hi:2d} m: ours median "
                  f"{np.median(ev[kk]):+6.2f} m ({kk.sum()} cells)")

    big = np.isfinite(ev) & (ev > 40.0) & low
    print(f"\nour cells with gain above 40 m: {big.sum()} cells, "
          f"{ev[big].sum() * cell_area_km2:.2f} Mm3, of which inside their footprint: "
          f"{(big & foot).sum()}")

    # ---- same comparison with the bare-earth baseline (what they most likely used)
    totp = np.clip(tot, 0, None)
    k = foot & np.isfinite(tot)
    d = totp[k] - ref[k]
    print("\nour total map (30 May minus swissALTI3D 2024), negatives clipped, inside footprint:")
    print(f"   volume {totp[k].sum() * cell_area_km2:.2f} Mm3 (published {np.nansum(ref[foot]) * cell_area_km2:.2f}), "
          f"coverage {k.sum() / foot.sum():.2f}")
    print(f"   ours minus theirs: median {np.median(d):+.2f} m, NMAD {nmad(d):.2f} m, "
          f"correlation {np.corrcoef(totp[k], ref[k])[0, 1]:.3f}")
    M["deposit_in_footprint_Mm3"] = float(totp[k].sum() * cell_area_km2)
    M["deposit_footprint_coverage"] = float(k.sum() / foot.sum())
    M["deposit_diff_median_m"] = float(np.median(d))
    M["deposit_diff_nmad_m"] = nmad(d)
    M["deposit_rmse_m"] = float(np.sqrt(np.mean(d ** 2)))
    M["deposit_corr"] = float(np.corrcoef(totp[k], ref[k])[0, 1])

    # ---- honest noise of the event map, by land cover (outside deposit and source)
    e0, n0, e1, n1 = C.SOURCE_BOX_LV95
    E = C.BBOX_LV95[0] + (np.arange(nx) + 0.5) * RES
    N = C.BBOX_LV95[3] - (np.arange(ny) + 0.5) * RES
    EE, NN = np.meshgrid(E, N)
    srcbox = (EE > e0) & (EE < e1) & (NN > n0) & (NN < n1)
    away = cover & ~binary_dilation(foot, iterations=10) & ~srcbox & np.isfinite(ev) & np.isfinite(tot)
    print("\nnoise of the event map away from deposit and source:")
    for name, m in (("bare ground (|total| < 1.5 m)", away & (np.abs(tot) < 1.5)),
                    ("canopy (total > 5 m)", away & (tot > 5.0))):
        if m.any():
            x = ev[m]
            print(f"   {name:30s} {m.sum() * cell_area_km2:5.2f} km2: median {np.median(x):+.2f} m, "
                  f"NMAD {nmad(x):.2f} m, p95 |x| {np.percentile(np.abs(x), 95):.1f} m, "
                  f"gain above {C.GAIN_THRESHOLD_M:g} m: {x[x > C.GAIN_THRESHOLD_M].sum() * cell_area_km2:.2f} Mm3")

    # ---- the same split with a mask that is independent of both flights:
    #      object height from pre-event LiDAR (swissSURFACE3D minus swissALTI3D)
    ndsm = g["ndsm"] if "ndsm" in g.files else np.full_like(ev, np.nan)
    far = cover & ~binary_dilation(foot, iterations=10) & ~srcbox & np.isfinite(ev) & np.isfinite(ndsm)
    M["landcover"] = {}
    if far.any():
        print("\nnoise of the event map by independent land cover (pre-event LiDAR object height):")
        for key, name, m in (("bare", f"bare ground (height < {C.BARE_MAX_M:g} m)", far & (np.abs(ndsm) < C.BARE_MAX_M)),
                             ("canopy", f"canopy or building (height > {C.CANOPY_MIN_M:g} m)", far & (ndsm > C.CANOPY_MIN_M))):
            if m.any():
                x = ev[m]
                M["landcover"][key] = {
                    "area_km2": float(m.sum() * cell_area_km2), "median_m": float(np.median(x)),
                    "nmad_m": nmad(x), "p95_abs_m": float(np.percentile(np.abs(x), 95)),
                    "gain_Mm3": float(x[x > C.GAIN_THRESHOLD_M].sum() * cell_area_km2)}
                r = M["landcover"][key]
                print(f"   {name:36s} {r['area_km2']:5.2f} km2: median {r['median_m']:+.2f} m, "
                      f"NMAD {r['nmad_m']:.2f} m, p95 |x| {r['p95_abs_m']:.1f} m, "
                      f"gain above {C.GAIN_THRESHOLD_M:g} m: {r['gain_Mm3']:.2f} Mm3")
    else:
        print("\nno independent land-cover mask (run fetch_data.py and build_dem.py again)")

    # ---- their SHALTOP release mass and terrain (ASCII, 8 m grid)
    try:
        with rasterio.open(C.REF_DEPOSIT.with_name("deposit_all_8m.tiff")) as s8:
            tr8, w8, h8 = s8.transform, s8.width, s8.height
        m = np.loadtxt(C.REF_SHALTOP / "m.d").reshape(h8, w8)
        zz = np.loadtxt(C.REF_SHALTOP / "z.d").reshape(h8, w8)
        ours8 = np.full((h8, w8), np.nan, dtype=np.float32)
        reproject(z, ours8, src_transform=transform, src_crs=C.CRS, src_nodata=np.nan,
                  dst_transform=tr8, dst_crs=C.CRS, dst_nodata=np.nan,
                  resampling=Resampling.average)
        ok = np.isfinite(ours8)
        best = None
        corrs = []
        for name, f in (("rows north to south", lambda a: a), ("rows south to north", np.flipud)):
            c = np.corrcoef(f(zz)[ok], ours8[ok])[0, 1]
            print(f"\nSHALTOP z.d as '{name}': correlation with our terrain {c:.4f}", end="")
            corrs.append(float(c))
            if best is None or c > best[0]:
                best = (c, name, f)
        _, name, f = best
        zz, m = f(zz), f(m)
        off = float(np.nanmedian(ours8[ok] - zz[ok]))
        print(f"\n   using '{name}', z offset {off:.1f} m, residual NMAD {nmad(ours8[ok] - zz[ok] - off):.2f} m")
        ref_dx_m = abs(tr8.a)                       # 8 m grid of the published runs
        ref_cell_area_m2 = ref_dx_m * ref_dx_m
        gy, gx = np.gradient(zz, ref_dx_m)
        cosn = 1.0 / np.sqrt(1.0 + gx**2 + gy**2)
        rel = m > 0
        rr, cc = np.where(rel)
        xe = tr8.c + (cc + 0.5) * tr8.a
        yn = tr8.f + (rr + 0.5) * tr8.e
        inbox = (xe > e0) & (xe < e1) & (yn > n0) & (yn < n1)
        print(f"SHALTOP release: {rel.sum()} cells = {rel.sum() * ref_cell_area_m2 / 1e6:.3f} km2, max {m.max():.0f} m")
        v_vert = float((m[rel] / cosn[rel]).sum() * ref_cell_area_m2 / 1e6)
        raw = float(m.sum() * ref_cell_area_m2 / 1e6)
        print(f"   volume with thickness read as slope-normal (h / cos) {v_vert:.2f} Mm3; "
              f"plain sum of stored thickness x cell_area_km2 area {raw:.2f} "
              f"(not a volume if thickness is slope-normal); "
              f"mean slope {np.degrees(np.arccos(cosn[rel].mean())):.0f} deg")
        table = None
        if C.REF_MISFITS.exists():
            with open(C.REF_MISFITS, newline="") as fh:
                table = float(next(csv.DictReader(fh))["glacier_volume"]) / 1e6
            print(f"   release volume in their misfit table: {table:.2f} Mm3")
        M["shaltop"] = {
            "orientation": name, "corr_best": max(corrs), "corr_other": min(corrs),
            "z_offset_m": off, "z_residual_nmad_m": nmad(ours8[ok] - zz[ok] - off),
            "release_cells": int(rel.sum()), "release_vertical_Mm3": v_vert,
            "release_plain_sum_Mm3": raw, "release_table_Mm3": table,
            "release_in_source_box": float(inbox.mean())}
        print(f"   extent E {xe.min():.0f}..{xe.max():.0f}, N {yn.min():.0f}..{yn.max():.0f}, "
              f"terrain {zz[rel].min() + off:.0f}..{zz[rel].max() + off:.0f} m")
        print(f"   release cells inside our source box: {inbox.mean():.2f}")
    except (OSError, ValueError) as e:
        print(f"\nSHALTOP inputs not read: {e}")

    # figure, cropped to their raster
    rows_, cols_ = np.where(cover)
    sl = (slice(rows_.min(), rows_.max() + 1), slice(cols_.min(), cols_.max() + 1))
    ext = [(C.BBOX_LV95[0] + sl[1].start * RES) / 1e3, (C.BBOX_LV95[0] + sl[1].stop * RES) / 1e3,
           (C.BBOX_LV95[3] - sl[0].stop * RES) / 1e3, (C.BBOX_LV95[3] - sl[0].start * RES) / 1e3]
    fig, ax = plt.subplots(1, 3, figsize=(21, 6.5))
    panels = ((np.where(foot, ref, np.nan), "Published deposit thickness (Kang et al. 2026)", "viridis", 0, 35),
              (np.where(np.abs(ev) > 1, ev, np.nan), "Ours: 30 May minus 19 May 2025", "RdBu", -35, 35),
              (np.where(cover, ev - np.nan_to_num(ref), np.nan), "Ours minus published", "RdBu", -20, 20))
    for a, (d, title, cmap, lo, hi) in zip(ax, panels):
        a.imshow(z[sl], cmap="gray", extent=ext)
        im = a.imshow(d[sl], cmap=cmap, vmin=lo, vmax=hi, extent=ext, alpha=0.9)
        a.contour(foot[sl].astype(float), levels=[0.5], colors="k", linewidths=0.7,
                  extent=ext, origin="upper")
        a.set_title(title, fontsize=10)
        a.set_xlabel("E LV95 [km]"); a.set_ylabel("N LV95 [km]")
        fig.colorbar(im, ax=a, shrink=0.75, label="m")
    out = C.ROOT / "docs" / "figures" / "phase1_deposit_vs_ref.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(out, dpi=130)
    print(f"\nwritten: {out}")
    C.REF_SUMMARY.write_text(json.dumps(M, indent=1))
    print(f"written: {C.REF_SUMMARY}")


if __name__ == "__main__":
    main()
