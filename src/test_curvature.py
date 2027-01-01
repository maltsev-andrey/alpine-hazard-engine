#!/usr/bin/env python3
"""Phase 2c, step 1: verification of the curvature (centripetal) term, S9.

The reference is not another flow code but point mechanics. A thin, small
blob moves almost like a cloud of independent point masses. For a point mass
on the valley  z = a s^2 / 2  (s = horizontal distance from the valley axis)
the exact equation of motion is

    s'' = -cos^2 (g + a s'^2) a s  -  mu cos^2 max(g + a s'^2, 0) sign(s')
    cos^2 = 1 / (1 + a^2 s^2)

Without friction this conserves energy: the speed at the valley floor is
sqrt(2 g drop). A model without the centripetal term a s'^2 arrives there too
slowly. The cloud is integrated with RK4 for every wet cell of the initial
blob and weighted with its thickness.

  S9a  frictionless swing through a valley: centre-of-mass path and speed at
       the valley floor, on three grids
  S9b  the same valley with Coulomb friction: path in time and rest position.
       (For a point mass in this valley the turning points do not depend on
       the centripetal term, because it scales driving force and friction by
       the same factor. Only the timing does. So the rest position tests the
       stopping logic, and the path in time tests the term.)
  S9c  valley axis at 45 degrees to the grid (uses the mixed derivative z_xy)
  S9d  fast flow over a crest: negative bed pressure, friction switched off
       (one time step, compared bit for bit with a frictionless step)
  S9e  curvature off and isotropic pressure reproduce the phase 2b fingerprints
       bit for bit
  S9f  time step alone on the curved valley: the scheme stays second order

Tolerances are fixed in this file. The blobs are 0.3 m thick, so the tests
run with a dry threshold of 1e-6 m: with the default of 0.01 m a layer this
thin leaves most of its mass behind (see the wiki page, "dry threshold").

Run:  python test_curvature.py
"""
import json
import sys

import numpy as np

import config as C
import flow_cases as FC
import flow_ref as F

G = F.G_M_S2
A_VALLEY = 0.01            # 1/m, radius of curvature 100 m at the valley floor
S_START_M = -60.0          # slope there: 0.6 (31 degrees)
TOL_PATH = 0.02            # of |S_START_M|
TOL_SPEED = 0.02
H_DRY_M = 1.0e-6
results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


# ------------------------------------------------------------------ point masses
def cloud(s0, w, mu, t_end, curvature=True, dt=2.0e-3):
    """RK4 for independent point masses. Returns times, mean position, mean speed."""
    a = A_VALLEY

    def acc(s, v):
        c2 = 1.0 / (1.0 + a * a * s * s)
        kap = a * v * v if curvature else 0.0
        drive = -c2 * (G + kap) * a * s
        fric = mu * c2 * np.maximum(G + kap, 0.0)
        return drive, fric

    s = s0.astype(float).copy()
    v = np.zeros_like(s)
    n = int(round(t_end / dt))
    ts, sm, vm = [0.0], [float(np.sum(w * s) / np.sum(w))], [0.0]
    for i in range(n):
        if mu == 0.0:
            def f(s_, v_):
                return v_, acc(s_, v_)[0]
            k1 = f(s, v)
            k2 = f(s + 0.5 * dt * k1[0], v + 0.5 * dt * k1[1])
            k3 = f(s + 0.5 * dt * k2[0], v + 0.5 * dt * k2[1])
            k4 = f(s + dt * k3[0], v + dt * k3[1])
            s = s + dt / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            v = v + dt / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        else:
            # friction with stopping: small explicit steps, a mass that friction
            # would reverse is set to rest and stays if the slope is below mu
            drive, fric = acc(s, v)
            moving = v != 0.0
            vn = v + dt * drive
            stop_m = moving & (np.abs(vn) <= dt * fric)
            go_m = moving & ~stop_m
            start = ~moving & (np.abs(drive) > fric)
            v = np.where(go_m, vn - dt * fric * np.sign(v),
                         np.where(start, dt * (drive - fric * np.sign(drive)), 0.0))
            s = s + dt * v
        ts.append((i + 1) * dt)
        sm.append(float(np.sum(w * s) / np.sum(w)))
        vm.append(float(np.sum(w * np.abs(v)) / np.sum(w)))
    return np.array(ts), np.array(sm), np.array(vm)


