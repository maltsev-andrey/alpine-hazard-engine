# 01 Phase 1: data and volume balance

Completed 29 Dec 2026. Revised twice: the same day after comparison with the published reference data, and on 30 Dec 2026 after an external review. The first gate suite reported 6/6; two of those gates could pass on wrong data and were replaced (section "Acceptance gates"). The source volume stands. One gate, the deposit thickness pattern, is open.

## Purpose

Prove that the project can be built on free public data, put all surfaces on one grid, and recover the released volume from our own differencing before any solver is written.

## Data sources

| Data | Provider | Access | Size |
|---|---|---|---|
| swissALTI3D 2 m, 98 tiles of 2024 (bare earth, pre-event) | swisstopo STAC, collection ch.swisstopo.swissalti3d | open government data | small |
| swissALTI3D 2025, 8 tiles (kept apart) | same | same | small |
| Surface model 19 May 2025, 0.5 m | swisstopo Rapid Mapping, item ram-2025-05-19t12570000 | open | 145 MB |
| Surface model 30 May 2025, 0.5 m, plus official difference map | item ram-2025-05-30t08090000 | open | |
| Reference reconstruction, Kang et al. 2026 | Zenodo record 21511788 | CC BY 4.0 | 1.29 GB |
| swissSURFACE3D Raster 0.5 m, 35 tiles of 2021 (pre-event LiDAR surface, used only for the land-cover mask) | swisstopo STAC, collection ch.swisstopo.swisssurface3d-raster | open government data | 0.56 GB |

Total: 145 files, 2.72 GB, no login and no fee. Every file is logged in data/raw/manifest.json with URL, size and SHA-256.

Second-event candidates probed, not downloaded: Bondo 2017 surface models of 25 Aug, 30 Aug and 5 Sep 2017 exist in the same collection.

## Pipeline

1. `fetch_data.py` queries the STAC API, lists all assets of each item, downloads elevation rasters only.
2. `build_dem.py` resamples everything (area average) to one LV95 grid at 10 m and 5 m, domain E 2624000 to 2633000, N 1136000 to 1143500.
3. Three difference maps:
   - `dod_event` = 30 May minus 19 May (surface vs surface)
   - `dod_total` = 30 May minus swissALTI3D 2024 (surface vs bare earth)
   - `dod_dtm` = swissALTI3D 2025 minus 2024 (bare earth vs bare earth)
4. Zone budget: source box E 2630200 to 2631400, N 1138300 to 1139600, elevation 2400 to 3400 m; deposit = gain below 2400 m; everything above 3400 m is treated as artefact.
5. `plot_dod.py` draws the maps and the balance per 200 m elevation band.

![DEM of difference](../figures/phase1_dod.png)

## Results

| Quantity | 10 m | 5 m | Comment |
|---|---|---|---|
| Source zone loss, dod_total | 9.00 Mm3 | 9.05 Mm3 | published 9.3 Mm3 (Kang et al. 2026) |
| Mean elevation of source loss | 2993 m | | |
| Source zone loss, dod_event | 4.36 Mm3 | 4.39 Mm3 | 19 May flight covers 70% of the zone |
| Gain below 2400 m, dod_event | 18.14 Mm3 | 18.37 Mm3 | **not a deposit volume**: 10 Mm3 of it is canopy mismatch between the two flights, see comparison section |
| Loss inside deposit zone, dod_event | 10.01 Mm3 | 10.36 Mm3 | forest and buildings removed |
| Apparent loss above 3400 m, dod_total | 9.81 Mm3 | 9.83 Mm3 | artefact |
| Apparent gain below 2400 m, dod_total | 149.5 Mm3 | 150.4 Mm3 | forest canopy, not deposit |
| Co-registration, bare ground only | median -0.02 m, NMAD 0.39 m, p95 4.7 m | | valid for open ground, not under canopy |
| Event map under canopy | median +7.05 m, NMAD 8.46 m, p95 24.8 m | | 30 May surface sits higher over forest than 19 May |
| Official swisstopo diff minus dod_event | median 0.05 m, NMAD 1.36 m | 0.05 m, 1.23 m | same baseline, pipeline confirmed |

Volume balance by elevation band (5 m grid, Mm3):

| Band [m] | Event loss | Event gain | Total loss |
|---|---|---|---|
| 1200-1400 | 0.00 | 0.00 | 2.18 |
| 1400-1600 | 3.64 | 6.95 | 0.60 |
| 1600-1800 | 4.55 | 2.54 | 0.83 |
| 1800-2000 | 1.69 | 3.94 | 0.44 |
| 2000-2200 | 0.28 | 3.76 | 0.13 |
| 2200-2400 | 0.20 | 1.18 | 0.31 |
| 2400-2600 | 0.41 | 0.36 | 0.17 |
| 2600-2800 | 3.60 | 0.81 | 2.97 |
| 2800-3000 | 0.72 | 0.12 | 0.87 |
| 3000-3200 | 0.02 | 0.02 | 3.48 |
| 3200-3400 | 0.00 | 0.00 | 2.23 |
| 3400-3600 | 0.00 | 0.00 | 0.01 |
| 3600-3800 | 0.00 | 0.00 | 5.38 |
| 3800-4000 | 0.00 | 0.00 | 4.44 |
| sum | 15.10 | 19.68 | 24.05 |

## Volume notation

The balance separates five quantities. Mixing them was the main risk of the first version.

| Symbol | Meaning | Value | Source |
|---|---|---|---|
| V_precursor | rock that fell from the Kleines Nesthorn flank onto the glacier before 28 May | about 4 Mm3 | literature (EGU26-19777); our scar loss at 3000 to 3400 m is 5.7 Mm3 since 2024 |
| V_glacier | glacier ice in the released body | about a quarter of the total | literature: rock to ice about 3:1 |
| V_release | mass in motion on 28 May | 9.36 Mm3 | published SHALTOP input, thickness read as slope-normal; their table states 9.35 |
| V_entrained | material picked up along the path | not measured | |
| V_deposit | final deposit | 9.33 Mm3 published; 9.32 Mm3 ours inside their footprint | |

Our "source volume" of 9.00 Mm3 is none of these exactly. It is the cumulative surface loss in the source box between the swissALTI3D 2024 survey and 30 May 2025: V_precursor plus the glacier loss, plus a year of glacier change and the May snow cover. It agrees with V_release within 4%, which supports the order of magnitude and nothing finer.

## Semantics of the published SHALTOP inputs

| Question | Answer | Evidence |
|---|---|---|
| Grid | 513 x 397 cells, 8 m, rows south to north | params.txt; terrain correlation 0.9999 against 0.0175 for the other orientation |
| Height reference of z.d | relative to 1390.9 m | median offset to swissALTI3D 2024, residual NMAD 1.26 m |
| Is z.d the sliding surface? | yes | inside the release area z.d sits a median 0.62 m (p10 -0.74, p90 +2.16) from our 30 May surface, and a median 14.8 m below swissALTI3D 2024 |
| Is the release mass contained in z.d? | no | same check |
| Thickness stored in m.d | slope-normal, by indirect evidence | h / cos(slope) summed over cells gives 9.36 Mm3 against 9.35 Mm3 in their table; the plain sum of stored thickness times cell area gives 7.92, which is not a volume under this reading; params.txt sets hinit_vert 0 |
| Shape of the release body | idealised | their vertical thickness has a median of 59 m, while our surfaces show a median of 24.5 m removed there between 19 and 30 May: the full volume is concentrated on the 0.169 km2 glacier footprint |
| Cell area and conserved variable in SHALTOP | open | to be taken from the SHALTOP model papers, not inferable from the data |

## Acceptance gates

The first suite (T1 to T6, 29 Dec) reported 6/6. Two of its gates were unsound:

- T4 measured co-registration only on cells that had changed less than 2 m, so large errors were excluded before the statistic was computed.
- T5 and the deposit half of T6 accepted the whole-map gain, which contains 10 Mm3 of canopy mismatch.

Revised suite. Reference values are two-sided wherever a published number exists. Results are from the run of 30 Dec 2026: 10 passed, 1 open, 0 skipped, 0 failed.

| Gate | Criterion | Result |
|---|---|---|
| T1 manifest integrity | all files present with recorded size | PASS (145 files) |
| T2 pre-event terrain | full coverage, 1232 to 3930 m | PASS |
| T3 flight coverage | both flights valid at the event centre | PASS |
| T6 source volume | within 15% of the published 9.3 Mm3, full coverage | PASS: 9.00 Mm3, -3.2% |
| T7 checksums | files unchanged since download; provider checksums match (swisstopo multihash, Zenodo MD5) | PASS: 110 files re-hashed, none changed, provider checksum matched for all 145 files |
| T8 grid independence | source volume at 5, 10, 20 m within 3% | PASS: 9.05, 9.00, 8.92 Mm3, spread 1.4% |
| T9 co-registration | bare stable ground, median within 0.25 m, NMAD within 1.0 m; mask from pre-event LiDAR object height, independent of both flights | PASS: 2.06 km2, median -0.05 m, NMAD 0.38 m. The gate does not test the tail: p95 is 8.2 m |
| T10 deposit volume | inside the published footprint, within 10% | PASS: 9.32 against 9.33 Mm3, -0.1% |
| T11 deposit thickness pattern | correlation at least 0.8, NMAD at most 2.0 m against the published raster | OPEN: correlation 0.56, NMAD 3.74 m, RMSE 5.84 m |
| T12 SHALTOP grid | orientation unambiguous, residual NMAD below 3 m | PASS: 0.9999 against 0.02, 1.26 m |
| T13 SHALTOP release volume | slope-normal reading within 1% of their table | PASS: 9.36 against 9.35 Mm3, +0.1%; the plain sum (7.92) is 15.3% low |
| T16 synthetic pipeline | box of exactly 200 000 m3 on flat and inclined ground, shifted, with a no-data hole and with fill values; 5, 10, 20 m | PASS 17/17 (test_synthetic.py) |

T10 and T11 must be read together. The volume agrees to 0.1% while the pattern does not. Until the construction of the published raster is known, the volume match is not evidence that our map is right.

T9 replaced the two earlier noise estimates, and the comparison shows why the mask has to be independent. All three are statistics of the 30 May minus 19 May map away from deposit and source:

| Mask | Class | Area | Median | NMAD | p95 | Gain above 3 m |
|---|---|---|---|---|---|---|
| cells that changed less than 2 m (old T4) | "stable" | | -0.01 m | 0.41 m | below 2 m by construction | 0 by construction |
| threshold on our own bare-earth difference | bare | 1.97 km2 | -0.02 m | 0.39 m | 4.7 m | 0.14 Mm3 |
| | canopy | 1.11 km2 | +7.05 m | 8.46 m | 24.8 m | 10.02 Mm3 |
| object height from 2021 LiDAR (T9) | bare | 2.06 km2 | -0.05 m | 0.38 m | 8.2 m | 1.84 Mm3 |
| | canopy or building | 1.16 km2 | +2.91 m | 5.88 m | 22.9 m | 6.80 Mm3 |

