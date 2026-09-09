# Jansky

Reconstruct M87 from public Event Horizon Telescope visibilities, then remove telescopes and reconstruct it again.

[Watch the 65-second demo](demo/jansky.mp4) · [Data diagnostics](demo/diagnostics.png) · [Numerical results](results/)

![Five actual reconstructions](demo/comparison.png)

The six computed images are independent positive-pixel optimizations from the same Gaussian starting image. No ring template, downloaded black-hole image or generated imagery enters the reconstruction. The full-array result recovers a bright crescent with substantial artifacts. This is an educational experiment, not a reproduction of the collaboration's published image or its validation campaign.

## Run

Python 3.12, FFmpeg (including ffprobe), and the DejaVu Sans fonts are required. The renderer expects the Debian/Ubuntu `fonts-dejavu-core` paths under `/usr/share/fonts/truetype/dejavu/`. The checked-in results were produced on Linux with a CPU; reconstruction took about one minute for the six stages with data in this environment.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/fetch_data.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/reconstruct.py
OPENBLAS_NUM_THREADS=1 python scripts/reconstruct.py --stage 0 --holdout
OPENBLAS_NUM_THREADS=1 python scripts/diagnostics.py
python scripts/render_demo.py
python scripts/verify.py
```

`--stage 0` runs just the full array; `--stage 5` runs the final two-telescope fit. Stages 0–5 write raw and 20 μas restored FITS images, numerical arrays and JSON metrics. Stages 6–7 retain one and zero telescopes: they write only explicit `no_reconstruction` metadata because no interferometric data remain. The renderer reads those saved results and produces a 1080p H.264 video, poster and comparison image. The demo uses one linear brightness scale for every stage. Brief scene crossfades are presentation transitions, not intermediate reconstructions.

## Observation and method

The input is the EHT Collaboration's **April 11, 2017 low-band M87 observation**, 227.1 GHz, from [2019-D01-01](https://github.com/eventhorizontelescope/2019-D01-01). The release provides 10-second, frequency-averaged Stokes I data derived from the EHT-HOPS pipeline, with a-priori and network calibration. The UVFITS file is included unchanged; `data/provenance.json` pins the upstream commit and SHA-256 digests. Its 7,447 rows become 694 samples after 120-second coherent averaging and excluding baselines shorter than 0.1 Gλ. The cut focuses this demonstration on compact emission and removes the intra-site baselines.

The solver is [eht-imaging](https://github.com/achael/eht-imaging), called through its Python API with direct Fourier transforms. It optimizes a 48 × 48 positive image over 128 μas. The circular Gaussian prior has 60 μas FWHM and a 0.6 Jy compact-flux target. A 5% amplitude uncertainty floor is propagated into the data errors; closure phases have an additional 2° floor.

The objective combines amplitudes, closure phases and log closure amplitudes with weights 10, 100 and 100. Regularizers are entropy relative to the prior, squared total variation, total flux and image centroid, with weights 1, 1, 100 and 100. Three L-BFGS rounds use at most 250 iterations each; the current solution is blurred by 20 then 10 μas before the later rounds. Every station subset starts again from the Gaussian. The final display is blurred to 20 μas, including the sparse arrays; this common display beam does **not** imply equal resolving power. Some rounds reach the iteration budget, so convergence to a unique or global optimum is not claimed. Detailed optimizer termination messages and iteration counts were not retained for these saved runs; the recorded metrics contain the three round-end misfits and configured iteration budget.

| Removed cumulatively | Telescopes | Averaged visibilities | Closure phases |
|---|---:|---:|---:|
| None | 7 | 694 | 260 |
| IRAM 30 m (PV) | 6 | 496 | 168 |
| + LMT (LM) | 5 | 276 | 56 |
| + ALMA (AA) | 4 | 160 | 48 |
| + APEX (AP) | 3 | 56 | 0 |
| + JCMT (JC) | 2 | 24 | 0 |
| + SMA (SM) | 1 | 0 | 0 |
| + SMT (AZ) | 0 | 0 | 0 |

The three-telescope stage retains SMT, JCMT and SMA. JCMT and SMA share Hawai‘i; after the short-baseline cut, only two sites remain and no closure triangle survives. Removing JCMT leaves SMT–SMA, one baseline with 24 samples. These two sparse stages use amplitudes and the same regularizers, with unavailable closure terms omitted. The two-telescope amplitude χ² is 0.622 versus 1.411 for its Gaussian prior; such a sparse amplitude-only fit is strongly prior-dependent and does not establish image fidelity. Removing SMA and then SMT completes the sequence down to zero telescopes. With one or zero telescopes, the program and video explicitly report no reconstruction; they do not manufacture an image. The removal order is illustrative, not a telescope-importance ranking.

## Evidence

Full-array normalized data misfits are **0.64 for closure phase**, **0.81 for log closure amplitude** and **3.51 for amplitude**. These are eht-imaging's per-data-term χ² conventions, not goodness-of-fit probabilities corrected for 2,304 fitted pixels. Closure quantities and adjacent time samples are correlated. The amplitude mismatch remains a material limitation.

A separate fit reserves every fifth complete time bin before imaging, so all baselines within each held-out time bin stay together. It trains on 555 visibilities and predicts 139 withheld visibilities:

| Held-out data term | Gaussian prior | Reconstruction |
|---|---:|---:|
| Amplitude χ² | 127.57 | 4.90 |
| Closure-phase χ² | 50.41 | 0.93 |
| Log-closure-amplitude χ² | 50.02 | 1.68 |

This checks prediction beyond fitted rows, but neighbouring samples from the same observation are not an independent observing campaign. `demo/diagnostics.png` plots measured and predicted amplitudes and closure phases; machine-readable residuals are in `results/residuals.npz`.

`verify.py` rebuilds the observations from the hash-verified UVFITS and checks exact station-filtered UV rows, FITS/array/restoration agreement, positivity and the common Gaussian prior. It recomputes fitted and held-out data terms from the saved FITS, checks them against JSON metrics, and independently checks improvement over the prior. The required video must exist, have the expected dimensions and duration, and pass a complete FFmpeg decode. It does not prove image fidelity. Lower χ² after removing data does not mean a more accurate image.

## Scope and credits

Only one day and one frequency band are used. There is no station-gain self-calibration, scattering correction, multi-day synthesis, hyperparameter survey, independent imaging algorithm or uncertainty ensemble. The flux target, prior and regularizers influence these underconstrained solutions; the faint structures and off-centre emission should not be interpreted as established astrophysical features. The public collaboration result requires substantially broader calibration and validation.

Primary references: [EHT data release and station table](https://github.com/eventhorizontelescope/2019-D01-01), [M87 Paper III: data processing and calibration](https://doi.org/10.3847/2041-8213/ab0c57), [M87 Paper IV: imaging](https://doi.org/10.3847/2041-8213/ab0e85), and [eht-imaging](https://github.com/achael/eht-imaging). Please credit the EHT Collaboration when reusing the observations.

Original Jansky code and graphics are MIT-licensed. The observation data use ODC-PDDL 1.0; upstream script licensing is described in the preserved `data/LICENSE.txt`, and no upstream scripts are copied. Dependencies retain their own licenses. No endorsement by the EHT Collaboration is implied.
