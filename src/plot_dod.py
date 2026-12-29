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
