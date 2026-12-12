"""Build or check the offline M87 figures against the published station subsets."""

if not __debug__:
    raise SystemExit("Verification requires assertions. Run Python without -O, -OO or PYTHONOPTIMIZE.")

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def station_series():
    stages = []
    previous = None
    for i in range(8):
        folder = ROOT / "results" / f"stage_{i}"
        metrics = json.loads((folder / "metrics.json").read_text())
        assert metrics["stage"] == i
        assert len(metrics["stations"]) == 7 - i
        assert len(metrics["removed"]) == i
        if stages:
            assert metrics["removed"][:-1] == stages[-1]["removed"]
            assert set(metrics["stations"]) == set(stages[-1]["stations"]) - {metrics["removed"][-1]}

        stage = {k: metrics[k] for k in ("stations", "removed", "closure_phases")}
        if i < 6:
            assert metrics["field_uas"] == 128 and metrics["restoring_beam_uas"] == 20
            with np.load(folder / "arrays.npz") as data:
                image = data["restored"]
                assert image.shape == (48, 48)
                assert np.isfinite(image).all() and image.min() >= 0
                uv = np.column_stack((data["u"], data["v"]))
                assert uv.shape == (metrics["visibilities"], 2)
                assert np.max(np.abs(uv)) < 9e9  # Fixed plot bounds, in wavelengths.
                samples = set(map(tuple, uv))
                assert previous is None or samples < previous
                previous = samples
                stage.update(pixels=image.ravel().tolist(), uv=uv.tolist(), amp=metrics["chisq"]["amp"])
        else:
            assert metrics["status"] == "no_reconstruction"
            assert metrics["visibilities"] == metrics["closure_phases"] == 0
            stage.update(pixels=None, uv=[], amp=None)
        stages.append(stage)
    return stages


def check(write):
    for entry in json.loads((WEB / "sources.json").read_text())["sources"]:
        assert hashlib.sha256((ROOT / entry["source"]).read_bytes()).hexdigest() == entry["sha256"], entry

    stages = station_series()
    bundle = WEB / "data.js"
    if write:
        encoded = json.dumps(stages, separators=(",", ":"), allow_nan=False)
        bundle.write_text(f"window.STAGES={encoded};\n")
    raw = bundle.read_text()
    assert raw.startswith("window.STAGES=") and raw.endswith(";\n")
    assert json.loads(raw.removeprefix("window.STAGES=").removesuffix(";\n")) == stages

    for url in re.findall(r'(?:src|href)="([^"]+)"', (WEB / "index.html").read_text()):
        if not url.startswith(("https:", "#")):
            assert (WEB / url).is_file(), url
    for script in ["data.js", "app.js"]:
        subprocess.run(["node", "--check", WEB / script], check=True)
    print("Verified all eight station subsets, six restored maps, u,v samples and source digests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate web/data.js from the pinned results.")
    check(parser.parse_args().write)