The centre of the bare-ground distribution is the same with every mask (0.4 m). The tails are not: the independent mask finds a p95 of 8.2 m and 1.84 Mm3 of apparent gain on ground that was bare in 2021, which the dependent mask had removed by its own selection. The canopy offset drops from 7.05 m to 2.91 m, because the old mask picked canopy cells by the height of the very surface being tested. The cause of the bare-ground tail is not established (candidates: real event effects outside the mapped footprint, photogrammetric errors on steep rock, land cover that changed between 2021 and 2025). The error distribution is not Gaussian, which the uncertainty analysis has to respect.

T16 also quantified a bias of our own method: on a box that does not align with the grid, the thresholded volume (cells above 3 m only) is low by 0.1% at 5 m, 4.5% at 10 m and 3.6% at 20 m, while the plain sum is exact at every resolution. Thresholded volumes on coarse grids are biased low at the edges of a body. The real data show the same direction: the source volume falls from 9.05 to 9.00 to 8.92 Mm3 from 5 to 10 to 20 m.

Not yet covered: sensitivity of the volumes to the source box, thresholds, horizontal shift and vertical bias, with spatially correlated errors (planned as a separate uncertainty analysis before the Bayesian calibration, which needs an error model for the deposit data).

## Comparison with the published reconstruction

Reference: Kang et al. 2026, Zenodo record 21511788 (CC BY 4.0), selected files extracted to data/ref. Script: `compare_ref.py`.

![Deposit comparison](../figures/phase1_deposit_vs_ref.png)

| Quantity | Ours | Published | Comment |
|---|---|---|---|
| Deposit volume | 9.32 Mm3 (30 May minus swissALTI3D 2024, negatives clipped, inside their footprint) | 9.33 Mm3 | volumes agree; cell correlation only 0.56, NMAD 3.7 m, so their raster is not built exactly this way |
| Deposit max thickness | | 34.2 m | field value in the literature: up to 32 m |
| Deposit footprint | | 1.44 km2, 1402 to 3335 m | includes the thin trail up to the scar |
| Event map gain inside their footprint | 6.36 Mm3 | | correlation with their thickness 0.375: the 19 May surface has houses and forest under the deposit |
| Event map gain outside their footprint | 12.01 Mm3 | 0 | 10.02 Mm3 of it under canopy |
| Cells with gain above 40 m | 425 cells, 0.62 Mm3 | | 4 cells inside the footprint, artefacts |
| Release volume, vertical | 9.00 Mm3 (source box, 2400 to 3400 m) | 9.36 Mm3 (SHALTOP m.d, slope-normal 7.92 Mm3 on a 33 degree slope) | |
| Release location | glacier plus Nesthorn rock scar | one body, 0.169 km2, E 2630452 to 2631036, N 1138760 to 1139408, terrain 2549 to 2970 m, up to 100 m thick | their body lies fully inside our source box |
| Terrain | swissALTI3D 2024 | z.d, 513 x 397 at 8 m, rows south to north, relative to 1390.9 m | correlation 0.9999, residual NMAD 1.26 m |

Published friction parameters (SHALTOP params.txt): Coulomb 8 degrees; Voellmy 5 degrees with xi 2500; mu(I) 2 to 12 degrees with grain 0.5 m; velocity weakening 17 to 7 degrees with u_w 2.

The misfit table (blatten_misfits.csv) holds 49 runs scored on trimline ratio, deposit RMSE and force correlation, combined into a weighted z-score. The two best rows are a mu(I) run (1.299) and a constant Voellmy run with 5 degrees and xi 3000 (1.290).

## Lessons

1. **dsm-diff trap.** The 30 May item holds `dsm-raster.tif` and `dsm-diff.tif`. A filter on "dsm" takes both, the mosaic then replaces elevations by differences. First run reported 16000 Mm3 of loss. Fix: exclude "diff", print the files used.
2. **Two fill values.** Nodata is -3.4e38, but values near +1e37 also occur. Filter by a physical window (-500 to 9000 m).
3. **Surface model vs bare earth.** Forest canopy gives about 150 Mm3 of fake gain against swissALTI3D. Swept forest gives about 10 Mm3 of fake loss in the valley. A centroid-based gate failed for this reason; zone-based gates replaced it.
4. **Artefact above the summit.** Kleines Nesthorn is 3342 m. The 9.8 Mm3 "lost" above 3400 m lie at the flight block edge next to a speckled region.
5. **19 May flight is partial.** It covers 11% of the domain and 70% of the source zone, and part of the rock had already fallen onto the glacier before it. The event map alone underestimates the source by half.
6. **No post-event bare-earth terrain.** The 8 swissALTI3D tiles of 2025 do not cover the event area.
7. **A difference of two surface models is not a deposit map.** Outside the mapped deposit the event map gains 12 Mm3, of which 10 Mm3 lie under canopy, where the 30 May surface sits a median 7 m above the 19 May surface. Inside the deposit the pre-event surface carries houses and trees. Deposit volume must be measured against bare earth and inside a mapped footprint.
8. **A gate that filters its own input proves little.** T4 measured noise only on cells with small change and reported 0.41 m. Split by land cover, bare ground gives 0.39 m and canopy 8.5 m.
9. **The rock was already on the glacier.** The Nesthorn scar (3000 to 3400 m) emptied before 28 May. The published release body sits at 2549 to 2970 m. Taking the scar as release location would start part of the mass about 400 m too high.
10. **Similar collection names.** ch.swisstopo.swisssurface3d holds LAS point clouds; the raster product is ch.swisstopo.swisssurface3d-raster. Printing the asset names before downloading exposed it in one line.
11. **Extract location.** The package unpacks a top-level alpine-hazard-engine directory. Extract it in /nfs/shared/projects, not inside src.

## Decisions for phase 2

- Baseline initial condition = the published SHALTOP release mass (m.d) and terrain (z.d), on their 513 x 397 grid at 8 m. Their five runs become a direct benchmark; the first solver gate is to reproduce the Voellmy run (5 degrees, xi 2500) from identical inputs.
- Our own release reconstruction is kept as an alternative for the uncertainty analysis.
- Deposit target for calibration = the published deposit raster inside its footprint.

## Open points

- How the published deposit raster was built (volume matches ours to 0.1%, pattern correlates at 0.56). Needs the methods section of the paper.
- Cell area and conserved variable of SHALTOP (see the semantics table). Needed before the benchmark run, not before the solver.
- Full-text check of Kang et al. 2026 and Zhao and Kowalski 2022 against our claim.
- Why the 30 May surface is higher over forest than the 19 May one (matching quality of the quick product, or leaf-out). Not needed for the model, noted for honesty.
- Layout of force_history_inversion.npz: t (380), forces (9 x 380), mag (4 x 380), angles (2 x 380). To be decoded from notebook 003.

## Reproduce

```bash
# srv-tesla-bme
cd /nfs/shared/projects/alpine-hazard-engine/src
source ~/alpine-hazard-engine/bin/activate
python test_synthetic.py
python fetch_data.py
python extract_reference.py
python build_dem.py
python compare_ref.py
python test_phase1.py
python plot_dod.py
```

build_dem.py writes data/dem/provenance.json (git commit, package versions, configuration hash, time) next to the results.

## Code

### `config.py`

