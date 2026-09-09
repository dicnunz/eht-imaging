# EHT Imaging

[Explore recorded results](https://dicnunz.github.io/demos/eht-imaging/).
[Browser inspection source](web/index.html). Open `web/index.html` locally to explore the recorded results; no server or install is needed. Validate the bundle with `python3 scripts/verify_web.py` and `node tests/web_controls.cjs`.

M87 reconstruction from EHT visibilities, repeated after cumulative station removal.

[Video](demo/jansky.mp4) · [Diagnostics](demo/diagnostics.png) · [Method](docs/method.md)

[![M87 station-removal reconstructions](demo/comparison.png)](demo/jansky.mp4)

## Run

Python 3.12 and FFmpeg. The included results were computed on Linux.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python scripts/fetch_data.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/reconstruct.py
OPENBLAS_NUM_THREADS=1 python scripts/reconstruct.py --stage 0 --holdout
python scripts/diagnostics.py
python scripts/render_demo.py
python scripts/verify.py
```

To render the included results, run `python scripts/render_demo.py` after installing dependencies.

## Data

[EHT 2019-D01-01](https://github.com/eventhorizontelescope/2019-D01-01): M87, 11 April 2017, low band, Stokes I. [Checksums](data/provenance.json) identify the included UVFITS file.

Six positive-pixel fits use a common Gaussian prior and display scale. One- and zero-station subsets contain no interferometric measurements and produce no image.

This single-day experiment omits station-gain self-calibration and uncertainty ensembles. The prior and regularizers strongly constrain sparse-array results. Full-array amplitude χ² is 3.51; the image retains artifacts. The EHT collaboration's reconstruction and validation are described in [Paper IV](https://doi.org/10.3847/2041-8213/ab0e85).

Original code: [MIT](LICENSE). Observation data: ODC-PDDL 1.0; see [upstream terms](data/LICENSE.txt).
