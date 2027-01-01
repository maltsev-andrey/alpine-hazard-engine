#!/usr/bin/env python3
"""Phase 2: CPU reference solver for thin granular flow on steep terrain.

Float64 NumPy. This is the ground truth for the later CUDA port; clarity and
a fixed order of operations matter more than speed.

Model (horizontal Cartesian grid, all quantities per unit density)
------------------------------------------------------------------
  h_m      vertical flow thickness [m]. Sum(h) * cell area is the volume, exactly.
  qx, qy   h times the horizontal velocity components [m2/s]

  dh/dt  + d(qx)/dx + d(qy)/dy = 0
  dqx/dt + d(qx u + g_psi h^2 / 2)/dx + d(qx v)/dy = -g_bed h dz/dx - friction_x
  dqy/dt + d(qy u)/dx + d(qy v + g_psi h^2 / 2)/dy = -g_bed h dz/dy - friction_y

  g_psi = g cos^2(theta),  cos^2(theta) = 1 / (1 + |grad z|^2)
  g_bed = (g + kappa) cos^2(theta)
  kappa = u^2 z_xx + 2 u v z_xy + v^2 z_yy   [m/s2]
  kappa is the vertical acceleration a mass needs to stay on curved terrain
  (centripetal term). With it, a mass sliding without friction on any smooth
  terrain conserves its energy exactly; on a plane kappa is zero and the model
  is the "gravity-corrected" shallow flow of phase 2a.

Friction acts against the 3D velocity U = (u, v, u dz/dx + v dz/dy):
  Coulomb   deceleration  mu cos(theta) max(g + kappa, 0)
  Voellmy   the same plus g |U|^2 / (xi h_normal)
  with h_normal = h cos(theta), the thickness normal to the bed.
Its horizontal part is that deceleration times (u, v) / |U|.
Where g + kappa < 0 the bed pressure would be negative (the flow would lift
off over a crest): friction is zero there and the cell is counted in
State.detached_cells. The driving term keeps its sign, as in SHALTOP
(Bouchut and Westdickenberg 2004; Mangeney et al. 2007, eq. A6).

Params.curvature = False removes kappa everywhere and reproduces the phase 2b
results bit for bit.

Not in this version (documented limits): curvature in the pressure term,
earth-pressure coefficients other than 1, entrainment.

Numerics
--------
  finite volumes, MUSCL reconstruction of (h, u, v) with the minmod limiter,
  HLL flux, Heun (SSP-RK2) time stepping, CFL 0.25
  friction: Coulomb part explicit from the stage-start state while the cell
  keeps moving (second order in time), and a limiter that can stop the flow
  but never reverse it when it starts from rest or comes to rest; Voellmy
  velocity-squared part implicit, exact in its steady state, first order in
  time; a cell stopped by friction in the second stage is at rest
  static faces: between two cells that are both exactly at rest the mass flux
  is zero, so a pile below the friction angle does not creep
"""
from dataclasses import dataclass

import numpy as np

G_M_S2 = 9.81


@dataclass
class Params:
    mu: float = 0.0                 # Coulomb friction coefficient, tan(delta)
    xi_m_s2: float = None           # Voellmy turbulence coefficient; None = pure Coulomb
    h_dry_m: float = 1.0e-2         # below this thickness a cell carries no momentum
    cfl: float = 0.25
    vmax_m_s: float = 200.0         # speed cap, as in the published SHALTOP runs
    bc_x: str = "outflow"           # outflow | wall | periodic
    bc_y: str = "outflow"
    curvature: bool = True          # centripetal term in the bed pressure (kappa)


@dataclass
class State:
    h_m: np.ndarray
    qx_m2_s: np.ndarray
    qy_m2_s: np.ndarray
    t_s: float = 0.0
    steps: int = 0
    outflow_m3: float = 0.0         # volume that left through open boundaries
    clipped_m3: float = 0.0         # volume added by clipping negative thickness
    capped_cells: int = 0           # cell updates where the speed cap acted
    detached_cells: int = 0         # cell updates with negative bed pressure (g + kappa < 0)