```python
"""Shared configuration for the Alpine Hazard Engine, phase 1 (data).

All paths and constants live here. Edit this file, not the scripts.
"""
import os
from pathlib import Path

# Project root: the directory that holds src/ and data/.
# Override with AHE_ROOT only for testing.
ROOT = Path(os.environ.get("AHE_ROOT", Path(__file__).resolve().parents[1]))

RAW = ROOT / "data" / "raw"
DEM = ROOT / "data" / "dem"
MANIFEST = RAW / "manifest.json"

# ---------------------------------------------------------------- domain
# Model domain in LV95 (EPSG:2056), metres: Birch glacier / Kleines Nesthorn
# source area, the avalanche path and the Loetschental floor around Blatten.
# Generous on purpose; it is cropped later once the DoD shows the real extent.
BBOX_LV95 = (2624000.0, 1136000.0, 2633000.0, 1143500.0)  # E_min, N_min, E_max, N_max
CRS = "EPSG:2056"

# Grids produced by build_dem.py (cell size in metres).
RESOLUTIONS = (20.0, 10.0, 5.0)
MAIN_RES = 10.0    # grid used by the acceptance gates
FINE_RES = 5.0     # grid used for figures and the reference comparison

# ---------------------------------------------------------------- sources
STAC_ROOTS = (
    "https://data.geo.admin.ch/api/stac/v1",
    "https://data.geo.admin.ch/api/stac/v0.9",
)

# Pre-event bare-earth terrain.
ALTI_COLLECTION = "ch.swisstopo.swissalti3d"
ALTI_MAX_YEAR = 2024          # never take a tile flown after the event
ALTI_POST_YEAR = 2025         # tiles of this year are kept apart as "post" candidates
ALTI_PREFERRED_SUFFIX = "_2_2056_5728.tif"     # 2 m GeoTIFF
ALTI_FALLBACK_SUFFIX = "_0.5_2056_5728.tif"    # 0.5 m GeoTIFF

# Pre-event LiDAR surface model (swissSURFACE3D Raster). Together with
# swissALTI3D it gives object height (trees, houses) that is independent of
# both Rapid Mapping flights: the land-cover mask for the noise analysis.
# Note: "ch.swisstopo.swisssurface3d" (without -raster) is the LAS point cloud.
SURF_COLLECTION = "ch.swisstopo.swisssurface3d-raster"
SURF_MAX_YEAR = 2024
SURF_BBOX_LV95 = (2627000.0, 1137500.0, 2632000.0, 1141600.0)  # 19 May flight area
SURF_MERGE_RES = 1.0       # mosaic the 0.5 m tiles at 1 m to save memory
BARE_MAX_M = 0.5           # object height below this = bare ground
CANOPY_MIN_M = 3.0         # object height above this = canopy or building

# swisstopo Rapid Mapping flights (collection of special flights).
RAM_COLLECTION = "ch.swisstopo.spezialbefliegungen"
RAM_ITEMS = {
    "pre19": "ram-2025-05-19t12570000",   # 19 May 2025, 9 days before collapse
    "post30": "ram-2025-05-30t08090000",  # 30 May 2025, 2 days after collapse
}
# Items that are only listed (assets printed, nothing downloaded): candidates
# for the second-event transfer test in a later phase.
RAM_PROBE_ONLY = {
    "bondo_2017_08_25": "ram-2017-08-25t08270000",
    "bondo_2017_08_30": "ram-2017-08-30t11240000",
    "bondo_2017_09_05": "ram-2017-09-05t10070000",
}
# An asset is taken as an elevation model if its name has one of these tokens
# and none of the excluded ones.
ELEV_TOKENS = ("dsm", "dtm", "dom", "dgm", "dhm")
ELEV_EXCLUDE = ("hillshade", "relief", "diff")
# swisstopo's own difference product, kept as an independent cross-check.
REFERENCE_SUFFIX = "-dsm-diff.tif"
# Physical value windows; anything outside is fill or resampling garbage.
VALID_Z_M = (-500.0, 9000.0)
VALID_DIFF_M = (-1000.0, 1000.0)


def is_elevation(name):
    n = name.lower()
    return (n.endswith(".tif") and any(t in n for t in ELEV_TOKENS)
            and not any(t in n for t in ELEV_EXCLUDE))

# Reference reconstruction, Kang et al. 2026 (CC BY 4.0), 1.3 GB.
ZENODO_RECORD = "21511788"
FETCH_ZENODO = True

# ---------------------------------------------------------------- analysis
EVENT_CENTER_LV95 = (2628418.0, 1139861.0)  # map centre of the 30 May flight
LOSS_THRESHOLD_M = 5.0     # DoD below -5 m counts as source / erosion
GAIN_THRESHOLD_M = 3.0     # DoD above +3 m counts as deposit
QUIET_BAND_M = 2.0         # |DoD| below this is treated as stable terrain
PUBLISHED_VOLUME_MM3 = 9.3  # mobilised volume, Kang et al. 2026

# ---------------------------------------------------------------- zones
# Read off docs/figures/phase1_dod.png (run of 29 Dec 2026).
# Source: Birch glacier and the Kleines Nesthorn flank (summit 3342 m).
SOURCE_BOX_LV95 = (2630200.0, 1138300.0, 2631400.0, 1139600.0)
SOURCE_ELEV_M = (2400.0, 3400.0)
# Deposit: everything the event map gained below the glacier front.
DEPOSIT_ELEV_MAX_M = 2400.0
# Nothing failed above the Nesthorn summit: "loss" up there is DSM artefact.
ARTEFACT_ELEV_MIN_M = 3400.0

# ---------------------------------------------------------------- reference
# Selected files of Kang et al. 2026 (Zenodo 21511788), see extract_reference.py.
REF = ROOT / "data" / "ref" / "blatten_clean"
REF_DEPOSIT = REF / "Data" / "DEM_ortho" / "tiff_files" / "deposit_all_5m.tiff"
REF_SHALTOP = REF / "Simulations" / "Shaltop" / "Voellmy"
REF_THICKNESS_MIN_M = 0.05   # thickness threshold used in their misfit table
REF_MISFITS = REF / "Data" / "blatten_misfits.csv"
REF_ZIP = RAW / "zenodo" / "blatten_clean.zip"
REF_PATTERNS = (
    "blatten_clean/README_Blatten.md", "blatten_clean/environment.yml",
    "blatten_clean/Data/blatten_misfits.csv",
    "blatten_clean/Data/Seismic/*",
    "blatten_clean/Data/DEM_ortho/tiff_files/deposit_all_*",
    "blatten_clean/Data/DEM_ortho/tiff_files/mask_*",
    "blatten_clean/Data/DEM_ortho/tiff_files/DEM_swissalt3d2024_*",
    "blatten_clean/Data/DEM_ortho/shp_files/fig1_*",
    "blatten_clean/Data/DEM_ortho/shp_files/Fam*",
    "blatten_clean/Data/DEM_ortho/shp_files/merged_boundary.gpkg",
    "blatten_clean/Data/DEM_ortho/shp_files/flowlines.geojson",
    "blatten_clean/Simulations/Shaltop/*/params.txt",
    "blatten_clean/Simulations/Shaltop/*/z.d",
    "blatten_clean/Simulations/Shaltop/*/m.d",
    "blatten_clean/Simulations/Shaltop/*/data2/*.d",
    "blatten_clean/Simulations/Shaltop/*/data2/plotmat.dat",
    "blatten_clean/Simulations/MPM/*/force_history.csv",
    "blatten_clean/Codes/visualization/utils/*.py",
    "blatten_clean/Codes/visualization/00[34]_*.ipynb",
)
REF_SUMMARY = DEM / "ref_summary.json"

# ---------------------------------------------------------------- gates
# Acceptance tolerances of test_phase1.py. Two-sided where a reference exists.
TOL_SOURCE_VOLUME = 0.15        # T6: source volume vs published
TOL_GRID_SPREAD = 0.03          # T8: spread of the source volume over the grids
TOL_COREG_MEDIAN_M = 0.25       # T9: bare stable ground, independent mask
TOL_COREG_NMAD_M = 1.0
MIN_STABLE_AREA_KM2 = 0.2
TOL_DEPOSIT_VOLUME = 0.10       # T10: deposit volume inside published footprint
MIN_DEPOSIT_CORR = 0.8          # T11: thickness pattern vs published raster
MAX_DEPOSIT_NMAD_M = 2.0
TOL_RELEASE_VOLUME = 0.01       # T13: SHALTOP release, vertical, vs their table
```

### `fetch_data.py`

```python
#!/usr/bin/env python3
"""Phase 1a: download all open input data for the Blatten 2025 case.

Sources (all free, no login):
  1. swissALTI3D tiles (pre-event bare-earth terrain)      -> data/raw/swissalti3d
  2. swisstopo Rapid Mapping elevation models, 19 + 30 May -> data/raw/rapidmapping
  3. Zenodo record of Kang et al. 2026 (reference data)    -> data/raw/zenodo
  4. swissSURFACE3D Raster tiles (pre-event LiDAR surface)  -> data/raw/swisssurface3d

Idempotent: a file that is already complete is skipped. Every file is logged
in data/raw/manifest.json with URL, size, our SHA-256 and, where the provider
publishes one, the provider's checksum (verified by test_phase1.py, gate T7).

Run:  python fetch_data.py
"""
import hashlib
import json
import re
import sys
import time

import requests
from rasterio.warp import transform_bounds

import config as C

S = requests.Session()
S.headers["User-Agent"] = "alpine-hazard-engine/0.1 (research, open data)"


def get_json(url, **params):
    for attempt in range(4):
        r = S.get(url, params=params or None, timeout=60)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
    r.raise_for_status()


def stac_get(path, **params):
    """Try the STAC roots in order; return (json, root_used)."""
    last = None
    for root in C.STAC_ROOTS:
        try:
            return get_json(f"{root}/{path}", **params), root
        except requests.RequestException as e:  # try the next API version
            last = e
    raise SystemExit(f"STAC request failed for {path}: {last}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def provider_checksum(asset):
    """Checksum published by the data provider, as {"sha256": hex} or {"md5": hex}.

    swisstopo STAC: multihash in "file:checksum" (v1) or "checksum:multihash"
    (v0.9); the prefix 1220 means SHA-256. Zenodo: "checksum": "md5:<hex>".
    """
    if not asset:
        return {}
    mh = asset.get("file:checksum") or asset.get("checksum:multihash")
    if isinstance(mh, str) and mh.lower().startswith("1220") and len(mh) == 68:
        return {"sha256": mh[4:].lower()}
    ck = asset.get("checksum")
    if isinstance(ck, str) and ck.startswith("md5:"):
        return {"md5": ck[4:].lower()}
    return {}


def download(url, dest, manifest, group, asset=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    key = str(dest.relative_to(C.RAW))
    prov = provider_checksum(asset)
    head = S.head(url, timeout=60, allow_redirects=True)
    size = int(head.headers.get("Content-Length", 0))
    if dest.exists() and key in manifest and (size == 0 or dest.stat().st_size == size):
        if prov and manifest[key].get("provider") != prov:
            manifest[key]["provider"] = prov      # add checksum to an old entry
            save_manifest(manifest)
        print(f"  skip   {key}")
        return
    print(f"  get    {key}  ({size / 1e6:.1f} MB)")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with S.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    if size and tmp.stat().st_size != size:
        raise SystemExit(f"size mismatch for {url}")
    tmp.rename(dest)
    manifest[key] = {
        "group": group,
        "url": url,
        "bytes": dest.stat().st_size,
        "sha256": sha256(dest),
    }
    if prov:
        manifest[key]["provider"] = prov
    save_manifest(manifest)


def load_manifest():
    if C.MANIFEST.exists():
        return json.loads(C.MANIFEST.read_text())
    return {}


def save_manifest(manifest):
    C.RAW.mkdir(parents=True, exist_ok=True)
    C.MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))


# ---------------------------------------------------------------- tiled products
def stac_tiles(collection, bbox_lv95):
    """All items of a tiled collection in a box: {tile: {year: item}}."""
    w, s, e, n = transform_bounds(C.CRS, "EPSG:4326", *bbox_lv95)
    data, _ = stac_get(
        f"collections/{collection}/items",
        bbox=f"{w:.6f},{s:.6f},{e:.6f},{n:.6f}",
        limit=100,
    )
    items = list(data.get("features", []))
    while True:  # follow pagination
        nxt = [l["href"] for l in data.get("links", []) if l.get("rel") == "next"]
        if not nxt:
            break
        data = get_json(nxt[0])
        items += data.get("features", [])
    tiles = {}
    for it in items:   # item id ends with _<year>_<tile>, e.g. swissalti3d_2024_2628-1139
        m = re.search(r"_(\d{4})_(\d{4}-\d{4})$", it["id"])
        if m:
            tiles.setdefault(m.group(2), {})[int(m.group(1))] = it
    return tiles


def fetch_tile(it, group, suffixes, manifest):
    assets = {a["href"]: a for a in it["assets"].values()}
    for suf in suffixes:
        pick = [h for h in assets if h.endswith(suf)]
        if pick:
            url = pick[0]
            download(url, C.RAW / group / url.rsplit("/", 1)[1], manifest, group, assets[url])
            return
    raise SystemExit(f"no asset ending with {suffixes} in {it['id']}: {sorted(assets)}")


# ---------------------------------------------------------------- swissALTI3D
def fetch_swissalti3d(manifest):
    print("[1/4] swissALTI3D (pre-event terrain)")
    tiles = stac_tiles(C.ALTI_COLLECTION, C.BBOX_LV95)
    years = sorted({y for t in tiles.values() for y in t})
    best = {t: max(y for y in ys if y <= C.ALTI_MAX_YEAR)
            for t, ys in tiles.items() if any(y <= C.ALTI_MAX_YEAR for y in ys)}
    post = [t for t, ys in tiles.items() if C.ALTI_POST_YEAR in ys]
    if not best:
        raise SystemExit("no swissALTI3D tiles found for the bounding box")
    print(f"  {len(best)} tiles, years available: {years}, used: {sorted(set(best.values()))}")
    print(f"  {len(post)} tiles of {C.ALTI_POST_YEAR} kept apart in swissalti3d_post")
    suffixes = (C.ALTI_PREFERRED_SUFFIX, C.ALTI_FALLBACK_SUFFIX)
    for t in sorted(best):
        fetch_tile(tiles[t][best[t]], "swissalti3d", suffixes, manifest)
    for t in sorted(post):
        fetch_tile(tiles[t][C.ALTI_POST_YEAR], "swissalti3d_post", suffixes, manifest)


# ---------------------------------------------------------------- swissSURFACE3D
def fetch_swisssurface3d(manifest):
    print("[4/4] swissSURFACE3D Raster (pre-event LiDAR surface, land-cover mask)")
    tiles = stac_tiles(C.SURF_COLLECTION, C.SURF_BBOX_LV95)
    years = sorted({y for t in tiles.values() for y in t})
    best = {t: max(y for y in ys if y <= C.SURF_MAX_YEAR)
            for t, ys in tiles.items() if any(y <= C.SURF_MAX_YEAR for y in ys)}
    if not best:
        print("  no tiles found: land-cover mask unavailable, gate T9 will be skipped")
        return
    print(f"  {len(best)} tiles, years available: {years}, used: {sorted(set(best.values()))}")
    first = tiles[sorted(best)[0]][best[sorted(best)[0]]]
    print("  assets of the first tile:")
    for a in first["assets"].values():
        print(f"      {a['href'].rsplit('/', 1)[1]}")
    if not any(a["href"].endswith(".tif") for a in first["assets"].values()):
        print("  no GeoTIFF in this collection: land-cover mask unavailable, "
              "gate T9 will be skipped (check SURF_COLLECTION in config.py)")
        return
    for t in sorted(best):
        fetch_tile(tiles[t][best[t]], "swisssurface3d", ("_0.5_2056_5728.tif", ".tif"), manifest)


# ---------------------------------------------------------------- rapid mapping
def fetch_rapidmapping(manifest):
    print("[2/4] swisstopo Rapid Mapping elevation models")
    for tag, item_id in C.RAM_ITEMS.items():
        it, _ = stac_get(f"collections/{C.RAM_COLLECTION}/items/{item_id}")
        names = {a["href"].rsplit("/", 1)[1]: a["href"] for a in it["assets"].values()}
        by_name = {a["href"].rsplit("/", 1)[1]: a for a in it["assets"].values()}
        print(f"  {tag}: {item_id}, assets:")
        for nm in sorted(names):
            print(f"      {nm}")
        elev = {nm: h for nm, h in names.items() if C.is_elevation(nm)}
        if not elev:
            raise SystemExit(f"no elevation asset recognised in {item_id}; "
                             f"adjust ELEV_TOKENS in config.py")
        for nm, url in sorted(elev.items()):
            download(url, C.RAW / "rapidmapping" / tag / nm, manifest, f"rapidmapping/{tag}",
                     by_name[nm])
        for nm, url in sorted(names.items()):
            if nm.endswith(C.REFERENCE_SUFFIX):
                download(url, C.RAW / "rapidmapping" / tag / nm, manifest,
                         f"rapidmapping/{tag}/reference", by_name[nm])

    print("  probe only (second-event candidates, nothing downloaded):")
    for tag, item_id in C.RAM_PROBE_ONLY.items():
        try:
            it, _ = stac_get(f"collections/{C.RAM_COLLECTION}/items/{item_id}")
        except SystemExit as e:
            print(f"    {tag}: NOT reachable ({e})")
            continue
        elev = sorted(a["href"].rsplit("/", 1)[1] for a in it["assets"].values()
                      if C.is_elevation(a["href"].rsplit("/", 1)[1]))
        print(f"    {tag}: elevation assets = {elev or 'none'}")


# ---------------------------------------------------------------- zenodo
def fetch_zenodo(manifest):
    print("[3/4] Zenodo reference dataset (Kang et al. 2026)")
    if not C.FETCH_ZENODO:
        print("  disabled in config.py")
        return
    rec = get_json(f"https://zenodo.org/api/records/{C.ZENODO_RECORD}")
    lic = (rec.get("metadata", {}).get("license") or {}).get("id", "?")
    print(f"  licence: {lic}")
    for f in rec.get("files", []):
        url = f["links"]["self"]
        download(url, C.RAW / "zenodo" / f["key"], manifest, "zenodo", f)


def main():
    manifest = load_manifest()
    fetch_swissalti3d(manifest)
    fetch_rapidmapping(manifest)
    fetch_zenodo(manifest)
    fetch_swisssurface3d(manifest)
    nprov = sum(1 for v in manifest.values() if v.get("provider"))
    print(f"provider checksums recorded for {nprov} of {len(manifest)} files")
    total = sum(v["bytes"] for v in manifest.values())
    print(f"done: {len(manifest)} files, {total / 1e9:.2f} GB, manifest {C.MANIFEST}")


if __name__ == "__main__":
    sys.exit(main())
```

