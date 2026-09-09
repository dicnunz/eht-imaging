"""Check provenance, ablation integrity, fit improvement and deliverable format."""
from pathlib import Path
import json,subprocess
import numpy as np
from astropy.io import fits
from fetch_data import main as check_hashes
ROOT=Path(__file__).resolve().parents[1]
def main():
    check_hashes();previous=None;prior=None
    for i in range(5):
        p=ROOT/'results'/f'stage_{i}';m=json.loads((p/'metrics.json').read_text());a=np.load(p/'arrays.npz')
        assert a['image'].shape==(48,48)
        assert np.isfinite(a['image']).all() and (a['image']>=0).all()
        assert np.isclose(a['image'].sum(),m['flux_jy'])
        assert np.allclose(fits.getdata(p/'reconstruction.fits').squeeze(),a['image'][::-1]) or np.allclose(fits.getdata(p/'reconstruction.fits').squeeze(),a['image'])
        assert not set(m['stations'])&set(m['removed'])
        assert len(a['u'])==m['visibilities']
        coords=set(zip(a['u'],a['v']))
        if previous is not None:assert coords<previous
        previous=coords
        if prior is not None:assert np.array_equal(a['prior'],prior)
        prior=a['prior']
        assert sum(m['data_terms'][k]*v for k,v in m['chisq'].items()) < sum(m['data_terms'][k]*v for k,v in m['prior_chisq'].items()),i
    h=json.loads((ROOT/'results'/'holdout_0'/'metrics.json').read_text())
    assert h['heldout_visibilities']==139 and h['visibilities']==555
    for term in h['heldout_chisq']:assert h['heldout_chisq'][term]<h['heldout_prior_chisq'][term]
    video=ROOT/'demo'/'jansky.mp4'
    if video.exists():
        v=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]))
        assert v['streams'][0]['width']==1920 and v['streams'][0]['height']==1080
        assert abs(float(v['format']['duration'])-49)<.1
    print('PASS: hashes, nonnegative finite FITS images, common prior, strict baseline subsets, fit improvements, held-out predictions, video metadata')
if __name__=='__main__':main()