class Geometry:
    """Terrain and everything derived from it once."""

    def __init__(self, z_m, dx_m):
        self.z_m = np.asarray(z_m, dtype=np.float64)
        self.dx_m = float(dx_m)
        self.cell_area_m2 = self.dx_m * self.dx_m
        # axis 0 = y (rows), axis 1 = x (columns); y increases with the row index
        self.zy, self.zx = np.gradient(self.z_m, self.dx_m)
        self.cos2 = 1.0 / (1.0 + self.zx * self.zx + self.zy * self.zy)
        self.cos = np.sqrt(self.cos2)
        self.g_psi = G_M_S2 * self.cos2
        # second derivatives as the gradient of the discrete gradient, so that
        # d/dt (u zx + v zy) along a path is consistent with zx, zy above
        self.zxx = np.gradient(self.zx, self.dx_m, axis=1)
        self.zyy = np.gradient(self.zy, self.dx_m, axis=0)
        self.zxy = 0.5 * (np.gradient(self.zx, self.dx_m, axis=0)
                          + np.gradient(self.zy, self.dx_m, axis=1))


# ------------------------------------------------------------------ helpers
def _pad(a, bc, flip=False):
    """Two ghost cells on each side along axis 1."""
    if bc == "periodic":
        return np.pad(a, ((0, 0), (2, 2)), mode="wrap")
    if bc == "wall":
        p = np.pad(a, ((0, 0), (2, 2)), mode="symmetric")
        if flip:                      # normal velocity changes sign in the mirror
            p[:, :2] = -p[:, :2]
            p[:, -2:] = -p[:, -2:]
        return p
    return np.pad(a, ((0, 0), (2, 2)), mode="edge")


def _minmod(a, b):
    return np.where(a * b > 0.0, np.where(np.abs(a) < np.abs(b), a, b), 0.0)


def _faces(a):
    """Left and right states at the nx+1 faces of the nx interior cells."""
    d = a[:, 1:] - a[:, :-1]
    s = _minmod(d[:, :-1], d[:, 1:])          # slopes of cells 1 .. n+2
    c = a[:, 1:-1]
    left = (c + 0.5 * s)[:, :-1]
    right = (c - 0.5 * s)[:, 1:]
    return left, right


def _sweep(h, un, ut, g_psi, moving, bc):
    """HLL fluxes through the faces normal to axis 1.

    un, ut: velocity normal and tangential to the faces. Returns the fluxes of
    (h, h un, h ut) at the nx+1 faces and the largest wave speed.
    """
    hp = _pad(h, bc)
    hl, hr = _faces(hp)
    unl, unr = _faces(_pad(un, bc, flip=True))
    utl, utr = _faces(_pad(ut, bc))
    gp = _pad(g_psi, bc)[:, 1:-1]
    gf = 0.5 * (gp[:, :-1] + gp[:, 1:])
    mp = _pad(moving, bc)[:, 1:-1]
    mobile = mp[:, :-1] | mp[:, 1:]

    cl = np.sqrt(gf * hl)
    cr = np.sqrt(gf * hr)
    sl = np.minimum(np.minimum(unl - cl, unr - cr), 0.0)
    sr = np.maximum(np.maximum(unl + cl, unr + cr), 0.0)
    width = sr - sl
    inv = np.where(width > 0.0, 1.0 / np.where(width > 0.0, width, 1.0), 0.0)

    ql = hl * unl
    qr = hr * unr
    f_h = (sr * ql - sl * qr + sl * sr * (hr - hl)) * inv
    f_n = (sr * (ql * unl + 0.5 * gf * hl * hl) - sl * (qr * unr + 0.5 * gf * hr * hr)
           + sl * sr * (qr - ql)) * inv
    f_t = (sr * (ql * utl) - sl * (qr * utr) + sl * sr * (hr * utr - hl * utl)) * inv

    f_h = np.where(mobile, f_h, 0.0)          # static face: no mass exchange
    f_t = np.where(mobile, f_t, 0.0)
    speed = float(np.max(np.maximum(-sl, sr))) if width.size else 0.0
    return f_h, f_n, f_t, speed


def _velocities(h, qx, qy, par):
    wet = h > par.h_dry_m
    hs = np.where(wet, h, 1.0)
    return np.where(wet, qx / hs, 0.0), np.where(wet, qy / hs, 0.0), wet


def _kappa(u, v, geo):
    """Vertical acceleration needed to follow the terrain at velocity (u, v) [m/s2]."""
    return u * u * geo.zxx + 2.0 * (u * v) * geo.zxy + v * v * geo.zyy


