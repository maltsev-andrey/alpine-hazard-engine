#!/usr/bin/env python3
"""Phase 2b: convergence of the reference solver in space and time (step S8).

Test S6 (dam break) converges at order 0.7 because its solution has a kink
and a vanishing front. That says nothing about the formal order of the
scheme. The cases here are smooth, with an exact solution.

Exact solution used: a simple wave of the shallow-flow equations. On a
uniform incline with Coulomb friction, and as long as everything moves
downslope, the equations in the frame accelerating with
m = g cos^2(theta) (tan(theta) - mu) are the frictionless ones, and a
right-going simple wave obeys u' = 2 (c - c0), with c = sqrt(g_p h)
constant along dX/dt = 3 c - 2 c0. It stays smooth until the wave breaks.
For a wave along the fall line g_p = g cos^4(theta) (projected pressure,
the Savage-Hutter value in horizontal coordinates); until phase 2c step 2b
the solver and this test both used g cos^2(theta).

  S8a  space and time together: 1D simple wave on an incline with friction,
       grids of 8, 4, 2 and 1 m at fixed CFL
  S8b  time alone: fixed 2 m grid, time step halved three times, measured
       against a run with a much smaller step
  S8c  two dimensions: the same wave travelling diagonally across a flat
       periodic square, which exercises both sweeps
  S8d  a case with a front and a stop: runout of the decelerating block on
       4, 2 and 1 m grids (no exact solution, Richardson estimate)

  S8e  Voellmy friction in time: uniform layer accelerating toward its terminal
       velocity, exact tanh solution

Acceptance, fixed before the first run: observed L1 order at least 1.6 for
S8a and S8c (second-order scheme with a limiter that clips smooth extrema),
between 1.7 and 2.3 for S8b, monotone convergence for S8d. S8e was added
after S8a and S8b had exposed a first-order friction step; it pins the
remaining, intended first-order term (order 0.8 to 1.2).

Run:  python test_convergence.py
"""
import sys

import numpy as np

import flow_ref as F

G = F.G_M_S2
results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def simple_wave_c(s, t, c_init, c0):
    """c at position s (moving frame) and time t: solve s = s0 + (3 c(s0) - 2 c0) t."""
    s0 = s.copy()
    for _ in range(200):
        s0 = s - (3.0 * c_init(s0) - 2.0 * c0) * t
    return c_init(s0)


# ---------------------------------------------------------------- 1D incline
THETA, DELTA = 20.0, 17.0          # slope and friction angle [deg]
H0, AMP, L_M, U0 = 4.0, 0.1, 400.0, 10.0
T_END = 20.0


def wave_1d_setup(nx):
    dx = L_M / nx
    x = (np.arange(nx) + 0.5) * dx
    tan_t = np.tan(np.radians(THETA))
    geo = F.Geometry(np.tile(-tan_t * x, (3, 1)), dx)
    cos2 = 1.0 / (1.0 + tan_t * tan_t)
    g_psi = G * cos2
    g_p = g_psi * cos2                           # pressure along the fall line
    mu = np.tan(np.radians(DELTA))
    m = g_psi * (tan_t - mu)
    c0 = np.sqrt(g_p * H0)

    def c_init(s):
        return np.sqrt(g_p * H0 * (1.0 + AMP * np.cos(2.0 * np.pi * s / L_M)))

    c = c_init(x)
    h = c * c / g_p
    u = U0 + 2.0 * (c - c0)
    st = F.State(h_m=np.tile(h, (3, 1)), qx_m2_s=np.tile(h * u, (3, 1)),
                 qy_m2_s=np.zeros((3, nx)))
    par = F.Params(mu=mu, bc_x="periodic", bc_y="periodic")

    def exact(t):
        s = x - U0 * t - 0.5 * m * t * t
        ce = simple_wave_c(s, t, c_init, c0)
        return ce * ce / g_p, U0 + m * t + 2.0 * (ce - c0)

    return geo, par, st, exact


def s8a_space():
    errs, grids = [], (50, 100, 200, 400)
    for nx in grids:
        geo, par, st, exact = wave_1d_setup(nx)
        F.run(st, geo, par, T_END)
        h_ex, u_ex = exact(st.t_s)
        errs.append(float(np.mean(np.abs(st.h_m[1] - h_ex))))
        last = (st, h_ex, u_ex)
    orders = [np.log2(errs[i] / errs[i + 1]) for i in range(len(errs) - 1)]
    st, h_ex, u_ex = last
    u_err = float(np.max(np.abs(st.qx_m2_s[1] / st.h_m[1] - u_ex)))
    check("S8a simple wave on an incline, space and time",
          orders[-1] >= 1.6 and errs[-1] < errs[0],
          "L1 error of h " + ", ".join(f"{e:.2e} m at {L_M / n:g} m" for e, n in zip(errs, grids))
          + "; orders " + ", ".join(f"{o:.2f}" for o in orders)
          + f"; velocity reaches {u_ex.max():.1f} m/s, max error {u_err:.1e} m/s on the finest grid")


def s8b_time():
    nx = 200

    def run_fixed(dt):
        geo, par, st, _ = wave_1d_setup(nx)
        n = int(round(T_END / dt))
        for _ in range(n):
            F.step(st, geo, par, dt)
        return st.h_m[1].copy()

    dt0 = 0.02                                   # CFL about 0.24 at the end of the run
    ref = run_fixed(dt0 / 32)
    errs = [float(np.mean(np.abs(run_fixed(dt0 / k) - ref))) for k in (1, 2, 4)]
    orders = [np.log2(errs[i] / errs[i + 1]) for i in range(2)]
    check("S8b time step alone, fixed 2 m grid",
          all(1.7 <= o <= 2.3 for o in orders),
          "difference to a run with dt/32: " + ", ".join(f"{e:.2e} m" for e in errs)
          + " at dt, dt/2, dt/4; orders " + ", ".join(f"{o:.2f}" for o in orders))


