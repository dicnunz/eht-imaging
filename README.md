# EHT Imaging

How does the image of M87 change when a telescope drops out? This experiment starts with 694 averaged measurements from seven stations and refits the image after each removal.

[Compare the reconstructions and Fourier coverage](https://dicnunz.github.io/demos/eht-imaging/)

[Video](demo/jansky.mp4) · [Diagnostics](demo/diagnostics.png) · [Method](docs/method.md)

[![M87 station-removal reconstructions](demo/comparison.png)](demo/jansky.mp4)

## Inspect locally

Open [web/index.html](web/index.html) directly in a browser. Move the slider to see which spatial frequencies disappear. The six images share one intensity scale, so a fainter fit stays faint. With fewer than two stations, no measurements remain.

The viewer works offline. Its data check requires Python with NumPy and Node.js. To verify the pixels, Fourier coordinates, metrics and controls, run

```sh
python3 scripts/verify_web.py
node tests/web_controls.cjs
```

The viewer uses saved results. To rebuild its data from the pinned arrays, run `python3 scripts/verify_web.py --write`.

## Reconstruct M87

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

This single-day experiment omits station-gain self-calibration and uncertainty ensembles. The common Gaussian prior and regularizers strongly constrain sparse-array results. Full-array amplitude χ² is 3.51 and the image retains artifacts. The EHT collaboration's reconstruction and validation are described in [Paper IV](https://doi.org/10.3847/2041-8213/ab0e85).

The original code is [MIT licensed](LICENSE). The observation data use [ODC-PDDL 1.0](data/LICENSE.txt).
