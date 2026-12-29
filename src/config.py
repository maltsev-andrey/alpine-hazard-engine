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
RESOLUTIONS = (10.0, 5.0)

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
# Selected files of Kang et al. 2026 (Zenodo 21511788), extracted by hand.
REF = ROOT / "data" / "ref" / "blatten_clean"
REF_DEPOSIT = REF / "Data" / "DEM_ortho" / "tiff_files" / "deposit_all_5m.tiff"
REF_SHALTOP = REF / "Simulations" / "Shaltop" / "Voellmy"
REF_THICKNESS_MIN_M = 0.05   # thickness threshold used in their misfit table
