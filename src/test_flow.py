#!/usr/bin/env python3
"""Phase 2a: verification of the reference solver flow_ref.py (steps S1 to S7).

No real terrain and no downloaded data. Every case has an exact or analytic
answer; tolerances are fixed in this file.

  S1  rest states: flat layer, layer on a slope below the friction angle,
      pile with flanks below the friction angle
  S2  volume conservation: closed box, and open boundaries with outflow accounting
  S3  uniform layer on an infinite incline, Coulomb: u = g cos^2 (tan(theta) - mu) t
  S4  finite block, Coulomb: centre-of-mass motion while accelerating and while
      decelerating, and a frozen deposit after it stops
  S5  Voellmy terminal velocity: U = sqrt(xi h_normal (sin(theta) - mu cos(theta)))
  S6  dam break on a dry incline with friction against the analytic profile
      of the Savage-Hutter model (pressure g cos^4 along the fall line)
  S7  positivity on rough terrain with wet/dry fronts; symmetry of a radial collapse

Run:  python test_flow.py
"""
import sys

import numpy as np

import flow_ref as F

G = F.G_M_S2
results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def incline(nx, ny, dx_m, theta_deg):
    """Plane falling toward +x. Returns z and the x coordinates of the cell centres."""
    x = (np.arange(nx) + 0.5) * dx_m
    z = -np.tan(np.radians(theta_deg)) * x
    return np.tile(z, (ny, 1)), x


def s1_rest():
    # a: flat bed, uniform layer, closed box
    geo = F.Geometry(np.zeros((40, 40)), 5.0)
    par = F.Params(mu=0.3, bc_x="wall", bc_y="wall")
    st = F.new_state(np.full((40, 40), 5.0))
    h0 = st.h_m.copy()
    F.run(st, geo, par, 20.0)
    check("S1a flat layer at rest",
          np.all(st.qx_m2_s == 0) and np.all(st.qy_m2_s == 0) and np.array_equal(st.h_m, h0),
          f"{st.steps} steps, max |q| {np.max(np.abs(st.qx_m2_s)):.1e}, thickness unchanged")

    # b: uniform layer on a 20 degree slope, friction angle 25 degrees
    z, _ = incline(64, 4, 5.0, 20.0)
    geo = F.Geometry(z, 5.0)
    par = F.Params(mu=np.tan(np.radians(25.0)), bc_x="periodic", bc_y="periodic")
    st = F.new_state(np.full(z.shape, 3.0))
    F.run(st, geo, par, 20.0)
    check("S1b layer on a slope below the friction angle",
          np.all(st.qx_m2_s == 0) and np.all(st.h_m == 3.0),
          f"{st.steps} steps, max |q| {np.max(np.abs(st.qx_m2_s)):.1e}")

    # c: conical pile, flank 15 degrees, friction angle 25 degrees, flat bed.
    # A cone on a square grid has a staircase toe. It may settle once; the
    # settlement has to be small against one stair step, stay at the toe,
    # freeze, and shrink when the grid is refined.
    def pile(n, dx, flank_deg, t_end):
        yy, xx = np.mgrid[0:n, 0:n]
        r = np.hypot(xx - n // 2, yy - n // 2) * dx
        h0 = np.maximum(0.0, 12.0 - np.tan(np.radians(flank_deg)) * r)
        g = F.Geometry(np.zeros((n, n)), dx)
        s_ = F.new_state(h0)
        F.run(s_, g, F.Params(mu=np.tan(np.radians(25.0))), t_end)
        return g, s_, h0, r

    n, dx = 81, 2.0
    geo, st, h, r = pile(n, dx, 15.0, 20.0)
    par = F.Params(mu=np.tan(np.radians(25.0)))
    h20 = st.h_m.copy()
    F.run(st, geo, par, 40.0)
    d = st.h_m - h
    stair_m = dx * np.tan(np.radians(15.0))
    r_toe = 12.0 / np.tan(np.radians(15.0))
    moved = d != 0
    near_toe = np.all(np.abs(r[moved] - r_toe) < 3 * dx) if moved.any() else True
    _, st_fine, h_fine, _ = pile(161, 1.0, 15.0, 20.0)
    settle, settle_fine = np.max(np.abs(d)), np.max(np.abs(st_fine.h_m - h_fine))
    check("S1c pile with flanks below the friction angle",
          np.all(st.qx_m2_s == 0) and np.all(st.qy_m2_s == 0) and np.array_equal(st.h_m, h20)
          and settle < 0.05 * stair_m and near_toe and st.h_m.max() == h.max()
          and settle_fine < settle and np.all(st_fine.qx_m2_s == 0),
          f"at rest and frozen between 20 s and 40 s; the staircase toe settled once by "
          f"{settle * 1e3:.1f} mm ({settle / stair_m:.1%} of one {stair_m * 1e3:.0f} mm stair step) "
          f"in {np.count_nonzero(moved)} edge cells; on a 1 m grid the settlement is "
          f"{settle_fine * 1e3:.1f} mm")

    # d: the same pile with flanks at 35 degrees must move
    geo, st, h, _ = pile(n, dx, 35.0, 5.0)
    v_err = abs(st.h_m.sum() - h.sum()) / h.sum()
    check("S1d pile above the friction angle collapses",
          st.h_m.max() < 0.9 * h.max() and v_err < 1e-12,
          f"peak {h.max():.2f} m -> {st.h_m.max():.2f} m after 5 s, volume error {v_err:.1e}")


def column(n, dx, radius_m, height_m):
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx - (n - 1) / 2.0, yy - (n - 1) / 2.0) * dx
    return np.where(r < radius_m, height_m, 0.0)