# ------------------------------------------------------------------ solver runs
def valley_1d(dx, mu, t_end, curvature=True):
    nx = int(round(200.0 / dx))
    x = (np.arange(nx) + 0.5) * dx - 100.0
    z = np.tile(0.5 * A_VALLEY * x * x, (3, 1))
    h = np.tile(0.3 * np.maximum(1.0 - ((x - S_START_M) / 6.0) ** 2, 0.0), (3, 1))
    geo = F.Geometry(z, dx)
    par = F.Params(mu=mu, bc_y="periodic", curvature=curvature, h_dry_m=H_DRY_M)
    st = F.new_state(h)
    track = [(0.0, np.sum(h * x) / np.sum(h), 0.0)]

    def monitor(s_):
        m = np.sum(s_.h_m)
        hs = np.where(s_.h_m > par.h_dry_m, s_.h_m, 1.0)
        speed = np.where(s_.h_m > par.h_dry_m, np.abs(s_.qx_m2_s) / hs, 0.0)
        track.append((s_.t_s, np.sum(s_.h_m * x) / m, np.sum(s_.h_m * speed) / m))

    F.run(st, geo, par, t_end, monitor=monitor)
    return st, geo, x, h[0], np.array(track)


def floor_speed(t, s, v):
    """Mean speed when the centre of mass crosses the valley axis for the first time."""
    i = int(np.argmax(s >= 0.0))
    f = (0.0 - s[i - 1]) / (s[i] - s[i - 1])
    return v[i - 1] + f * (v[i] - v[i - 1]), t[i - 1] + f * (t[i] - t[i - 1])


def s9a_swing():
    t_end = 9.0
    rows = []
    for dx in (2.0, 1.0, 0.5):
        st, geo, x, h0, tr = valley_1d(dx, 0.0, t_end)
        wet = h0 > 0.0
        t, sm, vm = cloud(x[wet], h0[wet], 0.0, t_end)
        path_err = np.max(np.abs(tr[:, 1] - np.interp(tr[:, 0], t, sm))) / abs(S_START_M)
        v_ref, t_ref = floor_speed(t, sm, vm)
        v_num, t_num = floor_speed(tr[:, 0], tr[:, 1], tr[:, 2])
        rows.append((dx, path_err, v_num, v_ref, t_num, t_ref, st.outflow_m3))
    _, _, _, _, tr0 = valley_1d(1.0, 0.0, t_end, curvature=False)
    v_off, _ = floor_speed(tr0[:, 0], tr0[:, 1], tr0[:, 2])
    v_exact = np.sqrt(2.0 * G * 0.5 * A_VALLEY * S_START_M ** 2)
    dx, perr, v_num, v_ref, t_num, t_ref, _ = rows[1]
    detail = ", ".join(f"{r[0]:g} m: {100 * r[1]:.2f}%" for r in rows)
    check("S9a path of the centre of mass through the valley",
          perr < TOL_PATH and rows[2][1] < rows[0][1] and all(r[6] == 0.0 for r in rows),
          f"largest deviation from the point-mass cloud, in % of the start distance: {detail}")
    check("S9a speed at the valley floor",
          abs(v_num / v_ref - 1.0) < TOL_SPEED and abs(v_off / v_ref - 1.0) > 2.0 * TOL_SPEED,
          f"solver {v_num:.2f} m/s, point masses {v_ref:.2f} m/s ({100 * (v_num / v_ref - 1):+.2f}%), "
          f"sqrt(2 g drop) = {v_exact:.2f} m/s; without the curvature term {v_off:.2f} m/s "
          f"({100 * (v_off / v_ref - 1):+.1f}%); arrival {t_num:.2f} s vs {t_ref:.2f} s")