def max_wave_speed(st, geo, par):
    u, v, _ = _velocities(st.h_m, st.qx_m2_s, st.qy_m2_s, par)
    c = np.sqrt(geo.g_psi * np.maximum(st.h_m, 0.0))
    return float(np.max(np.maximum(np.abs(u), np.abs(v)) + c))


# ------------------------------------------------------------------ one stage
def _stage(h, qx, qy, geo, par, dt):
    """One forward-Euler stage. Returns new (h, qx, qy) and bookkeeping."""
    dx = geo.dx_m
    u, v, wet = _velocities(h, qx, qy, par)
    moving = (qx != 0.0) | (qy != 0.0)

    fh, fn, ft, _ = _sweep(h, u, v, geo.g_psi, moving, par.bc_x)
    gh, gn, gt, _ = _sweep(h.T, v.T, u.T, geo.g_psi.T, moving.T, par.bc_y)
    gh, gn, gt = gh.T, gn.T, gt.T

    h1 = h - dt / dx * ((fh[:, 1:] - fh[:, :-1]) + (gh[1:, :] - gh[:-1, :]))
    qx1 = qx - dt / dx * ((fn[:, 1:] - fn[:, :-1]) + (gt[1:, :] - gt[:-1, :]))
    qy1 = qy - dt / dx * ((ft[:, 1:] - ft[:, :-1]) + (gn[1:, :] - gn[:-1, :]))

    # volume through the domain edge during this stage (positive = leaving)
    out = dt * dx * (np.sum(fh[:, -1]) - np.sum(fh[:, 0])
                     + np.sum(gh[-1, :]) - np.sum(gh[0, :]))

    neg = h1 < 0.0
    clipped = float(-np.sum(h1[neg]) * geo.cell_area_m2)
    h1 = np.where(neg, 0.0, h1)

    # gravity along the bed, with the centripetal term from the stage-start velocity
    if par.curvature:
        gk0 = G_M_S2 + _kappa(u, v, geo)          # g + kappa, may be negative
        g_bed = gk0 * geo.cos2
        gn0 = np.maximum(gk0, 0.0)                # bed pressure cannot be negative
        detached = int(np.count_nonzero(wet & (gk0 < 0.0)))
    else:
        g_bed = geo.g_psi
        gn0 = G_M_S2
        detached = 0
    qx1 = qx1 - dt * g_bed * h * geo.zx
    qy1 = qy1 - dt * g_bed * h * geo.zy

    wet1 = h1 > par.h_dry_m
    hs = np.where(wet1, h1, 1.0)

    # Coulomb friction, two branches.
    # A: the cell was moving at the start of the stage and friction does not
    #    stop it. Friction is evaluated from the stage-start state (direction,
    #    thickness), which makes the stage a plain forward-Euler step and the
    #    Heun average second-order accurate.
    # B: the cell starts from rest or is about to stop. Friction acts against
    #    the predicted velocity and is limited so that it can stop the flow but
    #    never reverse it.
    w0 = u * geo.zx + v * geo.zy
    uh0 = np.sqrt(u * u + v * v)
    uabs0 = np.sqrt(uh0 * uh0 + w0 * w0)
    run0 = uh0 > 0.0
    uh0s = np.where(run0, uh0, 1.0)
    ratio0 = np.where(run0, uh0 / np.where(run0, uabs0, 1.0), 0.0)      # |u_h| / |U|
    drop0 = dt * par.mu * gn0 * geo.cos * ratio0 * h                    # momentum per area
    along = (qx1 * u + qy1 * v) / uh0s                                  # predicted q along u0
    branch_a = run0 & wet1 & (along > drop0)
    qxa = qx1 - drop0 * u / uh0s
    qya = qy1 - drop0 * v / uh0s

    ub = np.where(wet1, qx1 / hs, 0.0)
    vb = np.where(wet1, qy1 / hs, 0.0)
    wb = ub * geo.zx + vb * geo.zy
    uhb = np.sqrt(ub * ub + vb * vb)
    uabsb = np.sqrt(uhb * uhb + wb * wb)
    go = uabsb > 0.0
    ratiob = np.where(go, uhb / np.where(go, uabsb, 1.0), 0.0)
    gnb = np.maximum(G_M_S2 + _kappa(ub, vb, geo), 0.0) if par.curvature else G_M_S2
    dropb = dt * par.mu * gnb * geo.cos * ratiob                        # velocity
    keep = np.where(uhb > dropb, 1.0 - dropb / np.where(uhb > dropb, uhb, 1.0), 0.0)

    u1 = np.where(branch_a, qxa / hs, ub * keep)
    v1 = np.where(branch_a, qya / hs, vb * keep)

    # Voellmy velocity-squared term, implicit
    if par.xi_m_s2 is not None:
        w1 = u1 * geo.zx + v1 * geo.zy
        uabs = np.sqrt(u1 * u1 + v1 * v1 + w1 * w1)
        hn = np.where(wet1, h1 * geo.cos, 1.0)
        # backward Euler for dU/dt = -g U^2 / (xi h_normal): solve the quadratic
        # k U_new^2 + U_new - U = 0 exactly, so the steady state does not depend on dt
        k = dt * G_M_S2 / (par.xi_m_s2 * hn)
        damp = 2.0 / (1.0 + np.sqrt(1.0 + 4.0 * k * uabs))
        u1 = u1 * damp
        v1 = v1 * damp

    # speed cap
    w1 = u1 * geo.zx + v1 * geo.zy
    uabs = np.sqrt(u1 * u1 + v1 * v1 + w1 * w1)
    fast = uabs > par.vmax_m_s
    scale = np.where(fast, par.vmax_m_s / np.where(fast, uabs, 1.0), 1.0)
    u1 = u1 * scale
    v1 = v1 * scale

    qx1 = np.where(wet1, h1 * u1, 0.0)
    qy1 = np.where(wet1, h1 * v1, 0.0)
    return h1, qx1, qy1, out, clipped, int(np.count_nonzero(fast)), detached


