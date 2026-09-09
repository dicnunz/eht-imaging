"""Plot measured versus predicted data for the saved full-array solution."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import ehtim as eh
ROOT=Path(__file__).resolve().parents[1]
o=eh.obsdata.load_uvfits(str(ROOT/'data'/'SR1_M87_2017_101_lo_hops_netcal_StokesI.uvfits')).avg_coherent(120)
o.data=o.data[np.hypot(o.data['u'],o.data['v'])>.1e9]
o.data['sigma']=np.hypot(o.data['sigma'],.05*abs(o.data['vis']))
im=eh.image.load_fits(str(ROOT/'results/stage_0/reconstruction.fits'))
model=im.observe_same_nonoise(o,ttype='direct')
cp=o.c_phases();pred=model.c_phases()
assert np.array_equal(cp[['time','t1','t2','t3']],pred[['time','t1','t2','t3']])
res=(cp['cphase']-pred['cphase']+180)%360-180
sigma=np.hypot(cp['sigmacp'],2)
np.savez_compressed(ROOT/'results/residuals.npz',observed_amp=abs(o.data['vis']),predicted_amp=abs(model.data['vis']),sigma_amp=o.data['sigma'],observed_cp=cp['cphase'],predicted_cp=pred['cphase'],residual_cp=res,sigma_cp=sigma)
plt.rcParams.update({'figure.facecolor':'#0a0f19','axes.facecolor':'#0a0f19','text.color':'#edf0f4','axes.labelcolor':'#edf0f4','xtick.color':'#8d9bae','ytick.color':'#8d9bae','axes.edgecolor':'#263243','font.size':12})
fig,axs=plt.subplots(1,3,figsize=(16,5),layout='constrained')
axs[0].scatter(abs(o.data['vis']),abs(model.data['vis']),s=9,color='#ffb56b',alpha=.6);axs[0].plot([0,.5],[0,.5],color='#8d9bae',lw=1);axs[0].set(xlabel='Observed amplitude [Jy]',ylabel='Predicted amplitude [Jy]',title='Amplitude fit')
axs[1].scatter(cp['cphase'],pred['cphase'],s=9,color='#ffb56b',alpha=.6);axs[1].plot([-180,180],[-180,180],color='#8d9bae',lw=1);axs[1].set(xlabel='Observed closure phase [deg]',ylabel='Predicted closure phase [deg]',title='Closure phase fit')
axs[2].hist(res/sigma,bins=35,color='#ffb56b');axs[2].set(xlabel='Wrapped residual / uncertainty',ylabel='Closure phases',title='Residuals with 2° error floor')
fig.suptitle('JANSKY / Full-array data diagnostics',fontsize=19);fig.savefig(ROOT/'demo/diagnostics.png',dpi=160);plt.close(fig)
(ROOT/'results/residual_summary.json').write_text(json.dumps({'closure_phase_wrapped_rms_deg':float(np.sqrt(np.mean(res**2))),'closure_phase_standardized_rms':float(np.sqrt(np.mean((res/sigma)**2))),'note':'2 degree systematic floor; 5 percent amplitude uncertainty propagated to closures; correlated closure samples; no pixel degrees-of-freedom subtraction'},indent=2))
