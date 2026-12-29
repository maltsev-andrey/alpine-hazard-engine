# 00 Overview

**Alpine Hazard Engine**: GPU ensemble simulation of rock-ice avalanche runout, calibrated on the Blatten event of 28 May 2025.

## Goal

An open GPU engine that runs thousands of avalanche scenarios, calibrates friction and entrainment with Bayesian inference on Blatten, and is then tested on a second Swiss event without retuning.

## Research question

How much of the Blatten runout uncertainty comes from basal friction and how much from entrained volume, and does the calibrated parameter set transfer to another event?

## What is claimed and what is not

- Not claimed: a first simulation of Blatten. Kang et al. (2026) published a reconstruction with depth-averaged and 3D models and found that only strongly reduced friction reproduces the runout.
- Claimed: an open, reproducible GPU ensemble with posterior uncertainty and a transfer test. The published reconstruction and its open dataset are the validation benchmark.
- Phase 0 (prior-art review) is still open. The claim is final only after it.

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
| 0 | Prior-art review | Wiki page "State of the art" | open |
| 1 | Open data, grids, DEM of difference, volume balance | test_phase1.py 6/6 | closed 29 Dec 2026 |
| 2 | CPU reference solver, Voellmy friction | analytic tests | next |
| 3 | CUDA port | bit-identity vs reference | |
| 4 | Batched ensemble engine | throughput benchmark | |
| 5 | Bayesian calibration | posterior for friction | |
| 6 | Entrainment and ice fraction | answer to the research question | |
| 7 | Transfer test, second event | runout without retuning | |
| 8 | Video, performance report, v1.0 | public release | |

## Pages

- 01 Phase 1: data and volume balance