# ------------------------------------------------------------------ stepping
def step(st, geo, par, dt):
    """One Heun (SSP-RK2) step of size dt, in place."""
    h1, qx1, qy1, o1, c1, n1, d1 = _stage(st.h_m, st.qx_m2_s, st.qy_m2_s, geo, par, dt)
    h2, qx2, qy2, o2, c2, n2, d2 = _stage(h1, qx1, qy1, geo, par, dt)
    st.h_m = 0.5 * (st.h_m + h2)
    # a cell that friction brought to rest in the second stage is at rest:
    # averaging would leave half of the old momentum and the flow would never
    # reach exactly zero
    stopped = (qx2 == 0.0) & (qy2 == 0.0)
    st.qx_m2_s = np.where(stopped, 0.0, 0.5 * (st.qx_m2_s + qx2))
    st.qy_m2_s = np.where(stopped, 0.0, 0.5 * (st.qy_m2_s + qy2))
    dry = st.h_m <= par.h_dry_m
    st.qx_m2_s = np.where(dry, 0.0, st.qx_m2_s)
    st.qy_m2_s = np.where(dry, 0.0, st.qy_m2_s)
    st.outflow_m3 += 0.5 * (o1 + o2)
    st.clipped_m3 += 0.5 * (c1 + c2)
    st.capped_cells += n1 + n2
    st.detached_cells += d1 + d2
    st.t_s += dt
    st.steps += 1


def run(st, geo, par, t_end_s, dt_max_s=None, monitor=None, max_steps=10_000_000):
    """Advance to t_end_s with an adaptive CFL step. monitor(st) is called after each step."""
    while st.t_s < t_end_s - 1e-12 and st.steps < max_steps:
        speed = max_wave_speed(st, geo, par)
        dt = par.cfl * geo.dx_m / speed if speed > 0.0 else (dt_max_s or t_end_s - st.t_s)
        if dt_max_s is not None:
            dt = min(dt, dt_max_s)
        dt = min(dt, t_end_s - st.t_s)
        step(st, geo, par, dt)
        if monitor is not None:
            monitor(st)
    return st


def new_state(h_m, u_m_s=0.0, v_m_s=0.0):
    h = np.array(h_m, dtype=np.float64)
    return State(h_m=h, qx_m2_s=h * u_m_s, qy_m2_s=h * v_m_s)


def volume_m3(st, geo):
    return float(np.sum(st.h_m) * geo.cell_area_m2)