### `extract_reference.py`

```python
#!/usr/bin/env python3
"""Phase 1c: extract the needed files of the published reference dataset.

Source: data/raw/zenodo/blatten_clean.zip (Kang et al. 2026, Zenodo 21511788,
CC BY 4.0), downloaded by fetch_data.py. The archive is 13 GB unpacked; only
the files matching config.REF_PATTERNS (about 60 MB) are extracted to data/ref.

Idempotent: files that already exist with the right size are skipped.

Run:  python extract_reference.py
"""
import fnmatch
import shutil
import sys
import zipfile

import config as C


def main():
    if not C.REF_ZIP.exists():
        raise SystemExit(f"{C.REF_ZIP} not found, run fetch_data.py first")
    out_root = C.REF.parent
    done = skipped = size = 0
    with zipfile.ZipFile(C.REF_ZIP) as z:
        for info in z.infolist():
            name = info.filename
            if info.is_dir() or name.startswith("__MACOSX/"):
                continue
            if not any(fnmatch.fnmatch(name, pat) for pat in C.REF_PATTERNS):
                continue
            dest = out_root / name
            if dest.exists() and dest.stat().st_size == info.file_size:
                skipped += 1
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            done += 1
            size += info.file_size
    print(f"extracted {done} files ({size / 1e6:.1f} MB), {skipped} already present, "
          f"target {C.REF}")
    for must in (C.REF_DEPOSIT, C.REF_MISFITS, C.REF_SHALTOP / "m.d", C.REF_SHALTOP / "z.d"):
        print(f"   {'ok     ' if must.exists() else 'MISSING'} {must.relative_to(out_root)}")


if __name__ == "__main__":
    sys.exit(main())
```

### `build_dem.py`

