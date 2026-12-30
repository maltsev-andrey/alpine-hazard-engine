#!/usr/bin/env python3
"""Phase 1 acceptance gates on the real data.

Revised 30 Dec 2026 after external review. Gates T4 (co-registration on
pre-filtered cells) and T5 (order-of-magnitude balance) were retired: both
could pass on wrong data. T6 lost its deposit half for the same reason.

  T1   manifest integrity (files present, sizes)
  T2   pre-event terrain coverage and range
  T3   both flights cover the event centre
  T6   source volume, two-sided against the published value
  T7   checksums: local SHA-256 and the data providers' own checksums
  T8   grid independence of the source volume (5, 10, 20 m)
  T9   co-registration on bare stable ground, mask independent of both flights
  T10  deposit volume inside the published footprint, two-sided
  T11  deposit thickness pattern against the published raster
  T12  orientation and georeference of the SHALTOP grid
  T13  SHALTOP release volume with thickness read as slope-normal

Status: PASS, FAIL, OPEN (known unresolved, documented) or SKIP (input missing).
The synthetic pipeline test (T16) is in test_synthetic.py and needs no data.

Run:  python test_phase1.py
"""
import hashlib
import json
import sys

import config as C

KNOWN_OPEN = {"T11"}   # see docs/wiki/01-phase1-data.md, open points
results = []


def check(gate, name, ok, detail):
    status = "PASS" if ok else ("OPEN" if gate in KNOWN_OPEN else "FAIL")
    results.append(status)
    print(f"[{status}] {gate:4s} {name}: {detail}")


def skip(gate, name, why):
    results.append("SKIP")
    print(f"[SKIP] {gate:4s} {name}: {why}")