def s2_volume():
    n, dx = 64, 2.0
    geo = F.Geometry(np.zeros((n, n)), dx)
    h = column(n, dx, 30.0, 10.0)
    v0 = h.sum() * geo.cell_area_m2

    st = F.new_state(h)
    F.run(st, geo, F.Params(mu=0.1, bc_x="wall", bc_y="wall"), 30.0)
    err = abs(F.volume_m3(st, geo) - st.clipped_m3 - v0) / v0
    check("S2a volume in a closed box", err < 1e-12 and st.outflow_m3 == 0.0,
          f"{st.steps} steps, relative error {err:.1e}, reached the walls: "
          f"{st.h_m[:, 0].max() > 0}")

    st = F.new_state(h)
    F.run(st, geo, F.Params(mu=0.02), 30.0)
    err = abs(F.volume_m3(st, geo) + st.outflow_m3 - st.clipped_m3 - v0) / v0
    check("S2b volume with open boundaries", err < 1e-12 and st.outflow_m3 > 0.01 * v0,
          f"left the domain {st.outflow_m3 / v0:.1%}, balance error {err:.1e}")


def s3_uniform_acceleration():
    theta, mu, dx = 30.0, np.tan(np.radians(18.0)), 5.0
    z, _ = incline(32, 4, dx, theta)
    geo = F.Geometry(z, dx)
    par = F.Params(mu=mu, bc_x="periodic", bc_y="periodic")
    st = F.new_state(np.full(z.shape, 4.0))
    F.run(st, geo, par, 10.0)
    c2 = np.cos(np.radians(theta)) ** 2
    exact = G * c2 * (np.tan(np.radians(theta)) - mu) * st.t_s
    u = st.qx_m2_s / st.h_m
    err = np.max(np.abs(u - exact)) / exact
    check("S3 uniform layer on an incline, Coulomb", err < 1e-10,
          f"u = {u.mean():.6f} m/s, exact {exact:.6f}, relative error {err:.1e}")


def centre_x(st, x):
    return float((st.h_m.sum(axis=0) * x).sum() / st.h_m.sum())