```python
#!/usr/bin/env python3
"""Phase 1b: build the model grids and the DEM-of-difference (DoD) maps.

For each resolution in config.RESOLUTIONS, on one common LV95 grid:
  dtm_pre    swissALTI3D mosaic, bare earth, before the event
  dsm_pre19  Rapid Mapping surface model, 19 May 2025
  dsm_post   Rapid Mapping surface model, 30 May 2025
  dod_event  dsm_post - dsm_pre19   (surface vs surface: the clean event signal)
  dod_total  dsm_post - dtm_pre     (surface vs bare earth: has vegetation bias)
  ndsm       swissSURFACE3D - swissALTI3D, both pre-event LiDAR: object height
             (trees, houses). Independent of both flights: the land-cover mask.

Outputs in data/dem:
  grid_<res>m.npz       all arrays (float32, NaN = no data) + georeference
  dod_event_<res>m.tif  GeoTIFF for QGIS
  summary.json          volume balance and noise statistics per resolution
  provenance.json       git commit, package versions, config hash, time of the run

Run:  python build_dem.py
"""
import datetime
import hashlib
import json
import platform
import subprocess
import sys

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import reproject

import config as C


def target_grid(res):
    e0, n0, e1, n1 = C.BBOX_LV95
    nx = int(round((e1 - e0) / res))
    ny = int(round((n1 - n0) / res))
    return from_origin(e0, n1, res, res), nx, ny


def warp_to_grid(paths, res, valid=C.VALID_Z_M, merge_res=None):
    """Mosaic one or more rasters and resample (area average) to the grid.

    merge_res: optional coarser cell size for the mosaic step (memory saver).
    """
    transform, nx, ny = target_grid(res)
    out = np.full((ny, nx), np.nan, dtype=np.float32)
    if not paths:
        return out
    srcs = [rasterio.open(p) for p in paths]
    try:
        if len(srcs) > 1:
            kw = {"res": merge_res, "resampling": Resampling.average} if merge_res else {}
            mos, mtr = merge(srcs, nodata=np.nan, dtype="float32", **kw)
            data, src_tr, src_crs, src_nd = mos[0], mtr, srcs[0].crs, np.nan
        else:
            s = srcs[0]
            data = s.read(1).astype(np.float32)
            src_tr, src_crs, src_nd = s.transform, s.crs, s.nodata
            if src_nd is not None and not np.isnan(src_nd):
                data[data == src_nd] = np.nan
                src_nd = np.nan
        # fill values and resampling garbage (seen: -3.4e38 and +1e37)
        data[~((data > valid[0]) & (data < valid[1]))] = np.nan
        reproject(
            source=data, destination=out,
            src_transform=src_tr, src_crs=src_crs or C.CRS, src_nodata=np.nan,
            dst_transform=transform, dst_crs=C.CRS, dst_nodata=np.nan,
            resampling=Resampling.average,
        )
    finally:
        for s in srcs:
            s.close()
    return out


def nmad(x):
    med = np.nanmedian(x)
    return float(1.4826 * np.nanmedian(np.abs(x - med)))


def balance(dod, z, res):
    """Volume balance of one DoD map. Volumes in million m3."""
    cell = res * res
    valid = np.isfinite(dod)
    loss = valid & (dod < -C.LOSS_THRESHOLD_M)
    gain = valid & (dod > C.GAIN_THRESHOLD_M)
    quiet = valid & (np.abs(dod) < C.QUIET_BAND_M)
    out = {
        "valid_fraction": float(valid.mean()),
        "loss_volume_Mm3": float(-np.nansum(dod[loss]) * cell / 1e6),
        "gain_volume_Mm3": float(np.nansum(dod[gain]) * cell / 1e6),
        "loss_area_km2": float(loss.sum() * cell / 1e6),
        "gain_area_km2": float(gain.sum() * cell / 1e6),
        "max_loss_m": float(-np.nanmin(dod)) if valid.any() else None,
        "max_gain_m": float(np.nanmax(dod)) if valid.any() else None,
        "quiet_median_m": float(np.nanmedian(dod[quiet])) if quiet.any() else None,
        "quiet_nmad_m": nmad(dod[quiet]) if quiet.any() else None,
    }
    zz = np.where(np.isfinite(z), z, np.nan)
    for name, mask in (("loss", loss), ("gain", gain)):
        if mask.any():
            w = np.abs(dod[mask])
            out[f"{name}_mean_elev_m"] = float(np.nansum(zz[mask] * w) / np.nansum(w))
        else:
            out[f"{name}_mean_elev_m"] = None
    return out


def zones(g, res):
    """Zone-based budget. g: dict of grids. Volumes in million m3."""
    cell = res * res / 1e6
    z = g["dtm_pre"]
    ny, nx = z.shape
    E = C.BBOX_LV95[0] + (np.arange(nx) + 0.5) * res
    N = C.BBOX_LV95[3] - (np.arange(ny) + 0.5) * res
    EE, NN = np.meshgrid(E, N)
    e0, n0, e1, n1 = C.SOURCE_BOX_LV95
    src = ((EE > e0) & (EE < e1) & (NN > n0) & (NN < n1)
           & (z > C.SOURCE_ELEV_M[0]) & (z < C.SOURCE_ELEV_M[1]))
    dep = (z < C.DEPOSIT_ELEV_MAX_M) & np.isfinite(g["dsm_post"])
    art = z > C.ARTEFACT_ELEV_MIN_M

    def loss(d, m):
        k = m & np.isfinite(d) & (d < -C.LOSS_THRESHOLD_M)
        v = float(-d[k].sum() * cell)
        ze = float((z[k] * -d[k]).sum() / -d[k].sum()) if k.any() else None
        return v, ze

    def gain(d, m):
        k = m & np.isfinite(d) & (d > C.GAIN_THRESHOLD_M)
        v = float(d[k].sum() * cell)
        ze = float((z[k] * d[k]).sum() / d[k].sum()) if k.any() else None
        return v, ze

    out = {}
    for name in ("dod_total", "dod_event", "dod_dtm"):
        d = g[name]
        sv, sz = loss(d, src)
        dv, dz = gain(d, dep)
        out[name] = {
            "source_coverage": float(np.isfinite(d[src]).mean()) if src.any() else 0.0,
            "source_loss_Mm3": sv, "source_mean_elev_m": sz,
            "deposit_gain_Mm3": dv, "deposit_mean_elev_m": dz,
            "deposit_zone_loss_Mm3": loss(d, dep)[0],
            "artefact_loss_Mm3": loss(d, art)[0],
        }
    return out


def provenance():
    """What produced the outputs: code version, environment, configuration."""
    def git(*args):
        try:
            return subprocess.run(("git",) + args, cwd=C.ROOT, capture_output=True,
                                  text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    return {
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "git_commit": git("rev-parse", "HEAD") or None,
        "git_dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "rasterio": rasterio.__version__,
        "config_sha256": hashlib.sha256((C.ROOT / "src" / "config.py").read_bytes()).hexdigest()
        if (C.ROOT / "src" / "config.py").exists() else None,
    }


def write_tif(path, arr, transform):
    with rasterio.open(
        path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1],
        count=1, dtype="float32", crs=C.CRS, transform=transform,
        nodata=np.nan, compress="deflate",
    ) as dst:
        dst.write(arr, 1)


def main():
    C.DEM.mkdir(parents=True, exist_ok=True)
    alti = sorted((C.RAW / "swissalti3d").glob("*.tif"))
    alti_post = sorted((C.RAW / "swissalti3d_post").glob("*.tif"))
    surf = sorted((C.RAW / "swisssurface3d").glob("*.tif"))
    print(f"swissALTI3D {C.ALTI_POST_YEAR} tiles (post candidates): {len(alti_post)}, "
          f"swissSURFACE3D tiles (land-cover mask): {len(surf)}")
    def elev(tag):
        return sorted(p for p in (C.RAW / "rapidmapping" / tag).glob("*.tif")
                      if C.is_elevation(p.name))
    pre19, post = elev("pre19"), elev("post30")
    ref = sorted((C.RAW / "rapidmapping" / "post30").glob("*" + C.REFERENCE_SUFFIX))
    print(f"inputs: {len(alti)} swissALTI3D tiles, {len(pre19)} pre19, {len(post)} post30, "
          f"{len(ref)} swisstopo reference diff")
    for p in pre19 + post:
        print(f"   elevation: {p.name}")
    if not alti or not post:
        raise SystemExit("missing inputs, run fetch_data.py first")

    summary = {"bbox_lv95": C.BBOX_LV95, "published_volume_Mm3": C.PUBLISHED_VOLUME_MM3}
    for res in C.RESOLUTIONS:
        tag = f"{res:g}m"
        transform, nx, ny = target_grid(res)
        print(f"[{tag}] grid {nx} x {ny}")
        dtm_pre = warp_to_grid(alti, res)
        dsm_pre19 = warp_to_grid(pre19, res)
        dsm_post = warp_to_grid(post, res)
        dtm_post = warp_to_grid(alti_post, res)
        dod_dtm = dtm_post - dtm_pre      # bare earth vs bare earth, if 2025 is post-event
        dod_event = dsm_post - dsm_pre19
        dod_total = dsm_post - dtm_pre

        ref_diff = warp_to_grid(ref, res, valid=C.VALID_DIFF_M)
        ndsm = warp_to_grid(surf, res, merge_res=C.SURF_MERGE_RES) - dtm_pre

        np.savez_compressed(
            C.DEM / f"grid_{tag}.npz",
            dtm_pre=dtm_pre, dsm_pre19=dsm_pre19, dsm_post=dsm_post,
            dod_event=dod_event, dod_total=dod_total, ref_diff=ref_diff,
            dtm_post=dtm_post, dod_dtm=dod_dtm, ndsm=ndsm,
            e_min=C.BBOX_LV95[0], n_max=C.BBOX_LV95[3], res=res,
        )
        write_tif(C.DEM / f"dod_event_{tag}.tif", dod_event, transform)
        write_tif(C.DEM / f"dod_total_{tag}.tif", dod_total, transform)

        summary[tag] = {
            "nx": nx, "ny": ny,
            "dtm_valid_fraction": float(np.isfinite(dtm_pre).mean()),
            "dtm_min_m": float(np.nanmin(dtm_pre)),
            "dtm_max_m": float(np.nanmax(dtm_pre)),
            "event": balance(dod_event, dtm_pre, res),
            "total": balance(dod_total, dtm_pre, res),
        }
        write_tif(C.DEM / f"dod_dtm_{tag}.tif", dod_dtm, transform)
        summary[tag]["dtm_post_valid_fraction"] = float(np.isfinite(dtm_post).mean())
        summary[tag]["ndsm_valid_fraction"] = float(np.isfinite(ndsm).mean())
        summary[tag]["zones"] = zones(
            {"dtm_pre": dtm_pre, "dsm_post": dsm_post, "dod_total": dod_total,
             "dod_event": dod_event, "dod_dtm": dod_dtm}, res)
        for k, v in summary[tag]["zones"].items():
            print(f"   zones {k}: source {v['source_loss_Mm3']:.2f} Mm3 "
                  f"(coverage {v['source_coverage']:.2f}), deposit {v['deposit_gain_Mm3']:.2f} Mm3, "
                  f"deposit-zone loss {v['deposit_zone_loss_Mm3']:.2f}, "
                  f"artefact {v['artefact_loss_Mm3']:.2f}")
        # swisstopo's own diff vs ours: tells which baseline they used
        xc = {}
        for name, ours in (("event", dod_event), ("total", dod_total)):
            d = ref_diff - ours
            m = np.isfinite(d)
            xc[name] = ({"cells": int(m.sum()), "median_m": float(np.median(d[m])),
                         "nmad_m": nmad(d[m])} if m.any() else None)
        summary[tag]["reference_minus_ours"] = xc
        print(f"   swisstopo diff minus ours: {xc}")
        ev = summary[tag]["event"]
        print(f"   event DoD: loss {ev['loss_volume_Mm3']:.2f} Mm3, "
              f"gain {ev['gain_volume_Mm3']:.2f} Mm3, "
              f"quiet NMAD {ev['quiet_nmad_m']}")

    (C.DEM / "summary.json").write_text(json.dumps(summary, indent=1))
    (C.DEM / "provenance.json").write_text(json.dumps(provenance(), indent=1))
    print(f"written: {C.DEM / 'summary.json'}")


if __name__ == "__main__":
    sys.exit(main())
```

### `compare_ref.py`