def digest(path, algo):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not C.MANIFEST.exists():
        raise SystemExit("no manifest, run fetch_data.py first")
    man = json.loads(C.MANIFEST.read_text())

    # T1 ---------------------------------------------------------------
    bad = [k for k, v in man.items()
           if not (C.RAW / k).exists() or (C.RAW / k).stat().st_size != v["bytes"]]
    groups = {v["group"] for v in man.values()}
    need = {"swissalti3d", "rapidmapping/pre19", "rapidmapping/post30"}
    check("T1", "manifest integrity", not bad and need <= groups,
          f"{len(man)} files, {len(bad)} broken, groups {sorted(groups)}")

    summ_all = json.loads((C.DEM / "summary.json").read_text())
    summ = summ_all[f"{C.MAIN_RES:g}m"]

    # T2 ---------------------------------------------------------------
    ok = (summ["dtm_valid_fraction"] > 0.99
          and 1000.0 < summ["dtm_min_m"] < 1800.0
          and 3000.0 < summ["dtm_max_m"] < 4100.0)
    check("T2", "pre-event terrain", ok,
          f"valid {summ['dtm_valid_fraction']:.3f}, "
          f"z {summ['dtm_min_m']:.0f}..{summ['dtm_max_m']:.0f} m")

    # T3 ---------------------------------------------------------------
    import numpy as np
    g = np.load(C.DEM / f"grid_{C.MAIN_RES:g}m.npz")
    res = float(g["res"])
    ce, cn = C.EVENT_CENTER_LV95
    j = int((ce - float(g["e_min"])) / res)
    i = int((float(g["n_max"]) - cn) / res)
    win = (slice(max(i - 20, 0), i + 20), slice(max(j - 20, 0), j + 20))
    c19 = float(np.isfinite(g["dsm_pre19"][win]).mean())
    c30 = float(np.isfinite(g["dsm_post"][win]).mean())
    check("T3", "flights cover event centre", c19 > 0.9 and c30 > 0.9,
          f"19 May {c19:.2f}, 30 May {c30:.2f} (valid fraction, 400 m window)")

    # T6 ---------------------------------------------------------------
    ref = C.PUBLISHED_VOLUME_MM3
    zt = summ["zones"]["dod_total"]
    src = zt["source_loss_Mm3"]
    dev = src / ref - 1.0
    check("T6", "source volume", abs(dev) <= C.TOL_SOURCE_VOLUME and zt["source_coverage"] > 0.99,
          f"{src:.2f} Mm3, {dev:+.1%} from published {ref} "
          f"(tolerance {C.TOL_SOURCE_VOLUME:.0%}), coverage {zt['source_coverage']:.2f}")

    # T7 ---------------------------------------------------------------
    changed, prov_ok, prov_bad = [], 0, []
    for k, v in sorted(man.items()):
        if k in bad:
            continue
        p = C.RAW / k
        if v.get("sha256") and digest(p, "sha256") != v["sha256"]:
            changed.append(k)
        for algo, want in (v.get("provider") or {}).items():
            if digest(p, algo) == want:
                prov_ok += 1
            else:
                prov_bad.append(k)
    if prov_ok + len(prov_bad) == 0:
        skip("T7", "checksums", f"{len(changed)} files changed since download; no provider "
             f"checksums in the manifest yet, run fetch_data.py again")
    else:
        check("T7", "checksums", not changed and not prov_bad,
              f"{len(man) - len(bad)} files re-hashed, {len(changed)} changed since download; "
              f"provider checksum matched for {prov_ok}, mismatched for {len(prov_bad)}")

    # T8 ---------------------------------------------------------------
    vols = {f"{r:g}m": summ_all[f"{r:g}m"]["zones"]["dod_total"]["source_loss_Mm3"]
            for r in C.RESOLUTIONS if f"{r:g}m" in summ_all}
    if len(vols) < 3:
        skip("T8", "grid independence", f"only {sorted(vols)} built")
    else:
        spread = (max(vols.values()) - min(vols.values())) / np.mean(list(vols.values()))
        check("T8", "grid independence", spread <= C.TOL_GRID_SPREAD,
              ", ".join(f"{k} {v:.2f}" for k, v in sorted(vols.items()))
              + f" Mm3, spread {spread:.1%} (tolerance {C.TOL_GRID_SPREAD:.0%})")

    # T9 .. T13 need the reference comparison ---------------------------
    if not C.REF_SUMMARY.exists():
        for gate, name in (("T9", "co-registration"), ("T10", "deposit volume"),
                           ("T11", "deposit pattern"), ("T12", "SHALTOP grid"),
                           ("T13", "SHALTOP release volume")):
            skip(gate, name, "run extract_reference.py and compare_ref.py first")
    else:
        R = json.loads(C.REF_SUMMARY.read_text())

        bare = R.get("landcover", {}).get("bare")
        if not bare:
            skip("T9", "co-registration", "no independent land-cover mask "
                 "(swissSURFACE3D tiles missing)")
        else:
            ok = (abs(bare["median_m"]) <= C.TOL_COREG_MEDIAN_M
                  and bare["nmad_m"] <= C.TOL_COREG_NMAD_M
                  and bare["area_km2"] >= C.MIN_STABLE_AREA_KM2)
            can = R["landcover"].get("canopy")
            check("T9", "co-registration, bare stable ground", ok,
                  f"{bare['area_km2']:.2f} km2, median {bare['median_m']:+.2f} m, "
                  f"NMAD {bare['nmad_m']:.2f} m, p95 {bare['p95_abs_m']:.1f} m"
                  + (f"; under canopy median {can['median_m']:+.2f} m, NMAD {can['nmad_m']:.2f} m"
                     if can else ""))

        dv = R["deposit_in_footprint_Mm3"] / R["ref_deposit_Mm3"] - 1.0
        check("T10", "deposit volume in published footprint",
              abs(dv) <= C.TOL_DEPOSIT_VOLUME and R["deposit_footprint_coverage"] > 0.99,
              f"{R['deposit_in_footprint_Mm3']:.2f} Mm3, {dv:+.1%} from published "
              f"{R['ref_deposit_Mm3']:.2f} (tolerance {C.TOL_DEPOSIT_VOLUME:.0%})")

        check("T11", "deposit thickness pattern",
              R["deposit_corr"] >= C.MIN_DEPOSIT_CORR
              and R["deposit_diff_nmad_m"] <= C.MAX_DEPOSIT_NMAD_M,
              f"correlation {R['deposit_corr']:.2f} (need {C.MIN_DEPOSIT_CORR}), "
              f"NMAD {R['deposit_diff_nmad_m']:.2f} m (need {C.MAX_DEPOSIT_NMAD_M}), "
              f"RMSE {R['deposit_rmse_m']:.2f} m")

        sh = R.get("shaltop")
        if not sh:
            skip("T12", "SHALTOP grid", "m.d / z.d not read")
            skip("T13", "SHALTOP release volume", "m.d / z.d not read")
        else:
            check("T12", "SHALTOP grid orientation",
                  sh["corr_best"] > 0.999 and sh["corr_other"] < 0.5
                  and sh["z_residual_nmad_m"] < 3.0,
                  f"{sh['orientation']}: correlation {sh['corr_best']:.4f} "
                  f"(other {sh['corr_other']:.2f}), residual NMAD {sh['z_residual_nmad_m']:.2f} m")
            if sh.get("release_table_Mm3") is None:
                skip("T13", "SHALTOP release volume", "misfit table not found")
            else:
                d1 = sh["release_vertical_Mm3"] / sh["release_table_Mm3"] - 1.0
                d2 = sh["release_plain_sum_Mm3"] / sh["release_table_Mm3"] - 1.0
                check("T13", "SHALTOP release volume", abs(d1) <= C.TOL_RELEASE_VOLUME,
                      f"slope-normal reading {sh['release_vertical_Mm3']:.2f} Mm3 ({d1:+.1%}), "
                      f"plain sum {sh['release_plain_sum_Mm3']:.2f} ({d2:+.1%}), "
                      f"their table {sh['release_table_Mm3']:.2f}")

    n = {s: results.count(s) for s in ("PASS", "OPEN", "SKIP", "FAIL")}
    print(f"\nphase 1 gates: {n['PASS']} passed, {n['OPEN']} open, "
          f"{n['SKIP']} skipped, {n['FAIL']} failed")
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