def s4_block():
    dx, nx, ny, u0 = 2.0, 1500, 3, 12.0
    theta = 25.0
    tan_t, c2 = np.tan(np.radians(theta)), np.cos(np.radians(theta)) ** 2
    z, x = incline(nx, ny, dx, theta)
    geo = F.Geometry(z, dx)
    h = np.tile(np.where((x > 300) & (x < 500), 6.0, 0.0), (ny, 1))

    # accelerating: friction angle 15 degrees
    mu = np.tan(np.radians(15.0))
    a = G * c2 * (tan_t - mu)
    st = F.new_state(h, u_m_s=u0)
    x0 = centre_x(st, x)
    F.run(st, geo, F.Params(mu=mu, bc_y="periodic"), 12.0)
    travelled = centre_x(st, x) - x0
    exact = u0 * st.t_s + 0.5 * a * st.t_s ** 2
    err = abs(travelled - exact) / exact
    check("S4a block accelerating, centre of mass", err < 0.01 and st.outflow_m3 == 0.0,
          f"travelled {travelled:.2f} m, exact {exact:.2f} m, error {err:.2%}")

    # decelerating: friction angle 35 degrees
    mu = np.tan(np.radians(35.0))
    a = G * c2 * (tan_t - mu)
    t_stop = -u0 / a
    st = F.new_state(h, u_m_s=u0)
    F.run(st, geo, F.Params(mu=mu, bc_y="periodic"), 0.6 * t_stop)
    travelled = centre_x(st, x) - x0
    exact = u0 * st.t_s + 0.5 * a * st.t_s ** 2
    err = abs(travelled - exact) / exact
    check("S4b block decelerating, centre of mass", err < 0.01,
          f"at 0.6 t_stop: travelled {travelled:.2f} m, exact {exact:.2f} m, error {err:.2%}")

    F.run(st, geo, F.Params(mu=mu, bc_y="periodic"), 2.0 * t_stop)
    h_a = st.h_m.copy()
    at_rest = np.all(st.qx_m2_s == 0)
    F.run(st, geo, F.Params(mu=mu, bc_y="periodic"), 3.0 * t_stop)
    runout = centre_x(st, x) - x0

    # the same case on a grid twice as coarse: the runout must be grid-converged
    dxc = 2 * dx
    zc, xc = incline(nx // 2, ny, dxc, theta)
    stc = F.new_state(np.tile(np.where((xc > 300) & (xc < 500), 6.0, 0.0), (ny, 1)), u_m_s=u0)
    xc0 = centre_x(stc, xc)
    F.run(stc, F.Geometry(zc, dxc), F.Params(mu=mu, bc_y="periodic"), 3.0 * t_stop)
    runout_c = centre_x(stc, xc) - xc0
    rigid = u0 * t_stop + 0.5 * a * t_stop ** 2
    check("S4c block stops and the deposit is frozen",
          at_rest and np.array_equal(st.h_m, h_a) and abs(runout_c / runout - 1) < 0.01,
          f"at rest by 2 t_stop and unchanged at 3 t_stop; runout {runout:.2f} m at {dx:g} m, "
          f"{runout_c:.2f} m at {dxc:g} m ({runout_c / runout - 1:+.2%}); "
          f"a rigid block would stop at {rigid:.2f} m, the spreading mass goes "
          f"{runout / rigid - 1:+.1%} further")


def s5_voellmy():
    theta, mu, xi, hv, dx = 30.0, np.tan(np.radians(10.0)), 1500.0, 4.0, 5.0
    z, _ = incline(32, 4, dx, theta)
    geo = F.Geometry(z, dx)
    par = F.Params(mu=mu, xi_m_s2=xi, bc_x="periodic", bc_y="periodic")
    st = F.new_state(np.full(z.shape, hv))
    F.run(st, geo, par, 400.0, dt_max_s=0.05)
    th = np.radians(theta)
    exact = np.sqrt(xi * hv * np.cos(th) * (np.sin(th) - mu * np.cos(th)))   # along the slope
    u = st.qx_m2_s / st.h_m
    speed = float(np.mean(u)) / np.cos(th)
    err = abs(speed - exact) / exact
    check("S5 Voellmy terminal velocity", err < 1e-6,
          f"{speed:.6f} m/s along the slope, exact {exact:.6f}, relative error {err:.1e}")


def dam_break(nx, dx, t_end):
    theta, mu, h0 = 20.0, np.tan(np.radians(10.0)), 10.0
    z, x = incline(nx, 3, dx, theta)
    geo = F.Geometry(z, dx)
    x_dam = 0.35 * nx * dx
    st = F.new_state(np.tile(np.where(x < x_dam, h0, 0.0), (3, 1)))
    F.run(st, geo, F.Params(mu=mu, bc_y="periodic"), t_end)
    c2 = np.cos(np.radians(theta)) ** 2
    g_p = G * c2 * c2                             # pressure along the fall line: g cos^4
    m = G * c2 * (np.tan(np.radians(theta)) - mu)
    c0 = np.sqrt(g_p * h0)
    xi_ = (x - x_dam - 0.5 * m * st.t_s ** 2) / st.t_s
    exact = np.where(xi_ < -c0, h0, np.where(xi_ > 2 * c0, 0.0, (2 * c0 - xi_) ** 2 / (9 * g_p)))
    num = st.h_m[1]
    sel = (x > 0.1 * nx * dx)                    # away from the upstream boundary
    l1 = float(np.sum(np.abs(num - exact)[sel]) / np.sum(exact[sel]))
    level = 0.05 * h0                             # front = last cell above 5% of h0
    x_num = x[np.where(num > level)[0].max()]
    x_ex = x_dam + 0.5 * m * st.t_s ** 2 + st.t_s * (2 * c0 - 3 * np.sqrt(g_p * level))
    return l1, x_num - x_ex, st


def s6_dam_break():
    l1_c, df_c, _ = dam_break(400, 4.0, 8.0)
    l1_f, df_f, st = dam_break(800, 2.0, 8.0)
    order = np.log2(l1_c / l1_f)
    check("S6 dam break on a dry incline with friction",
          l1_f < 0.02 and abs(df_f) < 3 * 2.0 and l1_f < l1_c,
          f"L1 error {l1_c:.3%} at 4 m, {l1_f:.3%} at 2 m (order {order:.2f}); "
          f"front offset {df_c:+.1f} m and {df_f:+.1f} m")


def s7_positivity_symmetry():
    rng = np.random.default_rng(7)
    n, dx = 96, 4.0
    yy, xx = np.mgrid[0:n, 0:n]
    z = -0.45 * xx * dx + 6.0 * np.sin(xx / 5.0) * np.cos(yy / 7.0) + rng.normal(0, 0.8, (n, n))
    geo = F.Geometry(z, dx)
    h = column(n, dx, 60.0, 15.0) * (xx < 40)
    v0 = h.sum() * geo.cell_area_m2
    lowest = [0.0]
    bad = [False]

    def monitor(st):
        lowest[0] = min(lowest[0], float(st.h_m.min()))
        bad[0] = bad[0] or not (np.all(np.isfinite(st.h_m)) and np.all(np.isfinite(st.qx_m2_s))
                                and np.all(np.isfinite(st.qy_m2_s)))

    st = F.new_state(h)
    F.run(st, geo, F.Params(mu=0.25, xi_m_s2=800.0), 40.0, monitor=monitor)
    err = abs(F.volume_m3(st, geo) + st.outflow_m3 - st.clipped_m3 - v0) / v0
    check("S7a positivity on rough terrain",
          lowest[0] >= 0.0 and not bad[0] and st.clipped_m3 / v0 < 1e-9 and err < 1e-12
          and st.capped_cells == 0,
          f"{st.steps} steps, min thickness {lowest[0]:.1e} m, clipped {st.clipped_m3 / v0:.1e} "
          f"of the volume, balance error {err:.1e}, speed cap used {st.capped_cells} times")

    n, dx = 65, 2.0
    geo = F.Geometry(np.zeros((n, n)), dx)
    st = F.new_state(column(n, dx, 24.0, 12.0))
    F.run(st, geo, F.Params(mu=0.2), 6.0)
    asym = max(np.max(np.abs(st.h_m - st.h_m.T)), np.max(np.abs(st.h_m - st.h_m[::-1, :])),
               np.max(np.abs(st.h_m - st.h_m[:, ::-1])), np.max(np.abs(st.qx_m2_s - st.qy_m2_s.T)))
    check("S7b symmetry of a radial collapse", asym < 1e-10,
          f"largest asymmetry {asym:.1e} m (thickness up to {st.h_m.max():.2f} m, "
          f"spread to radius {np.count_nonzero(st.h_m[n // 2] > 0) * dx / 2:.0f} m)")


def main():
    for group in (s1_rest, s2_volume, s3_uniform_acceleration, s4_block, s5_voellmy,
                  s6_dam_break, s7_positivity_symmetry):
        group()
    print(f"\nflow_ref verification: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