```python
#!/usr/bin/env python3
"""Phase 1 addendum: our difference maps against the published deposit map.

Reference: Kang et al. 2026, Zenodo 21511788, deposit_all_5m.tiff.
Answers: why is our deposit gain (18 Mm3) twice the published one (9.3 Mm3)?

Writes docs/figures/phase1_deposit_vs_ref.png and prints the budget.

Run:  python compare_ref.py
"""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject
from scipy.ndimage import binary_dilation

import config as C
from build_dem import nmad, target_grid

RES = C.FINE_RES


def main():
    g = np.load(C.DEM / f"grid_{RES:g}m.npz")
    z, ev, tot = g["dtm_pre"], g["dod_event"], g["dod_total"]
    transform, nx, ny = target_grid(RES)
    cell = RES * RES / 1e6
    M = {"resolution_m": RES}      # metrics for the acceptance gates

    ref = np.full((ny, nx), np.nan, dtype=np.float32)
    with rasterio.open(C.REF_DEPOSIT) as s:
        a = s.read(1).astype(np.float32)
        if s.nodata is not None:
            a[a == s.nodata] = np.nan
        a[~np.isfinite(a) | (np.abs(a) > 1e4)] = np.nan
        ref_bounds = s.bounds
        reproject(a, ref, src_transform=s.transform, src_crs=s.crs, src_nodata=np.nan,
                  dst_transform=transform, dst_crs=C.CRS, dst_nodata=np.nan,
                  resampling=Resampling.average)
    cover = np.isfinite(ref)                       # extent of their raster
    foot = cover & (ref > C.REF_THICKNESS_MIN_M)   # their deposit footprint
    low = z < C.DEPOSIT_ELEV_MAX_M

    M["ref_deposit_Mm3"] = float(np.nansum(ref[foot]) * cell)
    M["ref_footprint_km2"] = float(foot.sum() * cell)
    print(f"reference raster extent {tuple(round(v) for v in ref_bounds)}")
    print(f"reference deposit: {np.nansum(ref[foot]) * cell:.2f} Mm3 on "
          f"{foot.sum() * cell:.2f} km2, max {np.nanmax(ref):.1f} m, "
          f"elevation {np.nanmin(z[foot]):.0f}..{np.nanmax(z[foot]):.0f} m\n")

    def vol(d, m, thr=None):
        k = m & np.isfinite(d)
        if thr is not None:
            k &= d > thr
        return float(d[k].sum() * cell), float(k.sum() * cell)

    print("our event map (30 May minus 19 May), gain above "
          f"{C.GAIN_THRESHOLD_M:g} m, below {C.DEPOSIT_ELEV_MAX_M:g} m:")
    rows = (("inside their footprint", foot & low),
            ("outside footprint, inside their raster", cover & ~foot & low),
            ("outside their raster", ~cover & low))
    for name, m in rows:
        v, a = vol(ev, m, C.GAIN_THRESHOLD_M)
        print(f"   {name:42s} {v:6.2f} Mm3 on {a:5.2f} km2")
    v, a = vol(ev, foot)
    print(f"   net change inside footprint (no threshold)  {v:6.2f} Mm3 on {a:5.2f} km2")
    print(f"   footprint covered by the 19 May flight: "
          f"{np.isfinite(ev[foot]).mean():.2f}\n")

    k = foot & np.isfinite(ev)
    d = ev[k] - ref[k]
    print("cell by cell inside the footprint, ours minus theirs:")
    print(f"   median {np.median(d):+.2f} m, NMAD {nmad(d):.2f} m, "
          f"correlation {np.corrcoef(ev[k], ref[k])[0, 1]:.3f}")
    for lo, hi in ((0, 5), (5, 15), (15, 40)):
        kk = k & (ref >= lo) & (ref < hi)
        if kk.any():
            print(f"   where theirs is {lo:2d}-{hi:2d} m: ours median "
                  f"{np.median(ev[kk]):+6.2f} m ({kk.sum()} cells)")

    big = np.isfinite(ev) & (ev > 40.0) & low
    print(f"\nour cells with gain above 40 m: {big.sum()} cells, "
          f"{ev[big].sum() * cell:.2f} Mm3, of which inside their footprint: "
          f"{(big & foot).sum()}")

    # ---- same comparison with the bare-earth baseline (what they most likely used)
    totp = np.clip(tot, 0, None)
    k = foot & np.isfinite(tot)
    d = totp[k] - ref[k]
    print("\nour total map (30 May minus swissALTI3D 2024), negatives clipped, inside footprint:")
    print(f"   volume {totp[k].sum() * cell:.2f} Mm3 (published {np.nansum(ref[foot]) * cell:.2f}), "
          f"coverage {k.sum() / foot.sum():.2f}")
    print(f"   ours minus theirs: median {np.median(d):+.2f} m, NMAD {nmad(d):.2f} m, "
          f"correlation {np.corrcoef(totp[k], ref[k])[0, 1]:.3f}")
    M["deposit_in_footprint_Mm3"] = float(totp[k].sum() * cell)
    M["deposit_footprint_coverage"] = float(k.sum() / foot.sum())
    M["deposit_diff_median_m"] = float(np.median(d))
    M["deposit_diff_nmad_m"] = nmad(d)
    M["deposit_rmse_m"] = float(np.sqrt(np.mean(d ** 2)))
    M["deposit_corr"] = float(np.corrcoef(totp[k], ref[k])[0, 1])

    # ---- honest noise of the event map, by land cover (outside deposit and source)
    e0, n0, e1, n1 = C.SOURCE_BOX_LV95
    E = C.BBOX_LV95[0] + (np.arange(nx) + 0.5) * RES
    N = C.BBOX_LV95[3] - (np.arange(ny) + 0.5) * RES
    EE, NN = np.meshgrid(E, N)
    srcbox = (EE > e0) & (EE < e1) & (NN > n0) & (NN < n1)
    away = cover & ~binary_dilation(foot, iterations=10) & ~srcbox & np.isfinite(ev) & np.isfinite(tot)
    print("\nnoise of the event map away from deposit and source:")
    for name, m in (("bare ground (|total| < 1.5 m)", away & (np.abs(tot) < 1.5)),
                    ("canopy (total > 5 m)", away & (tot > 5.0))):
        if m.any():
            x = ev[m]
            print(f"   {name:30s} {m.sum() * cell:5.2f} km2: median {np.median(x):+.2f} m, "
                  f"NMAD {nmad(x):.2f} m, p95 |x| {np.percentile(np.abs(x), 95):.1f} m, "
                  f"gain above {C.GAIN_THRESHOLD_M:g} m: {x[x > C.GAIN_THRESHOLD_M].sum() * cell:.2f} Mm3")

    # ---- the same split with a mask that is independent of both flights:
    #      object height from pre-event LiDAR (swissSURFACE3D minus swissALTI3D)
    ndsm = g["ndsm"] if "ndsm" in g.files else np.full_like(ev, np.nan)
    far = cover & ~binary_dilation(foot, iterations=10) & ~srcbox & np.isfinite(ev) & np.isfinite(ndsm)
    M["landcover"] = {}
    if far.any():
        print("\nnoise of the event map by independent land cover (pre-event LiDAR object height):")
        for key, name, m in (("bare", f"bare ground (height < {C.BARE_MAX_M:g} m)", far & (np.abs(ndsm) < C.BARE_MAX_M)),
                             ("canopy", f"canopy or building (height > {C.CANOPY_MIN_M:g} m)", far & (ndsm > C.CANOPY_MIN_M))):
            if m.any():
                x = ev[m]
                M["landcover"][key] = {
                    "area_km2": float(m.sum() * cell), "median_m": float(np.median(x)),
                    "nmad_m": nmad(x), "p95_abs_m": float(np.percentile(np.abs(x), 95)),
                    "gain_Mm3": float(x[x > C.GAIN_THRESHOLD_M].sum() * cell)}
                r = M["landcover"][key]
                print(f"   {name:36s} {r['area_km2']:5.2f} km2: median {r['median_m']:+.2f} m, "
                      f"NMAD {r['nmad_m']:.2f} m, p95 |x| {r['p95_abs_m']:.1f} m, "
                      f"gain above {C.GAIN_THRESHOLD_M:g} m: {r['gain_Mm3']:.2f} Mm3")
    else:
        print("\nno independent land-cover mask (run fetch_data.py and build_dem.py again)")

    # ---- their SHALTOP release mass and terrain (ASCII, 8 m grid)
    try:
        with rasterio.open(C.REF_DEPOSIT.with_name("deposit_all_8m.tiff")) as s8:
            tr8, w8, h8 = s8.transform, s8.width, s8.height
        m = np.loadtxt(C.REF_SHALTOP / "m.d").reshape(h8, w8)
        zz = np.loadtxt(C.REF_SHALTOP / "z.d").reshape(h8, w8)
        ours8 = np.full((h8, w8), np.nan, dtype=np.float32)
        reproject(z, ours8, src_transform=transform, src_crs=C.CRS, src_nodata=np.nan,
                  dst_transform=tr8, dst_crs=C.CRS, dst_nodata=np.nan,
                  resampling=Resampling.average)
        ok = np.isfinite(ours8)
        best = None
        corrs = []
        for name, f in (("rows north to south", lambda a: a), ("rows south to north", np.flipud)):
            c = np.corrcoef(f(zz)[ok], ours8[ok])[0, 1]
            print(f"\nSHALTOP z.d as '{name}': correlation with our terrain {c:.4f}", end="")
            corrs.append(float(c))
            if best is None or c > best[0]:
                best = (c, name, f)
        _, name, f = best
        zz, m = f(zz), f(m)
        off = float(np.nanmedian(ours8[ok] - zz[ok]))
        print(f"\n   using '{name}', z offset {off:.1f} m, residual NMAD {nmad(ours8[ok] - zz[ok] - off):.2f} m")
        gy, gx = np.gradient(zz, 8.0)
        cosn = 1.0 / np.sqrt(1.0 + gx**2 + gy**2)
        rel = m > 0
        rr, cc = np.where(rel)
        xe = tr8.c + (cc + 0.5) * tr8.a
        yn = tr8.f + (rr + 0.5) * tr8.e
        inbox = (xe > e0) & (xe < e1) & (yn > n0) & (yn < n1)
        print(f"SHALTOP release: {rel.sum()} cells = {rel.sum() * 64 / 1e6:.3f} km2, max {m.max():.0f} m")
        v_vert = float((m[rel] / cosn[rel]).sum() * 64 / 1e6)
        raw = float(m.sum() * 64 / 1e6)
        print(f"   volume with thickness read as slope-normal (h / cos) {v_vert:.2f} Mm3; "
              f"plain sum of stored thickness x cell area {raw:.2f} "
              f"(not a volume if thickness is slope-normal); "
              f"mean slope {np.degrees(np.arccos(cosn[rel].mean())):.0f} deg")
        table = None
        if C.REF_MISFITS.exists():
            with open(C.REF_MISFITS, newline="") as fh:
                table = float(next(csv.DictReader(fh))["glacier_volume"]) / 1e6
            print(f"   release volume in their misfit table: {table:.2f} Mm3")
        M["shaltop"] = {
            "orientation": name, "corr_best": max(corrs), "corr_other": min(corrs),
            "z_offset_m": off, "z_residual_nmad_m": nmad(ours8[ok] - zz[ok] - off),
            "release_cells": int(rel.sum()), "release_vertical_Mm3": v_vert,
            "release_plain_sum_Mm3": raw, "release_table_Mm3": table,
            "release_in_source_box": float(inbox.mean())}
        print(f"   extent E {xe.min():.0f}..{xe.max():.0f}, N {yn.min():.0f}..{yn.max():.0f}, "
              f"terrain {zz[rel].min() + off:.0f}..{zz[rel].max() + off:.0f} m")
        print(f"   release cells inside our source box: {inbox.mean():.2f}")
    except (OSError, ValueError) as e:
        print(f"\nSHALTOP inputs not read: {e}")

    # figure, cropped to their raster
    rows_, cols_ = np.where(cover)
    sl = (slice(rows_.min(), rows_.max() + 1), slice(cols_.min(), cols_.max() + 1))
    ext = [(C.BBOX_LV95[0] + sl[1].start * RES) / 1e3, (C.BBOX_LV95[0] + sl[1].stop * RES) / 1e3,
           (C.BBOX_LV95[3] - sl[0].stop * RES) / 1e3, (C.BBOX_LV95[3] - sl[0].start * RES) / 1e3]
    fig, ax = plt.subplots(1, 3, figsize=(21, 6.5))
    panels = ((np.where(foot, ref, np.nan), "Published deposit thickness (Kang et al. 2026)", "viridis", 0, 35),
              (np.where(np.abs(ev) > 1, ev, np.nan), "Ours: 30 May minus 19 May 2025", "RdBu", -35, 35),
              (np.where(cover, ev - np.nan_to_num(ref), np.nan), "Ours minus published", "RdBu", -20, 20))
    for a, (d, title, cmap, lo, hi) in zip(ax, panels):
        a.imshow(z[sl], cmap="gray", extent=ext)
        im = a.imshow(d[sl], cmap=cmap, vmin=lo, vmax=hi, extent=ext, alpha=0.9)
        a.contour(foot[sl].astype(float), levels=[0.5], colors="k", linewidths=0.7,
                  extent=ext, origin="upper")
        a.set_title(title, fontsize=10)
        a.set_xlabel("E LV95 [km]"); a.set_ylabel("N LV95 [km]")
        fig.colorbar(im, ax=a, shrink=0.75, label="m")
    out = C.ROOT / "docs" / "figures" / "phase1_deposit_vs_ref.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(out, dpi=130)
    print(f"\nwritten: {out}")
    C.REF_SUMMARY.write_text(json.dumps(M, indent=1))
    print(f"written: {C.REF_SUMMARY}")


if __name__ == "__main__":
    main()
```

