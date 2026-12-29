# Alpine Hazard Engine

**GPU ensemble simulation of rock-ice avalanche runout, calibrated on the 2025 Blatten event (Valais, Switzerland).**

![status](https://img.shields.io/badge/status-phase%201%20of%208%20closed-blue)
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
| **Goal** | Open GPU ensemble engine with Bayesian calibration of friction and entrainment |
| **Data** | Open government and open science data only, 110 files, 2.16 GB, no login |
| **Source volume recovered** | 9.0 Mm³ from our own DEM differencing, published value 9.3 Mm³ |
| **Co-registration of the two flights** | median -0.01 m, NMAD 0.41 m on stable terrain |
| **Cross-check vs official swisstopo difference map** | median offset 0.05 m |
| **Current state** | Phase 1 (data) closed, 6/6 acceptance gates. No flow solver yet. |

## Table of contents

- [Why this project](#why-this-project)
- [Roadmap](#roadmap)
- [Phase 1: data and volume balance](#phase-1-data-and-volume-balance)
- [Reproducing](#reproducing)
- [Data sources and attribution](#data-sources-and-attribution)
- [License](#license)

## Why this project

On 28 May 2025 about 9.3 million m³ of rock and ice from the Birch glacier buried most of the village of Blatten. The event has since been reconstructed in the literature (Kang et al. 2026), which found that models reproduce the runout only with strongly reduced basal friction.

This project does not claim a first simulation. It builds an **open, reproducible GPU ensemble engine** on top of the open data: thousands of forward runs, a Bayesian posterior over friction and entrainment instead of one best-fit value, and a transfer test on a second Swiss event without retuning.

Working research question: *how much of the Blatten runout uncertainty comes from basal friction and how much from entrained volume, and does the calibrated parameter set transfer to another event?*

## Roadmap

| Phase | Content | State |
|---|---|---|
| 0 | Prior-art review, final wording of the claim | open |
| 1 | Open data, model grids, DEM of difference, volume balance | **closed, 6/6** |
| 2 | CPU reference solver: depth-averaged flow on steep terrain, Voellmy friction | next |
| 3 | CUDA port, bit-identity against the reference | |
| 4 | Batched ensemble engine | |
| 5 | Bayesian calibration on deposit map and seismic force history | |
| 6 | Entrainment and ice fraction | |
| 7 | Transfer test on a second event (Bondo 2017 candidate) | |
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
| Deposit gain below 2400 m, 30 May vs 19 May | 18.14 (18.37) Mm³ | about twice the source, open point |
| Loss inside the deposit zone | 10.01 (10.36) Mm³ | forest and buildings removed (surface model) |
| Apparent loss above 3400 m | 9.81 (9.83) Mm³ | photogrammetry artefact, excluded |

Findings worth knowing before using this data:

- The 30 May item ships a `dsm-diff.tif` next to `dsm-raster.tif`. Mosaicking both silently replaces elevations by differences.
- Fill values appear at both ends (-3.4e38 and about +1e37). Filter by a physical elevation window.
- A surface model sees forest. Against bare-earth terrain the canopy shows as 150 Mm³ of fake "gain"; swept forest shows as "loss".
- Nothing failed above the Kleines Nesthorn summit (3342 m). The "loss" above 3400 m sits at the flight block edge.
- The 2025 swissALTI3D tiles available for this domain (8 tiles) do not cover the event area.

Details: [docs/wiki/01-phase1-data.md](docs/wiki/01-phase1-data.md).

## Reproducing

```bash
python3.11 -m venv ~/alpine-hazard-engine && source ~/alpine-hazard-engine/bin/activate
pip install -r requirements.txt
cd src
python fetch_data.py      # 2.16 GB, idempotent, writes data/raw/manifest.json
python build_dem.py       # grids, difference maps, zone budget
python test_phase1.py     # 6 acceptance gates
python plot_dod.py        # docs/figures/phase1_dod.png
```

## Data sources and attribution

- **swissALTI3D** and **Rapid Mapping** flights (collection `ch.swisstopo.spezialbefliegungen`): Source: Federal Office of Topography swisstopo, open government data.
- **Reference reconstruction**: Kang et al. (2026), *Frictional weakening in the highly mobile 2025 Blatten rock and ice avalanche in Switzerland*, Communications Earth & Environment, doi:10.1038/s43247-026-03983-1. Dataset: Zenodo record 21511788, CC BY 4.0.

No data is redistributed in this repository. `fetch_data.py` downloads everything from the original providers.

## License

Code: MIT. Data: see the providers' terms above.
