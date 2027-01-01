#!/usr/bin/env python3
"""Phase 2c, step 3: verification of the force history and its filters, S11.

  S11a  block sliding down an incline and stopping: while all of it slides the
        force is constant and known, F = -M g cos^2 (tan(theta) - mu)
        (1, 0, -tan(theta)); then zero. Compared early in the slide, because
        the thin edges of the spreading block stop before the bulk and from
        then on the force is smaller than that of a rigid block.
  S11b  frictionless swing through a valley: force in time against the same
        quantity from a cloud of point masses (includes the vertical part)
  S11c  band-pass 15 to 180 s: gain for periods inside and outside the band
  S11d  cross-correlation: a shifted copy is found at its lag, and one common
        lag is chosen for three components

Tolerances are fixed in this file.

Run:  python test_force.py
"""
import sys

import numpy as np

import flow_ref as F
import force as FO
import test_curvature as TC

G = F.G_M_S2
RHO = 1472.0
results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def s11a_block():
    dx, nx, u0, theta, delta = 2.0, 1500, 12.0, 25.0, 35.0
    tan_t, mu = np.tan(np.radians(theta)), np.tan(np.radians(delta))
    x = (np.arange(nx) + 0.5) * dx
    geo = F.Geometry(np.tile(-tan_t * x, (3, 1)), dx)
    h = np.tile(np.where((x > 300) & (x < 500), 6.0, 0.0), (3, 1))
    st = F.new_state(h, u_m_s=u0)
    mass = RHO * F.volume_m3(st, geo)
    a = G / (1.0 + tan_t * tan_t) * (tan_t - mu)           # < 0
    t_stop = -u0 / a
    rec = FO.Recorder(geo, st)
    F.run(st, geo, F.Params(mu=mu, bc_y="periodic"), 2.5 * t_stop, monitor=rec)
    t, f = FO.force_history(*rec.com_velocity(), mass, dt_s=0.05)
    sliding = (t > 0.05 * t_stop) & (t < 0.3 * t_stop)
    late = (t > 0.5 * t_stop) & (t < 0.7 * t_stop)
    exact = -mass * a * np.array([1.0, 0.0, -tan_t])
    fx, fz = f[0][sliding].mean(), f[2][sliding].mean()
    rest = np.max(np.abs(f[:, t > 2.0 * t_stop])) / abs(exact[0])
    ok = abs(fx / exact[0] - 1) < 0.01 and abs(fz / exact[2] - 1) < 0.01 and rest < 1e-6 \
        and np.max(np.abs(f[1])) == 0.0
    check("S11a force of a sliding block", ok,
          f"horizontal {fx:.4e} N, exact {exact[0]:.4e} ({fx / exact[0] - 1:+.2%}); vertical "
          f"{fz:.4e} N, exact {exact[2]:.4e} ({fz / exact[2] - 1:+.2%}); between 0.5 and "
          f"0.7 t_stop {f[0][late].mean() / exact[0] - 1:+.2%} (edges already at rest); after "
          f"the stop {rest:.1e} of the sliding value")


def cloud_velocity(s0, w, t_end, dt=2.0e-3):
    """Mean horizontal and vertical velocity of frictionless point masses in the valley."""
    a = TC.A_VALLEY

    def f(s, v):
        return v, -(G + a * v * v) * a * s / (1.0 + a * a * s * s)

    s, v = s0.astype(float).copy(), np.zeros(s0.size)
    ts, vx, vz = [0.0], [0.0], [0.0]
    for i in range(int(round(t_end / dt))):
        k1 = f(s, v)
        k2 = f(s + 0.5 * dt * k1[0], v + 0.5 * dt * k1[1])
        k3 = f(s + 0.5 * dt * k2[0], v + 0.5 * dt * k2[1])
        k4 = f(s + dt * k3[0], v + dt * k3[1])
        s = s + dt / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        v = v + dt / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        ts.append((i + 1) * dt)
        vx.append(float(np.sum(w * v) / np.sum(w)))
        vz.append(float(np.sum(w * a * s * v) / np.sum(w)))
    return np.array(ts), np.array([vx, np.zeros(len(vx)), vz])


def s11b_valley():
    dx, t_end = 1.0, 9.0
    nx = 200
    x = (np.arange(nx) + 0.5) * dx - 100.0
    z = np.tile(0.5 * TC.A_VALLEY * x * x, (3, 1))
    h = np.tile(0.3 * np.maximum(1.0 - ((x - TC.S_START_M) / 6.0) ** 2, 0.0), (3, 1))
    geo = F.Geometry(z, dx)
    st = F.new_state(h)
    mass = RHO * F.volume_m3(st, geo)
    rec = FO.Recorder(geo, st)
    F.run(st, geo, F.Params(mu=0.0, bc_y="periodic", h_dry_m=TC.H_DRY_M), t_end, monitor=rec)
    t, f = FO.force_history(*rec.com_velocity(), mass, dt_s=0.05)
    wet = h[0] > 0.0
    tc, fc = FO.force_history(*cloud_velocity(x[wet], h[0][wet], t_end), mass, dt_s=0.05)
    n = min(t.size, tc.size)
    scale = np.max(np.abs(fc))
    ex = np.max(np.abs(f[0, :n] - fc[0, :n])) / scale
    ez = np.max(np.abs(f[2, :n] - fc[2, :n])) / scale
    check("S11b force in time for the swing through a valley", ex < 0.03 and ez < 0.03,
          f"largest difference to the point masses: horizontal {ex:.2%}, vertical {ez:.2%} of "
          f"the peak force; peak vertical/horizontal = "
          f"{np.max(np.abs(fc[2])) / np.max(np.abs(fc[0])):.2f}")


def s11c_bandpass():
    dt = 0.5
    t = np.arange(0.0, 4000.0, dt)
    mid = (t > 1000.0) & (t < 3000.0)
    gains = {}
    for period in (5.0, 15.0, 50.0, 180.0, 1000.0):
        y = np.sin(2.0 * np.pi * t / period)
        gains[period] = float(np.max(np.abs(FO.bandpass(y, dt)[mid])))
    ok = gains[50.0] > 0.95 and gains[5.0] < 0.02 and gains[1000.0] < 0.05 \
        and 0.45 < gains[15.0] < 0.55 and 0.45 < gains[180.0] < 0.55
    check("S11c band-pass 15 to 180 s", ok,
          "gain " + ", ".join(f"{g:.3f} at {p:g} s" for p, g in gains.items())
          + " (0.5 at the corner periods: the filter runs forward and backward)")


def s11d_lag():
    rng = np.random.default_rng(7)
    dt = 0.5
    base = FO.bandpass(rng.standard_normal((3, 800)), dt)
    shift = 9
    late = np.roll(base, shift, axis=1)
    late[:, :shift] = 0.0
    late[1] *= -1.0                               # one component anticorrelated
    lag, med, ccs = FO.best_common_lag(base, late, 40)
    lag1, _, _ = FO.best_common_lag(base[:1], late[:1], 40)
    check("S11d cross-correlation and common lag",
          lag == shift and lag1 == shift and med > 0.999 and ccs[1] < -0.999,
          f"shift of {shift} samples found as {lag}; correlation per component "
          + ", ".join(f"{c:+.3f}" for c in ccs) + f"; median {med:.3f}")


def main():
    for case in (s11a_block, s11b_valley, s11c_bandpass, s11d_lag):
        case()
    print(f"\nforce verification: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