### `test_phase1.py`

```python
#!/usr/bin/env python3
"""Phase 1 acceptance gates on the real data.

Revised 30 Dec 2026 after external review. Gates T4 (co-registration on
pre-filtered cells) and T5 (order-of-magnitude balance) were retired: both
could pass on wrong data. T6 lost its deposit half for the same reason.

  T1   manifest integrity (files present, sizes)
  T2   pre-event terrain coverage and range
  T3   both flights cover the event centre
  T6   source volume, two-sided against the published value
  T7   checksums: local SHA-256 and the data providers' own checksums
  T8   grid independence of the source volume (5, 10, 20 m)
  T9   co-registration on bare stable ground, mask independent of both flights
  T10  deposit volume inside the published footprint, two-sided
  T11  deposit thickness pattern against the published raster
  T12  orientation and georeference of the SHALTOP grid
  T13  SHALTOP release volume with thickness read as slope-normal

Status: PASS, FAIL, OPEN (known unresolved, documented) or SKIP (input missing).
The synthetic pipeline test (T16) is in test_synthetic.py and needs no data.

Run:  python test_phase1.py
"""
import hashlib
import json
import sys

import config as C

KNOWN_OPEN = {"T11"}   # see docs/wiki/01-phase1-data.md, open points
results = []


def check(gate, name, ok, detail):
    status = "PASS" if ok else ("OPEN" if gate in KNOWN_OPEN else "FAIL")
    results.append(status)
    print(f"[{status}] {gate:4s} {name}: {detail}")


def skip(gate, name, why):
    results.append("SKIP")
    print(f"[SKIP] {gate:4s} {name}: {why}")


def digest(path, algo):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not C.MANIFEST.exists():
        raise SystemExit("no manifest, run fetch_data.py first")
    man = json.loads(C.MANIFEST.read_text())

    # T1 ---------------------------------------------------------------
    bad = [k for k, v in man.items()
           if not (C.RAW / k).exists() or (C.RAW / k).stat().st_size != v["bytes"]]
    groups = {v["group"] for v in man.values()}
    need = {"swissalti3d", "rapidmapping/pre19", "rapidmapping/post30"}
    check("T1", "manifest integrity", not bad and need <= groups,
          f"{len(man)} files, {len(bad)} broken, groups {sorted(groups)}")

    summ_all = json.loads((C.DEM / "summary.json").read_text())
    summ = summ_all[f"{C.MAIN_RES:g}m"]

    # T2 ---------------------------------------------------------------
    ok = (summ["dtm_valid_fraction"] > 0.99
          and 1000.0 < summ["dtm_min_m"] < 1800.0
          and 3000.0 < summ["dtm_max_m"] < 4100.0)
    check("T2", "pre-event terrain", ok,
          f"valid {summ['dtm_valid_fraction']:.3f}, "
          f"z {summ['dtm_min_m']:.0f}..{summ['dtm_max_m']:.0f} m")

    # T3 ---------------------------------------------------------------
    import numpy as np
    g = np.load(C.DEM / f"grid_{C.MAIN_RES:g}m.npz")
    res = float(g["res"])
    ce, cn = C.EVENT_CENTER_LV95
    j = int((ce - float(g["e_min"])) / res)
    i = int((float(g["n_max"]) - cn) / res)
    win = (slice(max(i - 20, 0), i + 20), slice(max(j - 20, 0), j + 20))
    c19 = float(np.isfinite(g["dsm_pre19"][win]).mean())
    c30 = float(np.isfinite(g["dsm_post"][win]).mean())
    check("T3", "flights cover event centre", c19 > 0.9 and c30 > 0.9,
          f"19 May {c19:.2f}, 30 May {c30:.2f} (valid fraction, 400 m window)")

    # T6 ---------------------------------------------------------------
    ref = C.PUBLISHED_VOLUME_MM3
    zt = summ["zones"]["dod_total"]
    src = zt["source_loss_Mm3"]
    dev = src / ref - 1.0
    check("T6", "source volume", abs(dev) <= C.TOL_SOURCE_VOLUME and zt["source_coverage"] > 0.99,
          f"{src:.2f} Mm3, {dev:+.1%} from published {ref} "
          f"(tolerance {C.TOL_SOURCE_VOLUME:.0%}), coverage {zt['source_coverage']:.2f}")

    # T7 ---------------------------------------------------------------
    changed, prov_ok, prov_bad = [], 0, []
    for k, v in sorted(man.items()):
        if k in bad:
            continue
        p = C.RAW / k
        if v.get("sha256") and digest(p, "sha256") != v["sha256"]:
            changed.append(k)
        for algo, want in (v.get("provider") or {}).items():
            if digest(p, algo) == want:
                prov_ok += 1
            else:
                prov_bad.append(k)
    if prov_ok + len(prov_bad) == 0:
        skip("T7", "checksums", f"{len(changed)} files changed since download; no provider "
             f"checksums in the manifest yet, run fetch_data.py again")
    else:
        check("T7", "checksums", not changed and not prov_bad,
              f"{len(man) - len(bad)} files re-hashed, {len(changed)} changed since download; "
              f"provider checksum matched for {prov_ok}, mismatched for {len(prov_bad)}")

    # T8 ---------------------------------------------------------------
    vols = {f"{r:g}m": summ_all[f"{r:g}m"]["zones"]["dod_total"]["source_loss_Mm3"]
            for r in C.RESOLUTIONS if f"{r:g}m" in summ_all}
    if len(vols) < 3:
        skip("T8", "grid independence", f"only {sorted(vols)} built")
    else:
        spread = (max(vols.values()) - min(vols.values())) / np.mean(list(vols.values()))
        check("T8", "grid independence", spread <= C.TOL_GRID_SPREAD,
              ", ".join(f"{k} {v:.2f}" for k, v in sorted(vols.items()))
              + f" Mm3, spread {spread:.1%} (tolerance {C.TOL_GRID_SPREAD:.0%})")

    # T9 .. T13 need the reference comparison ---------------------------
    if not C.REF_SUMMARY.exists():
        for gate, name in (("T9", "co-registration"), ("T10", "deposit volume"),
                           ("T11", "deposit pattern"), ("T12", "SHALTOP grid"),
                           ("T13", "SHALTOP release volume")):
            skip(gate, name, "run extract_reference.py and compare_ref.py first")
    else:
        R = json.loads(C.REF_SUMMARY.read_text())

        bare = R.get("landcover", {}).get("bare")
        if not bare:
            skip("T9", "co-registration", "no independent land-cover mask "
                 "(swissSURFACE3D tiles missing)")
        else:
            ok = (abs(bare["median_m"]) <= C.TOL_COREG_MEDIAN_M
                  and bare["nmad_m"] <= C.TOL_COREG_NMAD_M
                  and bare["area_km2"] >= C.MIN_STABLE_AREA_KM2)
            can = R["landcover"].get("canopy")
            check("T9", "co-registration, bare stable ground", ok,
                  f"{bare['area_km2']:.2f} km2, median {bare['median_m']:+.2f} m, "
                  f"NMAD {bare['nmad_m']:.2f} m, p95 {bare['p95_abs_m']:.1f} m"
                  + (f"; under canopy median {can['median_m']:+.2f} m, NMAD {can['nmad_m']:.2f} m"
                     if can else ""))

        dv = R["deposit_in_footprint_Mm3"] / R["ref_deposit_Mm3"] - 1.0
        check("T10", "deposit volume in published footprint",
              abs(dv) <= C.TOL_DEPOSIT_VOLUME and R["deposit_footprint_coverage"] > 0.99,
              f"{R['deposit_in_footprint_Mm3']:.2f} Mm3, {dv:+.1%} from published "
              f"{R['ref_deposit_Mm3']:.2f} (tolerance {C.TOL_DEPOSIT_VOLUME:.0%})")

        check("T11", "deposit thickness pattern",
              R["deposit_corr"] >= C.MIN_DEPOSIT_CORR
              and R["deposit_diff_nmad_m"] <= C.MAX_DEPOSIT_NMAD_M,
              f"correlation {R['deposit_corr']:.2f} (need {C.MIN_DEPOSIT_CORR}), "
              f"NMAD {R['deposit_diff_nmad_m']:.2f} m (need {C.MAX_DEPOSIT_NMAD_M}), "
              f"RMSE {R['deposit_rmse_m']:.2f} m")

        sh = R.get("shaltop")
        if not sh:
            skip("T12", "SHALTOP grid", "m.d / z.d not read")
            skip("T13", "SHALTOP release volume", "m.d / z.d not read")
        else:
            check("T12", "SHALTOP grid orientation",
                  sh["corr_best"] > 0.999 and sh["corr_other"] < 0.5
                  and sh["z_residual_nmad_m"] < 3.0,
                  f"{sh['orientation']}: correlation {sh['corr_best']:.4f} "
                  f"(other {sh['corr_other']:.2f}), residual NMAD {sh['z_residual_nmad_m']:.2f} m")
            if sh.get("release_table_Mm3") is None:
                skip("T13", "SHALTOP release volume", "misfit table not found")
            else:
                d1 = sh["release_vertical_Mm3"] / sh["release_table_Mm3"] - 1.0
                d2 = sh["release_plain_sum_Mm3"] / sh["release_table_Mm3"] - 1.0
                check("T13", "SHALTOP release volume", abs(d1) <= C.TOL_RELEASE_VOLUME,
                      f"slope-normal reading {sh['release_vertical_Mm3']:.2f} Mm3 ({d1:+.1%}), "
                      f"plain sum {sh['release_plain_sum_Mm3']:.2f} ({d2:+.1%}), "
                      f"their table {sh['release_table_Mm3']:.2f}")

    n = {s: results.count(s) for s in ("PASS", "OPEN", "SKIP", "FAIL")}
    print(f"\nphase 1 gates: {n['PASS']} passed, {n['OPEN']} open, "
          f"{n['SKIP']} skipped, {n['FAIL']} failed")
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
```

### `test_synthetic.py`