def s9b_friction():
    mu, t_end = 0.25, 30.0
    st, geo, x, h0, tr = valley_1d(1.0, mu, t_end)
    wet = h0 > 0.0
    t, sm, _ = cloud(x[wet], h0[wet], mu, t_end, dt=5.0e-4)
    _, sm_off, _ = cloud(x[wet], h0[wet], mu, t_end, curvature=False, dt=5.0e-4)
    ref = np.interp(tr[:, 0], t, sm)
    path_err = np.max(np.abs(tr[:, 1] - ref)) / abs(S_START_M)
    path_off = np.max(np.abs(np.interp(tr[:, 0], t, sm_off) - ref)) / abs(S_START_M)
    s_num = tr[-1, 1]
    err = abs(s_num - sm[-1]) / abs(S_START_M)
    at_rest = bool(np.all(st.qx_m2_s == 0.0) and np.all(st.qy_m2_s == 0.0))
    vol_err = abs(F.volume_m3(st, geo) / (np.sum(h0) * 3 * geo.cell_area_m2) - 1.0)
    check("S9b valley with Coulomb friction, path in time",
          path_err < TOL_PATH and path_err < path_off / 3.0,
          f"largest deviation from the point masses {100 * path_err:.2f}% of the start "
          f"distance; point masses without the curvature term deviate by {100 * path_off:.1f}%")
    check("S9b valley with Coulomb friction, rest position",
          err < TOL_PATH and at_rest and vol_err < 1e-12,
          f"centre of mass at {s_num:+.2f} m, point masses {sm[-1]:+.2f} m "
          f"(difference {100 * err:.2f}% of the start distance); at rest {at_rest}, "
          f"volume error {vol_err:.1e}")


def s9c_diagonal():
    n, dx, t_end = 240, 1.0, 9.0
    yy, xx = np.mgrid[0:n, 0:n]
    xc = (xx + 0.5) * dx - 0.5 * n * dx
    yc = (yy + 0.5) * dx - 0.5 * n * dx
    s = (xc + yc) / np.sqrt(2.0)               # across the valley
    p = (xc - yc) / np.sqrt(2.0)               # along the valley axis
    z = 0.5 * A_VALLEY * s * s
    h = 0.3 * np.maximum(1.0 - ((s - S_START_M) ** 2 + p ** 2) / 36.0, 0.0)
    geo = F.Geometry(z, dx)
    par = F.Params(mu=0.0, h_dry_m=H_DRY_M)
    st = F.new_state(h)
    track = [(0.0, np.sum(h * s) / np.sum(h), 0.0, 0.0)]

    def monitor(s_):
        m = np.sum(s_.h_m)
        hs = np.where(s_.h_m > par.h_dry_m, s_.h_m, 1.0)
        sp = np.where(s_.h_m > par.h_dry_m, np.hypot(s_.qx_m2_s, s_.qy_m2_s) / hs, 0.0)
        track.append((s_.t_s, np.sum(s_.h_m * s) / m, np.sum(s_.h_m * sp) / m,
                      np.sum(s_.h_m * p) / m))

    F.run(st, geo, par, t_end, monitor=monitor)
    tr = np.array(track)
    wet = h > 0.0
    t, sm, vm = cloud(s[wet], h[wet], 0.0, t_end)
    path_err = np.max(np.abs(tr[:, 1] - np.interp(tr[:, 0], t, sm))) / abs(S_START_M)
    v_ref, _ = floor_speed(t, sm, vm)
    v_num, _ = floor_speed(tr[:, 0], tr[:, 1], tr[:, 2])
    drift = np.max(np.abs(tr[:, 3]))
    check("S9c valley at 45 degrees to the grid",
          path_err < TOL_PATH and abs(v_num / v_ref - 1.0) < TOL_SPEED and drift < 1e-9
          and st.outflow_m3 == 0.0,
          f"path deviation {100 * path_err:.2f}% of the start distance, floor speed "
          f"{v_num:.2f} vs {v_ref:.2f} m/s ({100 * (v_num / v_ref - 1):+.2f}%), "
          f"drift along the axis {drift:.1e} m")


