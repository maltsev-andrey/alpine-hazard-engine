#!/usr/bin/env python3
"""Phase 2c, step 2b: verification of the projected pressure term, S10.

The thickness gradient must act with g cos^4(theta) along the fall line and
with g cos^2(theta) across it (Savage-Hutter on a plane; SHALTOP on general
terrain). Until this step the solver used g cos^2 in every direction.

Exact solutions used
  * simple waves on an inclined plane (see test_convergence.py), travelling
    along the fall line or across it, with the plane aligned with the grid
    or turned by 45 degrees. Their speed is sqrt(g_p h); g_p is the quantity
    under test.
  * the rest state of the model, h cos^2 + z = constant, in a bowl. It holds
    only if the terms with the gradient of cos^2 are right.

  S10a  wave across the slope, slope along a grid axis        g_p = g cos^2
  S10b  wave along the fall line, fall line at 45 degrees     g_p = g cos^4
        (uses the mixed term M_xy)
  S10c  wave across the slope, fall line at 45 degrees        g_p = g cos^2
  S10d  rest state in a parabolic trough, three grids
  S10e  rest state in a round bowl (two-dimensional)
  S10f  Params.pressure = "isotropic" reproduces the fingerprints of step 1
        bit for bit

The wave along the fall line with the slope along a grid axis is S8a in
test_convergence.py.

Acceptance, fixed in this file: observed order at least 1.6 on the finest
pair of grids for the waves. Along the fall line the same case run with the
isotropic pressure must be at least 10 times further from the exact
solution; across the slope the two forms are the same model, so there the
isotropic run only has to agree within 5%. For the rest states a thickness change below 0.5% of the depth (trough, 1 m grid)
and 1% (bowl, 2 m grid), decreasing with the grid size.

Run:  python test_pressure.py
"""
import json
import sys

import numpy as np

import config as C
import flow_cases as FC
import flow_ref as F
from test_convergence import simple_wave_c

G = F.G_M_S2
THETA_DEG = 30.0
H0, AMP = 4.0, 0.1
results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def wave_on_plane(n, side, fall, travel, t_end, pressure="projected"):
    """Simple wave on a periodic square of an inclined plane, without friction.

    fall, travel: unit vectors (x, y) of the fall line and of the wave. The
    whole field accelerates uniformly down the fall line; in that frame the
    wave is the frictionless simple wave with g_p = g cos^4 if it travels
    along the fall line and g cos^2 if it travels across it.
    Returns the mean absolute thickness error [m].
    """
    tan_t = np.tan(np.radians(THETA_DEG))
    cos2 = 1.0 / (1.0 + tan_t * tan_t)
    along = abs(fall[0] * travel[0] + fall[1] * travel[1]) > 0.5
    g_p = G * cos2 * (cos2 if along else 1.0)
    m = G * cos2 * tan_t                          # acceleration down the fall line
    dx = side / n
    xc = (np.arange(n) + 0.5) * dx
    xx, yy = np.meshgrid(xc, xc)
    z = -tan_t * (fall[0] * xx + fall[1] * yy)
    s = travel[0] * xx + travel[1] * yy
    # wavelength so that the pattern is periodic on the square
    period = side * max(abs(travel[0]), abs(travel[1]))
    c0 = np.sqrt(g_p * H0)

    def c_init(q):
        return np.sqrt(g_p * H0 * (1.0 + AMP * np.cos(2.0 * np.pi * q / period)))

    c = c_init(s)
    h = c * c / g_p
    us = 2.0 * (c - c0)
    st = F.State(h_m=h.copy(), qx_m2_s=h * us * travel[0], qy_m2_s=h * us * travel[1])
    par = F.Params(mu=0.0, bc_x="periodic", bc_y="periodic", pressure=pressure)
    F.run(st, F.Geometry(z, dx), par, t_end)
    t = st.t_s
    shift = 0.5 * m * t * t if along else 0.0     # the wave rides with the field
    ce = simple_wave_c(s - shift, t, c_init, c0)
    return float(np.mean(np.abs(st.h_m - ce * ce / g_p)))


