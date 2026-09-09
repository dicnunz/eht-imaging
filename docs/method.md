# Imaging

| Parameter | Value |
|---|---|
| Input | 11 April 2017, 227.1 GHz; EHT-HOPS calibration |
| Averaging | 120 s coherent; baselines below 0.1 Gλ excluded |
| Samples | 7,447 input rows; 694 averaged visibilities |
| Image | 48 × 48 pixels; 128 μas field |
| Prior | Circular Gaussian, 60 μas FWHM; 0.6 Jy compact flux |
| Error floors | 5% amplitude; 2° closure phase |
| Data weights | Amplitude 10; closure phase 100; log closure amplitude 100 |
| Regularization | Entropy 1; squared total variation 1; flux 100; centroid 100 |
| Optimization | Three L-BFGS rounds, ≤250 iterations each; 20 then 10 μas intermediate blur |
| Display | 20 μas restoration; linear scale normalized to the full-array peak |

Each station subset starts from the same prior. Sparse fits omit unavailable closure terms. Some rounds reach the iteration budget; detailed termination logs were not retained. The common restoring beam does not imply equal resolving power.

| Removed cumulatively | Stations | Visibilities | Closure phases |
|---|---:|---:|---:|
| None | 7 | 694 | 260 |
| PV | 6 | 496 | 168 |
| PV, LM | 5 | 276 | 56 |
| PV, LM, AA | 4 | 160 | 48 |
| PV, LM, AA, AP | 3 | 56 | 0 |
| PV, LM, AA, AP, JC | 2 | 24 | 0 |
| PV, LM, AA, AP, JC, SM | 1 | 0 | 0 |
| All | 0 | 0 | 0 |

Stations: AA ALMA; AP APEX; AZ SMT; JC JCMT; LM LMT; PV IRAM 30 m; SM SMA. JCMT and SMA share one site. The short-baseline cut removes their baseline, leaving no closure triangle in the three-station subset. Removal order is illustrative.

## Validation

A separate fit withholds every fifth complete time bin: 555 training and 139 test visibilities.

| Held-out χ² | Gaussian prior | Reconstruction |
|---|---:|---:|
| Amplitude | 127.57 | 4.90 |
| Closure phase | 50.41 | 0.93 |
| Log closure amplitude | 50.02 | 1.68 |

Full-array fitted χ² values are 3.51, 0.64 and 0.81 respectively. These are eht-imaging's per-term conventions, without fitted-pixel degrees-of-freedom corrections. Closure quantities and neighboring samples are correlated. Held-out bins come from the same observation.

`verify.py` checks source hashes, station subsets, FITS/array agreement, restoration, positivity, fitted and held-out predictions, and the movie. [Results](../results/) retain metrics and arrays. Reduced χ² after removing data does not establish improved image fidelity.

## Figures

Panel geometry, scale bars, restoring-beam outlines and captions follow [EHT Paper IV, Figures 14–16](https://arxiv.org/abs/1906.11241). The film uses direct cuts between computed station subsets. Its color scale is normalized intensity, not the paper's brightness-temperature scale. Gray u–v points indicate removed measurements; black points remain.

The [EHT imaging release](https://github.com/eventhorizontelescope/2019-D01-02) supplies the documentation pattern: dataset, method, commands and limitations. Jansky uses the eht-imaging API with the configuration above; it does not reproduce the release's full parameter survey.
