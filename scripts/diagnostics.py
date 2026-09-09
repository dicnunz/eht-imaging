"""Plot measured and predicted visibilities; --saved uses the included residuals."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from pathlib import Path
import argparse, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]

def measure():
    import ehtim as eh
    o=eh.obsdata.load_uvfits(str(ROOT/'data/SR1_M87_2017_101_lo_hops_netcal_StokesI.uvfits')).avg_coherent(120)
    o.data=o.data[np.hypot(o.data['u'],o.data['v'])>.1e9]
    o.data['sigma']=np.hypot(o.data['sigma'],.05*abs(o.data['vis']))
    im=eh.image.load_fits(str(ROOT/'results/stage_0/reconstruction.fits'))
    model=im.observe_same_nonoise(o,ttype='direct')
    cp=o.c_phases();pred=model.c_phases()
    assert np.array_equal(cp[['time','t1','t2','t3']],pred[['time','t1','t2','t3']])
    res=(cp['cphase']-pred['cphase']+180)%360-180
    sigma=np.hypot(cp['sigmacp'],2)
    np.savez_compressed(ROOT/'results/residuals.npz',observed_amp=abs(o.data['vis']),predicted_amp=abs(model.data['vis']),sigma_amp=o.data['sigma'],observed_cp=cp['cphase'],predicted_cp=pred['cphase'],residual_cp=res,sigma_cp=sigma)
    (ROOT/'results/residual_summary.json').write_text(json.dumps({'closure_phase_wrapped_rms_deg':float(np.sqrt(np.mean(res**2))),'closure_phase_standardized_rms':float(np.sqrt(np.mean((res/sigma)**2))),'note':'2 degree systematic floor; 5 percent amplitude uncertainty propagated to closures; correlated closure samples; no pixel degrees-of-freedom subtraction'},indent=2))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--saved',action='store_true');args=parser.parse_args()
    if not args.saved:measure()
    a=np.load(ROOT/'results/residuals.npz')
    plt.rcParams.update({'font.family':'DejaVu Serif','font.size':13,'axes.spines.top':False,'axes.spines.right':False})
    fig,axs=plt.subplots(1,3,figsize=(15,4.5),layout='constrained')
    axs[0].scatter(a['observed_amp'],a['predicted_amp'],s=7,c='black',alpha=.5)
    axs[0].plot([0,.5],[0,.5],color='.6',lw=1)
    axs[0].set(xlabel='Observed amplitude (Jy)',ylabel='Predicted amplitude (Jy)')
    axs[1].scatter(a['observed_cp'],a['predicted_cp'],s=7,c='black',alpha=.5)
    axs[1].plot([-180,180],[-180,180],color='.6',lw=1)
    axs[1].set(xlabel='Observed closure phase (°)',ylabel='Predicted closure phase (°)')
    axs[2].hist(a['residual_cp']/a['sigma_cp'],bins=35,color='.25')
    axs[2].set(xlabel='Wrapped residual / uncertainty',ylabel='Closure phases')
    fig.savefig(ROOT/'demo/diagnostics.png',dpi=160);plt.close(fig)
if __name__=='__main__':main()
