"""Independently verify saved predictions against pinned observations and decode demo."""

if not __debug__:
    raise SystemExit("Verification requires assertions. Run Python without -O, -OO or PYTHONOPTIMIZE.")

import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
from pathlib import Path
import json
import subprocess
import numpy as np
import ehtim as eh
from fetch_data import main as check_hashes

ROOT = Path(__file__).resolve().parents[1]
ORDER = ['PV', 'LM', 'AA', 'AP', 'JC', 'SM', 'AZ']
REMOVALS = [ORDER[:i] for i in range(8)]


def check_metrics(obs, image, terms, recorded):
    """Evaluate the saved FITS, never treat its JSON summary as evidence."""
    actual = {term: float(obs.chisq(image, dtype=term, ttype='direct',
                                  systematic_cphase_noise=2)) for term in terms}
    assert set(recorded) == set(actual), 'Unexpected data terms'
    for term, value in actual.items():
        np.testing.assert_allclose(value, recorded[term], rtol=1e-7, atol=1e-9,
                                   err_msg=f'{term} saved prediction disagrees with metadata')
    return actual


def check_result(path, obs, index, raw_rows, heldout=None):
    meta = json.loads((path / 'metrics.json').read_text())
    stations = sorted(set(obs.data['t1']) | set(obs.data['t2']))
    terms = {'amp': 10}
    if len(stations) >= 3 and len(obs.c_phases()):
        terms['cphase'] = 100
    if len(stations) >= 4 and len(obs.c_amplitudes(ctype='logcamp')):
        terms['logcamp'] = 100
    assert meta['stage'] == index and meta['removed'] == REMOVALS[index]
    assert meta['stations'] == stations and not set(stations) & set(REMOVALS[index])
    assert meta['visibilities'] == len(obs.data) and meta['raw_rows'] == raw_rows
    assert meta['closure_phases'] == (len(obs.c_phases()) if len(stations) >= 3 else 0) and meta['data_terms'] == terms
    assert meta['field_uas'] == 128 and meta['restoring_beam_uas'] == 20
    image = eh.image.load_fits(str(path / 'reconstruction.fits'))
    prior = eh.image.make_square(obs, 48, 128 * eh.RADPERUAS).add_gauss(
        0.6, (60 * eh.RADPERUAS, 60 * eh.RADPERUAS, 0, 0, 0))
    assert image.xdim == image.ydim == 48
    np.testing.assert_allclose(image.psize, prior.psize, rtol=1e-12, atol=0)
    np.testing.assert_allclose([image.ra, image.dec, image.rf],
                               [prior.ra, prior.dec, prior.rf], rtol=1e-12, atol=1e-12)
    assert np.isfinite(image.imvec).all() and (image.imvec >= 0).all()
    np.testing.assert_allclose(image.total_flux(), meta['flux_jy'], rtol=1e-10)
    restored = image.blur_circ(20 * eh.RADPERUAS)
    saved_restored = eh.image.load_fits(str(path / 'restored.fits'))
    np.testing.assert_allclose(saved_restored.imvec, restored.imvec, rtol=1e-10, atol=1e-15)
    with np.load(path / 'arrays.npz') as arrays:
        for key, expected in [('image', image.imvec), ('restored', restored.imvec),
                              ('prior', prior.imvec)]:
            assert arrays[key].shape == (48, 48)
            np.testing.assert_allclose(arrays[key].ravel(), expected, rtol=1e-10, atol=1e-15)
        # Exact row order and coordinates are rebuilt from the original station-filtered data.
        np.testing.assert_array_equal(arrays['u'], obs.data['u'])
        np.testing.assert_array_equal(arrays['v'], obs.data['v'])
    fit = check_metrics(obs, image, terms, meta['chisq'])
    baseline = check_metrics(obs, prior, terms, meta['prior_chisq'])
    assert sum(terms[k] * fit[k] for k in terms) < sum(terms[k] * baseline[k] for k in terms)
    if heldout is not None:
        assert meta['heldout_visibilities'] == len(heldout.data) == 139
        assert len(obs.data) == 555
        assert not set(obs.data['time']) & set(heldout.data['time'])
        fit = check_metrics(heldout, image, terms, meta['heldout_chisq'])
        baseline = check_metrics(heldout, prior, terms, meta['heldout_prior_chisq'])
        assert all(fit[k] < baseline[k] for k in terms)
    print(f'Verified source-to-FITS predictions: {path.name}', flush=True)


def check_video(video):
    assert video.is_file(), f'Required demo missing: {video}'
    metadata = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)]))
    streams = [s for s in metadata['streams'] if s['codec_type'] == 'video']
    assert len(streams) == 1
    assert streams[0]['width'] == 1920 and streams[0]['height'] == 1080
    assert abs(float(metadata['format']['duration']) - 65) < .1
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(video),
                    '-f', 'null', '-'], check=True)


def main():
    check_hashes()
    source = eh.obsdata.load_uvfits(str(ROOT / 'data' / 'SR1_M87_2017_101_lo_hops_netcal_StokesI.uvfits'))
    raw_rows = len(source.data)
    obs = source.avg_coherent(120)
    obs.data = obs.data[np.hypot(obs.data['u'], obs.data['v']) > .1e9]
    obs.data['sigma'] = np.hypot(obs.data['sigma'], .05 * np.abs(obs.data['vis']))
    previous = None
    for index, removed in enumerate(REMOVALS):
        sub = obs.copy()
        mask = ~np.isin(obs.data['t1'], removed) & ~np.isin(obs.data['t2'], removed)
        rows = set(np.flatnonzero(mask))
        if previous is not None:
            assert rows <= previous
            if previous:
                assert rows < previous
        previous = rows
        sub.data = obs.data[mask].copy()
        path = ROOT / 'results' / f'stage_{index}'
        if len(sub.data):
            check_result(path, sub, index, raw_rows)
        else:
            meta = json.loads((path / 'metrics.json').read_text())
            assert meta['stage'] == index and meta['removed'] == removed
            assert meta['stations'] == sorted(set(ORDER) - set(removed))
            assert meta['visibilities'] == meta['closure_phases'] == 0
            assert meta['status'] == 'no_reconstruction' and meta['raw_rows'] == raw_rows
            assert {p.name for p in path.iterdir()} == {'metrics.json'}, 'No-data stages must not supply an image'
            print(f'Verified no reconstruction for {len(meta["stations"])} remaining telescopes')
    train, test = obs.copy(), obs.copy()
    mask = np.isin(obs.data['time'], np.unique(obs.data['time'])[::5])
    train.data, test.data = obs.data[~mask].copy(), obs.data[mask].copy()
    check_result(ROOT / 'results' / 'holdout_0', train, 0, raw_rows, heldout=test)
    check_video(ROOT / 'demo' / 'jansky.mp4')
    print('PASS: source hashes, exact station subsets, FITS/array/restoration agreement, '
          'recomputed fitted and held-out predictions, required video metadata and full decode')


if __name__ == '__main__':
    main()
