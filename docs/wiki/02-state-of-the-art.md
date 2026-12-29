# 02 Phase 0: state of the art and project claim

Review date: 29 Dec 2026. Scope: a targeted search, not a systematic literature review. Statements about what a paper did not do are based on abstracts and summaries and must be confirmed against the full text before they are used in public.

## 1. Open GPU runout solvers already exist

| Code | What it is | Reference |
|---|---|---|
| SynxFlow | Open source, pip-installable, multi-GPU CUDA; flood, landslide runout and debris flow solvers | JOSS 2025, doi:10.21105/joss.07586 |
| ORIN-3D | Dan3D-type depth-averaged Lagrangian runout model on GPU (J. Aaron, ETH Zurich) | Computers and Geotechnics 2023, doi:10.1016/j.compgeo.2022.105078 |
| MoSES_2PDF | GPU CUDA two-phase grain-fluid shallow flow tool, GIS compatible | arXiv:2104.06784 |
| GPUFLOW | GPU lava and debris flow model | doi:10.3390/app12094395 |
| r.avaflow | Open source multi-phase mass flow model (CPU), used for the Bondo 2017 back-calculation | NHESS 2020, doi:10.5194/nhess-20-505-2020 |
| RAMMS | SLF standard tool, Voellmy rheology, licensed | Christen et al. 2010 |

Consequence: "an open GPU avalanche solver" is not a contribution by itself.

## 2. Bayesian calibration of runout models is established

| Work | What it did |
|---|---|
| Zhao and Kowalski 2022, Landslides, doi:10.1007/s10346-022-01857-z | Bayesian inference with Gaussian process emulation and active learning for Voellmy parameters; reduces runs from thousands to a few hundred. Case study on Bondo 2017 with synthetic observed data. |
| Zhao et al. 2021, Landslides, doi:10.1007/s10346-021-01690-w | Emulator-based global sensitivity analysis with r.avaflow, Bondo 2017 topography. |
| Deng and Aaron, EGU25-8845 | Bayesian posterior analysis of ORIN-3D for frictional, Voellmy and combined rheologies on 22 historical rock avalanches, over 450,000 model runs. |
| Neural emulation of geohazard runout, arXiv:2512.16221 | Neural surrogate for runout models. |

Consequence: "GPU ensemble plus Bayesian posterior" has been done, including by a group at ETH Zurich. The emulator route exists because direct sampling was considered too expensive.

## 3. Blatten 2025 has been modelled several times

| Work | Content |
|---|---|
| Kang et al. 2026, Communications Earth and Environment, doi:10.1038/s43247-026-03983-1 | Reconstruction from seismic, geomorphological and geotechnical data. Two runout models (SHALTOP depth-averaged, MPM 3D). Only strongly reduced friction reproduces force history and deposit. Open dataset, Zenodo 21511788. |
| ETH Zurich and SLF 3D model, ETH News July 2025 | 3D simulation tool applied to Brienz and Blatten. |
| Yan et al. 2025, Landslides, doi:10.1007/s10346-025-02656-y | Event description. |
| "A domino-style rock-ice avalanche at Blatten" (2026) | Remote sensing, seismic analysis and numerical simulation. |
| EGU26-19777 | Hazard cascade reconstruction: about 4 Mm3 of rock loaded onto the glacier, more than 9 Mm3 in total, rock to ice about 3:1. |
| EGU26-6599 | Geological anatomy; deposit up to 32 m thick on the village. |
| arXiv:2605.28525 | Sparse MPM framework, Blatten as demonstration case. |

Consequence: neither the event nor its friction finding is new.

## 4. What remains open (to be confirmed against full texts)

1. **Posterior and model discrimination on Blatten.** Confirmed from the published dataset, not only from the abstract: the rheological analysis is a deterministic sensitivity table of 49 runs, scored by a weighted z-score of trimline ratio, deposit RMSE and force correlation. Its two best rows are a mu(I) run (score 1.299) and a constant Voellmy run at 5 degrees (1.290). "Frictional weakening" there means an effective friction far below normal rock values, not that a weakening law beats a constant one. Open: the posterior of the effective friction, and whether the two data types can discriminate between laws at all.
2. **Direct sampling instead of emulation.** With batched GPU runs, the posterior can be sampled from the solver itself. Comparing that against a Gaussian process emulator measures the emulator error on a real event.
3. **Transfer test with real observations.** The Bondo 2017 Bayesian case study used synthetic observations. Open post-event surface models of Bondo exist (flights of 25 Aug, 30 Aug, 5 Sep 2017). A Blatten-calibrated posterior predicting Bondo is a real out-of-sample test.
4. **End-to-end reproducibility from open data.** Phase 1 already recovers the release volume (9.0 Mm3 against 9.3 Mm3 published) from public swisstopo data with no manual steps.

## 5. Adopted claim (29 Dec 2026)

> An open, fully reproducible GPU pipeline that (a) samples the Bayesian posterior of friction parameters for the Blatten 2025 avalanche directly from the solver, (b) quantifies whether deposit and seismic force data can discriminate between friction laws, and (c) checks transferability on Bondo 2017 with real observations.

What is not claimed: a new solver class, a new calibration method, or the first Blatten simulation.

## 6. Facts from the literature useful for phase 2

- Rock to ice ratio about 3:1; about 4 Mm3 of rock had loaded the glacier before the collapse. This matches the phase 1 finding that the 19 May flight already sees a loaded glacier.
- Deposit thickness up to 32 m on the village; the published raster gives 34.2 m and 9.33 Mm3. Measured against bare earth inside that footprint we obtain 9.32 Mm3.
- Best-fit effective friction angles in Kang et al. are very low; these are bulk model parameters.