def wave_case(name, fall, travel, grids, side, t_end):
    errs = [wave_on_plane(n, side, fall, travel, t_end) for n in grids]
    old = wave_on_plane(grids[-1], side, fall, travel, t_end, pressure="isotropic")
    orders = [np.log2(errs[i] / errs[i + 1]) for i in range(len(errs) - 1)]
    along = abs(fall[0] * travel[0] + fall[1] * travel[1]) > 0.5
    contrast = old > 10.0 * errs[-1] if along else abs(old / errs[-1] - 1.0) < 0.05
    check(name, orders[-1] >= 1.6 and contrast,
          "L1 error of h " + ", ".join(f"{e:.2e} m at {side / n:g} m" for e, n in zip(errs, grids))
          + "; orders " + ", ".join(f"{o:.2f}" for o in orders)
          + f"; isotropic pressure on the finest grid: {old:.2e} m "
          + (f"({old / errs[-1]:.0f} times larger)" if along else "(same model in this direction)"))


def s10_waves():
    r = 1.0 / np.sqrt(2.0)
    wave_case("S10a wave across the slope, slope along y", (0.0, 1.0), (1.0, 0.0),
              (50, 100, 200), 400.0, 6.0)
    wave_case("S10b wave along the fall line, fall line at 45 degrees", (r, r), (r, r),
              (50, 100, 200), 400.0, 6.0)
    wave_case("S10c wave across the slope, fall line at 45 degrees", (r, r), (r, -r),
              (50, 100, 200), 400.0, 6.0)


def rest_state(dx, pressure="projected", bowl=False, t_end=10.0):
    """Largest thickness change of the state h cos^2 + z = 20 m where h > 1 m."""
    a, level = 0.01, 20.0
    n = int(round(200.0 / dx))
    x = (np.arange(n) + 0.5) * dx - 100.0
    if bowl:
        xx, yy = np.meshgrid(x, x)
        z = 0.5 * a * (xx * xx + yy * yy)
    else:
        z = np.tile(0.5 * a * x * x, (3, 1))
    geo = F.Geometry(z, dx)
    h = np.maximum((level - z) / geo.cos2, 0.0)
    st = F.new_state(h)
    par = F.Params(mu=0.0, bc_y="outflow" if bowl else "periodic", pressure=pressure,
                   h_dry_m=1.0e-6)
    F.run(st, geo, par, t_end)
    return float(np.max(np.abs(st.h_m - h)[h > 1.0])), level, st.outflow_m3


def s10_rest():
    rows = [rest_state(dx) for dx in (4.0, 2.0, 1.0)]
    old, level, _ = rest_state(1.0, pressure="isotropic")
    d = [r[0] for r in rows]
    check("S10d rest state h cos^2 + z = const in a trough",
          d[2] < 0.005 * level and d[2] < d[1] < d[0] and old > 10.0 * d[2],
          f"largest thickness change after 10 s: {1000 * d[0]:.0f}, {1000 * d[1]:.0f}, "
          f"{1000 * d[2]:.0f} mm at 4, 2, 1 m (depth {level:g} m; orders "
          f"{np.log2(d[0] / d[1]):.2f}, {np.log2(d[1] / d[2]):.2f}); isotropic pressure: "
          f"{1000 * old:.0f} mm, it does not have this rest state")
    d2, level, out = rest_state(2.0, bowl=True, t_end=5.0)
    d4, _, _ = rest_state(4.0, bowl=True, t_end=5.0)
    old, _, _ = rest_state(2.0, pressure="isotropic", bowl=True, t_end=5.0)
    check("S10e rest state in a round bowl",
          d2 < 0.01 * level and d2 < d4 and old > 10.0 * d2 and out == 0.0,
          f"largest thickness change after 5 s: {1000 * d4:.0f} mm at 4 m, {1000 * d2:.0f} mm "
          f"at 2 m; isotropic pressure: {1000 * old:.0f} mm")


def s10f_step1():
    path = C.ROOT / "docs" / "reference" / "flow_ref_hashes_2c1.json"
    old = json.loads(path.read_text())
    bad = []
    for name in old:
        _, _, info = FC.run_case(name, pressure="isotropic")
        if info["sha256"] != old[name]["sha256"] or info["steps"] != old[name]["steps"]:
            bad.append(name)
    check("S10f isotropic pressure reproduces step 1 bit for bit", not bad,
          f"{len(old) - len(bad)} of {len(old)} fingerprints identical"
          + (f", different: {bad}" if bad else ""))


def main():
    for group in (s10_waves, s10_rest, s10f_step1):
        group()
    print(f"\npressure verification: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