```python
#!/usr/bin/env python3
"""T16: the DEM pipeline on synthetic rasters with analytically known volumes.

Needs no downloaded data. Builds small GeoTIFFs in a temporary directory and
runs them through the same functions as the real data (build_dem.warp_to_grid
and build_dem.balance), at 5, 10 and 20 m.

Body: a box 100 m x 200 m x 10 m = 200 000 m3 exactly.

  a  flat ground, box aligned with all grids
  b  inclined ground (30 % and 50 % slope), same box
  c  box shifted by (3 m, 7 m): cells are cut, tests area-average resampling
  d  20 m x 20 m no-data hole inside the box: expected 196 000 m3
  e  fill values (-3.4e38 block, +1e37 pixels) must not change the volume
  f  a difference product next to the elevation raster must not be selected

Two volume measures are reported:
  net        sum of all elevation change x cell area (no threshold)
  threshold  build_dem.balance(), counts only cells above GAIN_THRESHOLD_M

Run:  python test_synthetic.py
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

import config as C

C.BBOX_LV95 = (2600000.0, 1200000.0, 2601000.0, 1201000.0)   # 1 km test tile
import build_dem as B   # noqa: E402  (after the bbox override)

E0, N0, E1, N1 = C.BBOX_LV95
SRC_RES = 1.0
V_BOX = 100.0 * 200.0 * 10.0
TOL_EXACT = 0.001
TOL_THRESHOLD_5M = 0.05
results = []


def check(name, ok, detail):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def coords():
    n = int((E1 - E0) / SRC_RES)
    e = E0 + (np.arange(n) + 0.5) * SRC_RES
    nn = N1 - (np.arange(n) + 0.5) * SRC_RES
    return np.meshgrid(e, nn)


def write(path, arr, nodata=-3.4028234663852886e38):
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1],
                       count=1, dtype="float32", crs=C.CRS, nodata=nodata,
                       transform=from_origin(E0, N1, SRC_RES, SRC_RES)) as d:
        d.write(arr.astype("float32"), 1)


def box(EE, NN, de=0.0, dn=0.0):
    return ((EE > E0 + 400 + de) & (EE < E0 + 500 + de)
            & (NN > N0 + 400 + dn) & (NN < N0 + 600 + dn))


def volumes(pre_path, post_path, res):
    pre = B.warp_to_grid([pre_path], res)
    post = B.warp_to_grid([post_path], res)
    dod = post - pre
    net = float(np.nansum(dod) * res * res)
    thr = B.balance(dod, pre, res)["gain_volume_Mm3"] * 1e6
    return net, thr


def main():
    EE, NN = coords()
    tmp = Path(tempfile.mkdtemp(prefix="ahe_t16_"))
    grounds = {
        "a flat": np.full(EE.shape, 1500.0),
        "b slope 30%": 1500.0 + 0.3 * (EE - E0),
        "b slope 50%": 1500.0 + 0.5 * (NN - N0) + 0.1 * (EE - E0),
    }
    for name, ground in grounds.items():
        write(tmp / "pre.tif", ground)
        write(tmp / "post.tif", ground + 10.0 * box(EE, NN))
        for res in (5.0, 10.0, 20.0):
            net, thr = volumes(tmp / "pre.tif", tmp / "post.tif", res)
            check(f"{name}, aligned box, {res:g} m",
                  abs(net / V_BOX - 1) < TOL_EXACT and abs(thr / V_BOX - 1) < TOL_EXACT,
                  f"net {net:.0f}, threshold {thr:.0f} (exact {V_BOX:.0f} m3)")

    ground = grounds["b slope 30%"]
    write(tmp / "pre.tif", ground)
    write(tmp / "post.tif", ground + 10.0 * box(EE, NN, 3.0, 7.0))
    for res in (5.0, 10.0, 20.0):
        net, thr = volumes(tmp / "pre.tif", tmp / "post.tif", res)
        ok = abs(net / V_BOX - 1) < TOL_EXACT
        if res == 5.0:
            ok = ok and abs(thr / V_BOX - 1) < TOL_THRESHOLD_5M
        check(f"c shifted box, {res:g} m", ok,
              f"net {net:.0f} ({net / V_BOX - 1:+.2%}), "
              f"threshold {thr:.0f} ({thr / V_BOX - 1:+.2%}, edge cells below "
              f"{C.GAIN_THRESHOLD_M:g} m are dropped)")

    post = ground + 10.0 * box(EE, NN)
    hole = (EE > E0 + 440) & (EE < E0 + 460) & (NN > N0 + 500) & (NN < N0 + 520)
    post_h = post.copy()
    post_h[hole] = -3.4028234663852886e38
    write(tmp / "post.tif", post_h)
    for res in (5.0, 10.0, 20.0):
        net, thr = volumes(tmp / "pre.tif", tmp / "post.tif", res)
        want = V_BOX - 20 * 20 * 10
        check(f"d no-data hole, {res:g} m", abs(net / want - 1) < TOL_EXACT,
              f"net {net:.0f} (expected {want:.0f}: the hole is excluded, not filled)")

    post_f = post.copy()
    post_f[:50, :] = -3.4028234663852886e38          # block of declared fill
    post_f[700:703, 700:703] = 1.5e37                # undeclared positive garbage
    pre_f = ground.copy()
    pre_f[:50, :] = -3.4028234663852886e38
    write(tmp / "pre_f.tif", pre_f)
    write(tmp / "post.tif", post_f, nodata=None)     # nodata flag missing on purpose
    net, thr = volumes(tmp / "pre_f.tif", tmp / "post.tif", 5.0)
    check("e fill values, 5 m", abs(net / V_BOX - 1) < TOL_EXACT,
          f"net {net:.0f} (exact {V_BOX:.0f})")

    names = ["ram-x-dsm-raster.tif", "ram-x-dsm-diff.tif", "ram-x-dsm-hillshade.tif"]
    picked = [n for n in names if C.is_elevation(n)]
    check("f asset selection", picked == ["ram-x-dsm-raster.tif"], f"selected {picked}")

    print(f"\nT16 synthetic pipeline: {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
```

### `plot_dod.py`

```python
#!/usr/bin/env python3
"""Phase 1c: map and elevation profile of the DEM-of-difference.

Writes docs/figures/phase1_dod.png and prints the volume balance per
200 m elevation band. This is the picture used to define the source and
deposit zones (and it becomes the first figure of the wiki).

Run:  python plot_dod.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config as C

RES_TAG = f"{C.FINE_RES:g}m"
BAND_M = 200.0
CLIM_M = 60.0


def hillshade(z, res, az=315.0, alt=45.0):
    gy, gx = np.gradient(np.nan_to_num(z, nan=np.nanmin(z)), res)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, h = np.radians(az), np.radians(alt)
    return np.sin(h) * np.sin(slope) + np.cos(h) * np.cos(slope) * np.cos(a - aspect)


def bands(dod, z, res):
    cell = res * res / 1e6
    edges = np.arange(np.floor(np.nanmin(z) / BAND_M) * BAND_M,
                      np.nanmax(z) + BAND_M, BAND_M)
    loss, gain = [], []
    for lo in edges[:-1]:
        m = np.isfinite(dod) & (z >= lo) & (z < lo + BAND_M)
        d = dod[m]
        loss.append(-d[d < -C.LOSS_THRESHOLD_M].sum() * cell)
        gain.append(d[d > C.GAIN_THRESHOLD_M].sum() * cell)
    return edges[:-1], np.array(loss), np.array(gain)


def main():
    g = np.load(C.DEM / f"grid_{RES_TAG}.npz")
    res = float(g["res"])
    z, ev, tot = g["dtm_pre"], g["dod_event"], g["dod_total"]
    e0, n1 = float(g["e_min"]), float(g["n_max"])
    ny, nx = z.shape
    ext = [e0 / 1e3, (e0 + nx * res) / 1e3, (n1 - ny * res) / 1e3, n1 / 1e3]
    hs = hillshade(z, res)

    fig, ax = plt.subplots(1, 3, figsize=(21, 7), width_ratios=[1.2, 1.2, 0.8])
    for a, d, title in ((ax[0], ev, "Event DoD: 30 May minus 19 May 2025 (surface vs surface)"),
                        (ax[1], tot, "Total DoD: 30 May 2025 minus swissALTI3D (has vegetation bias)")):
        a.imshow(hs, cmap="gray", extent=ext, vmin=-0.2, vmax=1.0)
        im = a.imshow(np.where(np.abs(d) > 1.0, d, np.nan), cmap="RdBu", extent=ext,
                      vmin=-CLIM_M, vmax=CLIM_M, alpha=0.85)
        a.contour(np.isfinite(d).astype(float), levels=[0.5], colors="k",
                  linewidths=0.8, extent=ext, origin="upper")
        cs = a.contour(z, levels=np.arange(1400, 4000, 200), colors="k",
                       linewidths=0.25, alpha=0.5, extent=ext, origin="upper")
        a.clabel(cs, cs.levels[::2], fontsize=6, fmt="%d")
        a.plot(C.EVENT_CENTER_LV95[0] / 1e3, C.EVENT_CENTER_LV95[1] / 1e3, "k+", ms=12)
        a.set_title(title, fontsize=10)
        a.set_xlabel("E LV95 [km]"); a.set_ylabel("N LV95 [km]")
        fig.colorbar(im, ax=a, shrink=0.7, label="elevation change [m] (red = loss)")

    lo, l_ev, g_ev = bands(ev, z, res)
    _, l_tot, _ = bands(tot, z, res)
    h = BAND_M * 0.28
    ax[2].barh(lo + BAND_M / 2 + h, -l_ev, h, color="firebrick", label="event loss")
    ax[2].barh(lo + BAND_M / 2 + h, g_ev, h, color="steelblue", label="event gain")
    ax[2].barh(lo + BAND_M / 2 - h, -l_tot, h, color="salmon", label="total loss (vs swissALTI3D)")
    ax[2].axvline(0, color="k", lw=0.6)
    ax[2].set_xlabel("volume per 200 m band [Mm3]"); ax[2].set_ylabel("elevation [m]")
    ax[2].set_title("Volume balance by elevation", fontsize=10)
    ax[2].legend(fontsize=8)

    out = C.ROOT / "docs" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out / "phase1_dod.png", dpi=130)
    print(f"written: {out / 'phase1_dod.png'}\n")

    print("band [m]      event loss  event gain  total loss   [Mm3]")
    for b, a1, a2, a3 in zip(lo, l_ev, g_ev, l_tot):
        print(f"{b:5.0f}-{b + BAND_M:<5.0f}  {a1:10.2f}  {a2:10.2f}  {a3:10.2f}")
    print(f"{'sum':11s}  {l_ev.sum():10.2f}  {g_ev.sum():10.2f}  {l_tot.sum():10.2f}")


if __name__ == "__main__":
    main()
```
