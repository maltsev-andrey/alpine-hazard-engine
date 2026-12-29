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