# ---------------------------------------------------------------- 2D diagonal
def s8c_diagonal():
    h0, amp, side, t_end = 4.0, 0.1, 400.0, 12.0
    c0 = np.sqrt(G * h0)
    period = side / np.sqrt(2.0)
    errs, grids = [], (50, 100, 200)

    def c_init(s):
        return np.sqrt(G * h0 * (1.0 + amp * np.cos(2.0 * np.pi * s / period)))

    for n in grids:
        dx = side / n
        xc = (np.arange(n) + 0.5) * dx
        xx, yy = np.meshgrid(xc, xc)
        s = (xx + yy) / np.sqrt(2.0)
        c = c_init(s)
        h = c * c / G
        us = 2.0 * (c - c0)
        st = F.State(h_m=h.copy(), qx_m2_s=h * us / np.sqrt(2.0), qy_m2_s=h * us / np.sqrt(2.0))
        geo = F.Geometry(np.zeros((n, n)), dx)
        F.run(st, geo, F.Params(mu=0.0, bc_x="periodic", bc_y="periodic"), t_end)
        ce = simple_wave_c(s, st.t_s, c_init, c0)
        errs.append(float(np.mean(np.abs(st.h_m - ce * ce / G))))
        asym = float(np.max(np.abs(st.h_m - st.h_m.T)))
    orders = [np.log2(errs[i] / errs[i + 1]) for i in range(len(errs) - 1)]
    check("S8c simple wave travelling diagonally, two dimensions",
          orders[-1] >= 1.6 and asym < 1e-10,
          "L1 error of h " + ", ".join(f"{e:.2e} m at {side / n:g} m" for e, n in zip(errs, grids))
          + "; orders " + ", ".join(f"{o:.2f}" for o in orders)
          + f"; x-y asymmetry {asym:.1e} m")


# ---------------------------------------------------------------- front and stop
def s8d_runout():
    theta, delta, u0 = 25.0, 35.0, 12.0
    tan_t = np.tan(np.radians(theta))
    a = G / (1.0 + tan_t * tan_t) * (tan_t - np.tan(np.radians(delta)))
    t_stop = -u0 / a
    runs = []
    for dx in (4.0, 2.0, 1.0):
        nx = int(3000 / dx)
        x = (np.arange(nx) + 0.5) * dx
        geo = F.Geometry(np.tile(-tan_t * x, (3, 1)), dx)
        h = np.tile(np.where((x > 300) & (x < 500), 6.0, 0.0), (3, 1))
        st = F.new_state(h, u_m_s=u0)
        x0 = float((h.sum(axis=0) * x).sum() / h.sum())
        F.run(st, geo, F.Params(mu=np.tan(np.radians(delta)), bc_y="periodic"), 3.0 * t_stop)
        runs.append(float((st.h_m.sum(axis=0) * x).sum() / st.h_m.sum()) - x0)
    d1, d2 = runs[1] - runs[0], runs[2] - runs[1]
    order = np.log2(d1 / d2) if d1 * d2 > 0 else float("nan")
    limit = runs[2] + d2 / (2.0 ** order - 1.0) if order > 0 else float("nan")
    check("S8d runout of the stopping block",
          d1 * d2 > 0 and abs(d2) < abs(d1),
          f"{runs[0]:.3f}, {runs[1]:.3f}, {runs[2]:.3f} m at 4, 2, 1 m; observed order "
          f"{order:.2f}; Richardson limit {limit:.2f} m, so the 1 m grid is "
          f"{abs(runs[2] / limit - 1):.2%} from it")


def s8e_voellmy_time():
    """Uniform layer speeding up under Voellmy friction: dU/dt = D - k U^2,
    exact U(t) = U_inf tanh(sqrt(D k) t). The velocity-squared term is treated
    implicitly (robust for thin layers), so first order in time is expected."""
    theta, mu, xi, hv, t_end = 30.0, np.tan(np.radians(10.0)), 1500.0, 4.0, 10.0
    th = np.radians(theta)
    x = (np.arange(16) + 0.5) * 5.0
    geo = F.Geometry(np.tile(-np.tan(th) * x, (3, 1)), 5.0)
    par = F.Params(mu=mu, xi_m_s2=xi, bc_x="periodic", bc_y="periodic")
    drive = G * (np.sin(th) - mu * np.cos(th))
    k = G / (xi * hv * np.cos(th))
    exact = np.sqrt(drive / k) * np.tanh(np.sqrt(drive * k) * t_end)
    errs = []
    for dt in (0.04, 0.02, 0.01):
        st = F.new_state(np.full((3, 16), hv))
        for _ in range(int(round(t_end / dt))):
            F.step(st, geo, par, dt)
        errs.append(abs(float(st.qx_m2_s[1, 0] / st.h_m[1, 0]) / np.cos(th) - exact))
    orders = [np.log2(errs[i] / errs[i + 1]) for i in range(2)]
    check("S8e Voellmy transient, time step alone",
          all(0.8 <= o <= 1.2 for o in orders) and errs[-1] / exact < 1e-3,
          f"speed {exact:.3f} m/s after {t_end:g} s; errors " + ", ".join(f"{e:.2e}" for e in errs)
          + " m/s at dt 0.04, 0.02, 0.01 s; orders " + ", ".join(f"{o:.2f}" for o in orders)
          + " (first order by design)")


def main():
    for case in (s8a_space, s8b_time, s8c_diagonal, s8d_runout, s8e_voellmy_time):
        case()
    print(f"\nconvergence: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
