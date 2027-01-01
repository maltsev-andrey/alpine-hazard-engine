# Alpine Hazard Engine

**An open-source research project developing a GPU-accelerated ensemble simulator for rock-ice avalanche runout, with the 2025 Blatten event (Valais, Switzerland) as its primary calibration case.**

**Current status:** phase 1 completed (geospatial data preparation, DEM differencing, volume reconstruction, comparison with published observations). The numerical solver is the next phase. Nothing has been simulated or calibrated yet.

![status](https://img.shields.io/badge/status-phase%201%20done%2C%20solver%20next-blue)
![data](https://img.shields.io/badge/data-100%25%20open-brightgreen)
![source volume](https://img.shields.io/badge/source%20volume-9.0%20Mm%C2%B3%20(published%209.3)-orange)
![python](https://img.shields.io/badge/python-3.11-blue)
![license](https://img.shields.io/badge/license-MIT-green)

![DEM of difference, Blatten 2025](docs/figures/phase1_dod.png)

*Elevation change around Blatten. Left: 30 May minus 19 May 2025 (surface vs surface). Middle: 30 May 2025 minus swissALTI3D 2024. Right: volume balance per 200 m elevation band. Data: Federal Office of Topography swisstopo.*

## Highlights

| | |
|---|---|
| **Event** | Birch glacier collapse and rock-ice avalanche, Blatten VS, 28 May 2025 |
| **Goal** | Direct-sampling Bayesian test of frictional weakening, with a transfer test on Bondo 2017 |
| **Data** | Open government and open science data only, 145 files, 2.72 GB, no login; every file verified against the provider's checksum |
| **Source volume recovered** | 9.0 Mm³ from our own DEM differencing, published value 9.3 Mm³ |
| **Deposit volume recovered** | 9.32 Mm³ inside the published footprint, published value 9.33 Mm³ |
| **Co-registration of the two flights** | bare ground: median -0.05 m, NMAD 0.38 m, p95 8.2 m; canopy: median +2.9 m, NMAD 5.9 m (mask from independent 2021 LiDAR) |
| **Cross-check vs official swisstopo difference map** | median offset 0.05 m |
| **Current state** | Phase 1 (data) completed. Gate suite revised after external review: 10 of 11 gates on real data pass, one (deposit thickness pattern) is open; synthetic pipeline test 17/17. Phase 2 (CPU reference solver) in progress: verified on analytic cases including curved terrain; not yet run on the Blatten terrain. |

## Table of contents

- [Why this project](#why-this-project)
- [Roadmap](#roadmap)
- [Phase 1: data and volume balance](#phase-1-data-and-volume-balance)
- [Reproducing](#reproducing)
- [Data sources and attribution](#data-sources-and-attribution)
- [License](#license)

## Why this project

On 28 May 2025 about 9.3 million m³ of rock and ice from the Birch glacier buried most of the village of Blatten. The event has been reconstructed in the literature (Kang et al. 2026), with the conclusion that models reproduce the runout only with strongly reduced basal friction.

Open GPU runout solvers exist (SynxFlow, ORIN-3D), and Bayesian calibration of runout models is established (Zhao and Kowalski 2022; Deng and Aaron 2025). This project claims none of those as new. It is an **open, fully reproducible GPU pipeline** that:

1. samples the Bayesian posterior of friction parameters for Blatten directly from the solver, without an emulator;
2. asks whether the deposit map and the seismic force history can discriminate between friction laws at all (in the published 49-run sensitivity table a constant Voellmy law at 5° scores practically the same as a μ(I) law);
3. checks transferability on Bondo 2017 with real observations.

See [docs/wiki/02-state-of-the-art.md](docs/wiki/02-state-of-the-art.md) for the prior-art review behind this claim.

## Roadmap

| Phase | Content | State |
|---|---|---|
| 0 | Prior-art review and project claim | **closed** |
| 1 | Open data, model grids, DEM of difference, volume balance | **completed**, one gate open |
| 2 | CPU reference solver: depth-averaged flow on steep terrain, Coulomb and Voellmy friction, curvature term, SHALTOP equations | in progress: verification done (S1 to S11), benchmark against the published SHALTOP runs next |
| 3 | CUDA port, bit-identity against the reference | |
| 4 | Batched ensemble engine: many scenarios per GPU launch | |
| 5 | Bayesian posterior by direct sampling, constant friction, on deposit map and seismic force history | |
| 6 | Frictional weakening law, Bayesian model comparison, emulator vs direct sampling | |
| 7 | Transfer test on Bondo 2017 with real observations | |
| 8 | Video, performance report, v1.0 | |

## Phase 1: data and volume balance

Three surfaces on one LV95 grid (9 x 7.5 km, 10 m and 5 m):

| Surface | Source | Role |
|---|---|---|
| `dtm_pre` | swissALTI3D, 2024 tiles, bare earth | terrain before the event |
| `dsm_pre19` | Rapid Mapping flight, 19 May 2025 | surface 9 days before |
| `dsm_post` | Rapid Mapping flight, 30 May 2025 | surface 2 days after |

Results (10 m grid, 5 m in brackets):

| Quantity | Value | Comment |
|---|---|---|
| Source zone loss, 30 May vs swissALTI3D | **9.00 (9.05) Mm³** | published: 9.3 Mm³ |
| Source zone loss, 30 May vs 19 May | 4.36 (4.39) Mm³ | 19 May flight covers 70% of the zone |
| Deposit volume inside the published footprint, vs bare earth | **9.32 Mm³** | published: 9.33 Mm³ |
| Raw gain below 2400 m, 30 May vs 19 May | 18.14 (18.37) Mm³ | not a deposit volume: 10 Mm³ is canopy mismatch |
| Loss inside the deposit zone | 10.01 (10.36) Mm³ | forest and buildings removed (surface model) |
| Apparent loss above 3400 m | 9.81 (9.83) Mm³ | photogrammetry artefact, excluded |

Findings worth knowing before using this data:

- The 30 May item ships a `dsm-diff.tif` next to `dsm-raster.tif`. Mosaicking both silently replaces elevations by differences.
- Fill values appear at both ends (-3.4e38 and about +1e37). Filter by a physical elevation window.
- A surface model sees forest. Against bare-earth terrain the canopy shows as 150 Mm³ of fake "gain"; swept forest shows as "loss".
- Nothing failed above the Kleines Nesthorn summit (3342 m). The "loss" above 3400 m sits at the flight block edge.
- A difference of two surface models is not a deposit map: under canopy the 30 May surface sits a median 7 m above the 19 May one.
- The Nesthorn rock scar emptied before 28 May. The published release body sits lower, on the glacier (2549 to 2970 m).
- The 2025 swissALTI3D tiles available for this domain (8 tiles) do not cover the event area.

![Deposit against the published map](docs/figures/phase1_deposit_vs_ref.png)

*Left: published deposit thickness (Kang et al. 2026). Middle: our 30 May minus 19 May map. Right: difference. The blue areas outside the outline are forest canopy, not deposit.*

Details: [docs/wiki/01-phase1-data.md](docs/wiki/01-phase1-data.md).

## Reproducing

```bash
python3.11 -m venv ~/alpine-hazard-engine && source ~/alpine-hazard-engine/bin/activate
pip install -r requirements.txt
cd src
python test_synthetic.py      # T16: pipeline on synthetic rasters with exact volumes, needs no data
python test_flow.py           # S1 to S7: reference flow solver against analytic cases, needs no data
python test_convergence.py    # S8: order of convergence on smooth exact solutions
python test_curvature.py      # S9: curvature term against point mechanics, needs no data
python test_pressure.py       # S10: projected pressure term (Savage-Hutter form), needs no data
python test_force.py          # S11: force history, band-pass and cross-correlation, needs no data
python flow_cases.py          # five canonical runs, compared bit for bit with recorded fingerprints
python fetch_data.py          # 2.72 GB, idempotent, manifest with provider checksums
python extract_reference.py   # 60 MB of the published reference dataset into data/ref
python build_dem.py           # grids at 20, 10 and 5 m, difference maps, zone budget, provenance
python compare_ref.py         # comparison with the published deposit, release mass and terrain
python test_phase1.py         # acceptance gates T1 to T13
python plot_dod.py            # docs/figures/phase1_dod.png
```

## Data sources and attribution

- **swissALTI3D**, **swissSURFACE3D Raster** and **Rapid Mapping** flights (collection `ch.swisstopo.spezialbefliegungen`): Source: Federal Office of Topography swisstopo, open government data.
- **Reference reconstruction**: Kang et al. (2026), *Frictional weakening in the highly mobile 2025 Blatten rock and ice avalanche in Switzerland*, Communications Earth & Environment, doi:10.1038/s43247-026-03983-1. Dataset: Zenodo record 21511788, CC BY 4.0.

No data is redistributed in this repository. `fetch_data.py` downloads everything from the original providers.

## License

Code: MIT. Data: see the providers' terms above.
