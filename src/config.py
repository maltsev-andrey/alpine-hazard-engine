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

# ---------------------------------------------------------------- phase 2c gates
# Benchmark of flow_ref.py against the published SHALTOP runs (Kang et al. 2026),
# same terrain, same release mass, same friction parameters.
# Fixed on 1 Jan 2027, before the first benchmark run. Metrics as defined in the
# Supplementary Information S1 of the paper. A gate that fails stays OPEN in the
# report; the tolerances are not adjusted afterwards.
BENCH_RUNS = ("coulomb_8deg", "voellmy_5deg_xi2500")
BENCH_FOOTPRINT_H_M = 0.05          # a cell belongs to the footprint above this thickness
BENCH_BULK_DENSITY_KG_M3 = 1472.0   # for the force history, as in the paper
BENCH_VOLUME_M3 = 9.35e6
BENCH_FORCE_WINDOW_S = (40.0, 120.0)
BENCH_FORCE_BAND_S = (15.0, 180.0)
# code against code (our run against their run)
TOL_BENCH_FOOTPRINT_IOU = 0.80      # intersection over union of the two footprints, at least
TOL_BENCH_RMSE_RATIO = 0.50         # RMSE(ours, theirs) / RMSE(theirs, observed), at most
TOL_BENCH_FORCE_CC = 0.90           # normalised cross-correlation of the force histories, at least
TOL_BENCH_FORCE_PEAK = 0.15         # relative difference of the peak force magnitude, at most
# code against observation (our metric against their published metric for the same run)
TOL_BENCH_TRIMLINE_REL = 0.10       # relative difference of the trimline ratio, at most
TOL_BENCH_THICKNESS_RMSE_REL = 0.10 # relative difference of the thickness RMSE, at most
# bookkeeping that must hold in every run
TOL_BENCH_VOLUME_BALANCE = 1.0e-10  # |volume + outflow - start| / start
