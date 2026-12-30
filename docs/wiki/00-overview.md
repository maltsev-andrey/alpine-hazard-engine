# 00 Overview

**Alpine Hazard Engine**: GPU ensemble simulation of rock-ice avalanche runout, calibrated on the Blatten event of 28 May 2025.

## Goal

An open, fully reproducible GPU pipeline that samples the Bayesian posterior of avalanche friction parameters directly from the solver, calibrated on Blatten 2025 and tested on Bondo 2017.

## Research questions

1. What is the posterior of the effective basal friction for Blatten, and can the deposit map and the seismic force history discriminate between friction laws at all?
2. How large is the error of a Gaussian process emulator against direct GPU sampling on a real event?
3. Does a posterior calibrated on Blatten predict the Bondo 2017 runout without retuning?

## What is claimed and what is not

- Not claimed: a new solver class (SynxFlow and ORIN-3D exist), a new calibration method (Zhao and Kowalski 2022; Deng and Aaron 2025), or a first Blatten simulation (Kang et al. 2026 and others).
- Claimed: the three questions above, answered with an open pipeline built on public data only.
- Statements about what earlier papers did not do rest on abstracts and must be confirmed against full texts before publication. See page 02.

## Infrastructure

| Item | Value |
|---|---|
| Host | srv-tesla-bme (V100 primary, P100 fallback) |
| Project directory | /nfs/shared/projects/alpine-hazard-engine |
| Python | venv ~/alpine-hazard-engine, Python 3.11 |
| Repository | maltsev-andrey/alpine-hazard-engine |

## Phases

| Phase | Content | Gate | State |
|---|---|---|---|
| 0 | Prior-art review and claim | page 02 | closed 29 Dec 2026 |
| 1 | Open data, grids, DEM of difference, volume balance | test_synthetic.py and test_phase1.py | completed 29 Dec 2026, gates revised 30 Dec after external review, gate T11 open |
| 2 | CPU reference solver, Voellmy friction | analytic tests | next |
| 3 | CUDA port | bit-identity vs reference | |
| 4 | Batched ensemble engine | throughput benchmark | |
| 5 | Bayesian posterior by direct sampling, constant friction | posterior on deposit map and force history | |
| 6 | Weakening law, model comparison, emulator vs direct | answers to questions 1 and 2 | |
| 7 | Transfer test on Bondo 2017 | answer to question 3 | |
| 8 | Video, performance report, v1.0 | public release | |

## Pages

- 01 Phase 1: data and volume balance
- 02 Phase 0: state of the art and project claim
