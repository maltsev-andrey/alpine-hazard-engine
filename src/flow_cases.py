#!/usr/bin/env python3
"""Phase 2: canonical runs of the reference solver with recorded fingerprints.

Five small cases that together exercise every branch of flow_ref.py (Coulomb
and Voellmy friction, wet/dry fronts, stopping, walls, open and periodic
boundaries, curved terrain). Each final state (h, qx, qy as float64) is reduced to a SHA-256
fingerprint.

The fingerprints in docs/reference/flow_ref_hashes.json were recorded on the
development machine. Running this script on another machine compares bit for
bit. The same files are the target for the CUDA port: its fp64 build has to
reproduce them exactly.

Initial conditions use only exactly rounded operations (+ - * / and integer
arithmetic, no sin, tan or exp), so they are identical on every platform.

Three reference files:
  flow_ref_hashes.json      current model (curvature term, projected pressure)
  flow_ref_hashes_2c1.json  curvature term, isotropic pressure; reproduced with
                            Params.pressure = "isotropic" (test_pressure.py, S10f)
  flow_ref_hashes_2b.json   phase 2b model; reproduced with pressure "isotropic"
                            and curvature False (test_curvature.py, S9e)

Run:  python flow_cases.py
"""
import hashlib
import json
import sys

import numpy as np

import config as C
import flow_ref as F

HASH_FILE = C.ROOT / "docs" / "reference" / "flow_ref_hashes.json"
FIELD_DIR = C.ROOT / "data" / "flow_ref"     # full fields, not tracked in git


def _column(n, cx2, cy2, r2_cells, height_m):
    """Cylinder; centre given in half cells, radius squared in cells^2 (all integers)."""
    yy, xx = np.mgrid[0:n, 0:n]
    d2 = (2 * xx - cx2) ** 2 + (2 * yy - cy2) ** 2
    return np.where(d2 < 4 * r2_cells, height_m, 0.0)


def case_column_flat_coulomb():
    n, dx = 65, 2.0
    geo = F.Geometry(np.zeros((n, n)), dx)
    st = F.new_state(_column(n, 64, 64, 144, 12.0))
    return geo, F.Params(mu=0.2), st, 6.0


def case_rough_slope_voellmy():
    n, dx = 96, 4.0
    yy, xx = np.mgrid[0:n, 0:n]
    bumps = ((xx * 7 + yy * 13) % 11) * 0.25 + ((xx // 6 + yy // 9) % 2) * 3.0
    z = -0.45 * (xx * dx) + bumps
    geo = F.Geometry(z, dx)
    st = F.new_state(_column(n, 50, 96, 225, 15.0))
    return geo, F.Params(mu=0.25, xi_m_s2=800.0), st, 40.0


def case_block_incline_stop():
    nx, ny, dx = 600, 3, 2.0
    x = (np.arange(nx) + 0.5) * dx
    geo = F.Geometry(np.tile(-0.45 * x, (ny, 1)), dx)
    h = np.tile(np.where((x > 200.0) & (x < 400.0), 6.0, 0.0), (ny, 1))
    st = F.new_state(h, u_m_s=12.0)
    return geo, F.Params(mu=0.7, bc_y="periodic"), st, 20.0


def case_dam_break_walls():
    n, dx = 64, 2.0
    geo = F.Geometry(np.zeros((n, n)), dx)
    yy, xx = np.mgrid[0:n, 0:n]
    st = F.new_state(np.where(xx < 20, 10.0, 0.0))
    return geo, F.Params(mu=0.1, bc_x="wall", bc_y="wall"), st, 25.0


def case_valley_diagonal_coulomb():
    """Parabolic valley whose axis runs diagonally: all three second derivatives act."""
    n, dx = 96, 2.0
    yy, xx = np.mgrid[0:n, 0:n]
    z = ((xx + yy - n) ** 2) * 0.008
    geo = F.Geometry(z, dx)
    st = F.new_state(_column(n, 50, 50, 64, 2.0))
    return geo, F.Params(mu=0.15), st, 25.0


CASES = {
    "column_flat_coulomb": case_column_flat_coulomb,
    "rough_slope_voellmy": case_rough_slope_voellmy,
    "block_incline_stop": case_block_incline_stop,
    "dam_break_walls": case_dam_break_walls,
    "valley_diagonal_coulomb": case_valley_diagonal_coulomb,
}


def fingerprint(st):
    h = hashlib.sha256()
    for a in (st.h_m, st.qx_m2_s, st.qy_m2_s):
        h.update(np.ascontiguousarray(a, dtype="<f8").tobytes())
    return h.hexdigest()


def run_case(name, curvature=True, pressure="projected"):
    geo, par, st, t_end = CASES[name]()
    par.curvature = curvature
    par.pressure = pressure
    v0 = F.volume_m3(st, geo)
    F.run(st, geo, par, t_end)
    return geo, st, {
        "sha256": fingerprint(st),
        "steps": st.steps,
        "shape": list(st.h_m.shape),
        "volume_m3": F.volume_m3(st, geo),
        "volume_start_m3": v0,
        "outflow_m3": st.outflow_m3,
        "h_max_m": float(st.h_m.max()),
        "moving_cells": int(np.count_nonzero((st.qx_m2_s != 0) | (st.qy_m2_s != 0))),
        "detached_cells": st.detached_cells,
    }


def main():
    recorded = json.loads(HASH_FILE.read_text()) if HASH_FILE.exists() else None
    FIELD_DIR.mkdir(parents=True, exist_ok=True)
    out, same = {}, True
    for name in CASES:
        geo, st, info = run_case(name)
        out[name] = info
        np.savez_compressed(FIELD_DIR / f"{name}.npz", h_m=st.h_m, qx_m2_s=st.qx_m2_s,
                            qy_m2_s=st.qy_m2_s, z_m=geo.z_m, dx_m=geo.dx_m, t_s=st.t_s)
        if recorded is None or name not in recorded:
            verdict = "recorded"
        elif recorded[name]["sha256"] == info["sha256"] and recorded[name]["steps"] == info["steps"]:
            verdict = "IDENTICAL"
        else:
            verdict = "DIFFERENT"
            same = False
        print(f"[{verdict:9s}] {name:22s} {info['steps']:5d} steps, h max {info['h_max_m']:.6f} m, "
              f"moving cells {info['moving_cells']:5d}, sha256 {info['sha256'][:16]}")
    if recorded is None:
        HASH_FILE.parent.mkdir(parents=True, exist_ok=True)
        HASH_FILE.write_text(json.dumps(out, indent=1))
        print(f"fingerprints written to {HASH_FILE}")
        return 0
    print("bitwise comparison with the recorded fingerprints: "
          + ("all identical" if same else "DIFFERENCES FOUND"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
