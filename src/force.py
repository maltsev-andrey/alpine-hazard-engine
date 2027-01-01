#!/usr/bin/env python3
"""Phase 2c, step 3: diagnostics of a run for the benchmark.

Force history
    Kang et al. (2026, Supplementary Information S1) compute the force of the
    flow on the ground as  F(t) = -M a_com(t),  the mass times the acceleration
    of the centre of mass, with a constant mass M = volume x bulk density.
    Here the velocity of the centre of mass is taken from the momentum of the
    flow, V = sum(h U) / sum(h) with U = (u, v, u zx + v zy), so only one time
    derivative has to be formed numerically. Components: x east, y north,
    z up (grid rows run from south to north).

Footprint
    The largest thickness every cell has seen, for the "dynamic footprint"
    (cells that ever exceeded 0.05 m) behind the trimline ratio.

Nothing here changes the solver: Recorder is a monitor for flow_ref.run().
"""
import numpy as np
from scipy import signal

import config as C


class Recorder:
    """Monitor for flow_ref.run(): momentum sums per step and the largest thickness."""

    def __init__(self, geo, state=None):
        self.geo = geo
        self.t, self.vol, self.px, self.py, self.pz = [], [], [], [], []
        self.h_max_m = None
        if state is not None:
            self(state)

    def __call__(self, st):
        a = self.geo.cell_area_m2
        self.t.append(st.t_s)
        self.vol.append(float(np.sum(st.h_m)) * a)
        self.px.append(float(np.sum(st.qx_m2_s)) * a)
        self.py.append(float(np.sum(st.qy_m2_s)) * a)
        self.pz.append(float(np.sum(st.qx_m2_s * self.geo.zx + st.qy_m2_s * self.geo.zy)) * a)
        self.h_max_m = st.h_m.copy() if self.h_max_m is None else np.maximum(self.h_max_m, st.h_m)

    def com_velocity(self):
        """Times [s] and velocity of the centre of mass, shape (3, n) [m/s]."""
        vol = np.array(self.vol)
        return np.array(self.t), np.array([self.px, self.py, self.pz]) / vol

    def footprint(self, h_min_m=C.BENCH_FOOTPRINT_H_M):
        return self.h_max_m > h_min_m


def force_history(t_s, v_com_m_s, mass_kg, dt_s=0.5):
    """F = -M dV/dt on a uniform time axis. Returns t [s], F with shape (3, n) [N]."""
    t = np.arange(0.0, t_s[-1] + 0.5 * dt_s, dt_s)
    v = np.array([np.interp(t, t_s, c) for c in v_com_m_s])
    return t, -mass_kg * np.gradient(v, dt_s, axis=1)


def bandpass(y, dt_s, band_s=C.BENCH_FORCE_BAND_S, order=2):
    """Zero-phase Butterworth band-pass between the periods band_s = (short, long).
    Applied forward and backward, so the gain at the two corner periods is 0.5."""
    sos = signal.butter(order, [1.0 / band_s[1], 1.0 / band_s[0]], btype="bandpass",
                        fs=1.0 / dt_s, output="sos")
    return signal.sosfiltfilt(sos, y, axis=-1)


def xcorr(a, b, max_lag):
    """Normalised cross-correlation of two series for lags -max_lag..max_lag samples.

    cc[k] belongs to lag = k - max_lag; a positive lag means that b is late:
    b(t) looks like a(t - lag). Normalised with the energies of the two
    overlapping parts, so a shifted copy gives exactly 1 at its lag (the
    normalisation of ObsPy's correlate_template, which the paper uses).
    """
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    lags = np.arange(-max_lag, max_lag + 1)
    cc = np.zeros(lags.size)
    for i, k in enumerate(lags):
        pa, pb = (a[:a.size - k], b[k:]) if k >= 0 else (a[-k:], b[:b.size + k])
        norm = np.sqrt(np.sum(pa * pa) * np.sum(pb * pb))
        if norm > 0.0:
            cc[i] = np.sum(pa * pb) / norm
    return lags, cc


def best_common_lag(fa, fb, max_lag):
    """One lag for all components: the one with the largest median correlation
    (the rule of Kang et al. 2026, S1). Returns lag [samples], median cc, cc per component."""
    ccs = np.array([xcorr(fa[i], fb[i], max_lag)[1] for i in range(fa.shape[0])])
    med = np.median(ccs, axis=0)
    k = int(np.argmax(med))
    return k - max_lag, float(med[k]), ccs[:, k]
