"""Reconstruct real EHT visibilities with reproducible station ablations."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,time
from pathlib import Path
import numpy as np
import ehtim as eh
ROOT=Path(__file__).resolve().parents[1]
FILE='SR1_M87_2017_101_lo_hops_netcal_StokesI.uvfits'

def run(only=None, holdout=False):
    obs=eh.obsdata.load_uvfits(str(ROOT/'data'/FILE))
    raw_count=len(obs.data)
    obs=obs.avg_coherent(120)
    # Compact source: exclude intra-site spacings dominated by extended jet emission.
    obs.data=obs.data[np.hypot(obs.data['u'],obs.data['v'])>0.1e9]
    # Five percent amplitude uncertainty floor, retained for reported diagnostics.
    obs.data['sigma']=np.hypot(obs.data['sigma'],0.05*np.abs(obs.data['vis']))
    order=['PV','LM','AA','AP','JC','SM','AZ']
    stages=[order[:i] for i in range(8)]
    original_stations=sorted(set(obs.data['t1'])|set(obs.data['t2']))
    metadata=[]
    for index,removed in enumerate(stages):
        if only is not None and index!=only:continue
        out=ROOT/'results'/f"{'holdout' if holdout else 'stage'}_{index}";out.mkdir(parents=True,exist_ok=True)
        sub=obs.copy();sub.data=sub.data[~np.isin(sub.data['t1'],removed)&~np.isin(sub.data['t2'],removed)]
        stations=[station for station in original_stations if station not in removed]
        if not len(sub.data):
            meta={'stage':index,'removed':removed,'stations':stations,'visibilities':0,'closure_phases':0,'raw_rows':raw_count,'status':'no_reconstruction','reason':'No interferometric baselines remain; no image can be reconstructed.'}
            (out/'metrics.json').write_text(json.dumps(meta,indent=2));metadata.append(meta)
            print('COMPLETE',meta,flush=True)
            continue
        test=None
        if holdout:
            test=sub.copy();times=np.unique(sub.data['time']);mask=np.isin(sub.data['time'],times[::5])
            test.data=sub.data[mask].copy();sub.data=sub.data[~mask].copy()
        prior=eh.image.make_square(sub,48,128*eh.RADPERUAS).add_gauss(0.6,(60*eh.RADPERUAS,60*eh.RADPERUAS,0,0,0))
        current=prior.copy();start=time.time()
        terms={'amp':10}
        if len(stations)>=3 and len(sub.c_phases()):terms['cphase']=100
        if len(stations)>=4 and len(sub.c_amplitudes(ctype='logcamp')):terms['logcamp']=100
        prior_chisq={k:float(sub.chisq(prior,dtype=k,ttype='direct',systematic_cphase_noise=2)) for k in terms}
        history=[]
        for blur in [None,20,10]:
            if blur:current=current.blur_circ(blur*eh.RADPERUAS)
            imgr=eh.imager.Imager(sub,current,prior_im=prior,flux=0.6,data_term=terms,reg_term={'simple':1,'tv2':1,'flux':100,'cm':100},maxit=250,ttype='direct',stop=1e-7,norm_reg=True,systematic_cphase_noise=2)
            current=imgr.make_image_I(show_updates=False)
            history.append({k:float(sub.chisq(current,dtype=k,ttype='direct',systematic_cphase_noise=2)) for k in terms})
        current.save_fits(str(out/'reconstruction.fits'))
        restored=current.blur_circ(20*eh.RADPERUAS)
        restored.save_fits(str(out/'restored.fits'))
        np.savez_compressed(out/'arrays.npz',image=current.imvec.reshape(48,48),restored=restored.imvec.reshape(48,48),prior=prior.imvec.reshape(48,48),u=sub.data['u'],v=sub.data['v'])
        meta={'stage':index,'removed':removed,'stations':stations,'visibilities':len(sub.data),'closure_phases':len(sub.c_phases()) if len(stations)>=3 else 0,'flux_jy':float(current.total_flux()),'chisq':history[-1],'rounds':history,'seconds':time.time()-start,'raw_rows':raw_count,'prior_chisq':prior_chisq,'field_uas':128,'restoring_beam_uas':20,'data_terms':terms,'max_iterations_per_round':250,'convergence':'fixed iteration budget; not a proof of global convergence'}
        if test is not None:
            meta['heldout_visibilities']=len(test.data)
            meta['heldout_chisq']={k:float(test.chisq(current,dtype=k,ttype='direct',systematic_cphase_noise=2)) for k in terms}
            meta['heldout_prior_chisq']={k:float(test.chisq(prior,dtype=k,ttype='direct',systematic_cphase_noise=2)) for k in terms}
        (out/'metrics.json').write_text(json.dumps(meta,indent=2));metadata.append(meta)
        print('COMPLETE',meta,flush=True)
    return metadata
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',type=int,choices=range(8));p.add_argument('--holdout',action='store_true');a=p.parse_args();run(a.stage,a.holdout)