def s9d_crest():
    nx, dx, a = 200, 1.0, 0.02
    x = (np.arange(nx) + 0.5) * dx - 100.0
    z = np.tile(-0.5 * a * x * x, (3, 1))
    h = np.tile(np.where(np.abs(x) < 5.0, 1.0, 0.0), (3, 1))
    geo = F.Geometry(z, dx)
    out = {}
    dt = 0.005
    for key, mu, curv in (("free", 0.0, True), ("rough", 0.5, True), ("flat_law", 0.5, False)):
        st = F.new_state(h, u_m_s=30.0)          # kappa = -a u^2 = -18 m/s2 < -g
        F.step(st, geo, F.Params(mu=mu, bc_y="periodic", curvature=curv), dt)
        out[key] = st
    same = (np.array_equal(out["free"].qx_m2_s, out["rough"].qx_m2_s)
            and np.array_equal(out["free"].h_m, out["rough"].h_m))
    lost = 1.0 - np.sum(out["flat_law"].qx_m2_s) / np.sum(out["free"].qx_m2_s)
    expect = dt * 0.5 * G / 30.0                 # mu g dt / u at the crest, cos = 1
    check("S9d negative bed pressure over a crest switches friction off",
          same and out["rough"].detached_cells > 0 and out["flat_law"].detached_cells == 0
          and abs(lost / expect - 1.0) < 0.05,
          f"one step with mu 0.5 equals the step with mu 0 bit for bit: {same}; "
          f"{out['rough'].detached_cells} detached cell updates; without the curvature term "
          f"friction removes {100 * lost:.4f}% of the momentum (mu g dt / u = {100 * expect:.4f}%)")


def s9e_phase2b():
    path = C.ROOT / "docs" / "reference" / "flow_ref_hashes_2b.json"
    old = json.loads(path.read_text())
    bad = []
    for name in old:
        _, _, info = FC.run_case(name, curvature=False, pressure="isotropic")
        if info["sha256"] != old[name]["sha256"] or info["steps"] != old[name]["steps"]:
            bad.append(name)
    check("S9e curvature off, isotropic pressure: phase 2b bit for bit", not bad,
          f"{len(old) - len(bad)} of {len(old)} fingerprints identical"
          + (f", different: {bad}" if bad else ""))


def s9f_time_order():
    def run(dt_max):
        nx, dx = 200, 1.0
        x = (np.arange(nx) + 0.5) * dx - 100.0
        z = np.tile(0.5 * A_VALLEY * x * x, (3, 1))
        h = np.tile(0.3 * np.maximum(1.0 - ((x - S_START_M) / 6.0) ** 2, 0.0), (3, 1))
        st = F.new_state(h)
        F.run(st, F.Geometry(z, dx), F.Params(mu=0.0, bc_y="periodic", h_dry_m=H_DRY_M),
              4.0, dt_max_s=dt_max)
        return st.h_m[1]

    ref = run(0.008 / 32.0)
    e = [float(np.sum(np.abs(run(dt) - ref))) for dt in (0.008, 0.004, 0.002)]
    o1, o2 = np.log2(e[0] / e[1]), np.log2(e[1] / e[2])
    check("S9f time step alone on the curved valley", o1 > 1.8 and o2 > 1.8,
          f"difference to a run with dt/32: {e[0]:.2e}, {e[1]:.2e}, {e[2]:.2e} m at dt 0.008, "
          f"0.004, 0.002 s; orders {o1:.2f}, {o2:.2f}")


def main():
    for group in (s9a_swing, s9b_friction, s9c_diagonal, s9d_crest, s9e_phase2b,
                  s9f_time_order):
        group()
    print(f"\ncurvature verification: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
