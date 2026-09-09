"""Render a 1080p documentary demo from saved numerical reconstructions."""
from pathlib import Path
import json,subprocess,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from matplotlib import colormaps
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'demo';OUT.mkdir(exist_ok=True)
W,H=1920,1080
BG='#0a0f19';FG='#edf0f4';MUTED='#8d9bae';ACC='#ffb56b';LINE='#263243'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,bold=False):return ImageFont.truetype(BOLD if bold else FONT,n)
def text(d,xy,s,n=24,fill=FG,bold=False):d.text(xy,s,font=font(n,bold),fill=fill)
def base(chapter):
    im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
    text(d,(70,35),'J A N S K Y',27,bold=True);text(d,(1370,40),'EHT  /  M87  /  11 APR 2017',19,MUTED)
    d.line((70,95,1850,95),fill=LINE,width=2)
    text(d,(70,1017),chapter,18,MUTED);text(d,(1390,1017),'REAL VISIBILITIES. COMPUTED IMAGES.',16,MUTED)
    return im

def heat(arr,size):
    # Same linear brightness range in every stage, established by the full array.
    rgb=(colormaps['afmhot'](np.clip(arr/VMAX,0,1))[...,:3]*255).astype('uint8')
    return Image.fromarray(rgb).resize((size,size),Image.Resampling.BICUBIC)

metas=[json.loads((ROOT/'results'/f'stage_{i}'/'metrics.json').read_text()) for i in range(8)]
arrays=[np.load(ROOT/'results'/f'stage_{i}'/'arrays.npz') for i in range(6)]
VMAX=float(arrays[0]['restored'].max())
NAMES={'AA':'ALMA / Chile','AP':'APEX / Chile','AZ':'SMT / Arizona','JC':'JCMT / Hawai‘i','LM':'LMT / Mexico','PV':'IRAM 30 m / Spain','SM':'SMA / Hawai‘i'}

def uvplot(im,idx,box):
    x,y,size=box;d=ImageDraw.Draw(im);c=(x+size/2,y+size/2)
    for r in [0.25,0.5]:
        rad=size*r;d.ellipse((c[0]-rad,c[1]-rad,c[0]+rad,c[1]+rad),outline=LINE,width=1)
    d.line((x,c[1],x+size,c[1]),fill=LINE);d.line((c[0],y,c[0],y+size),fill=LINE)
    for aa,fill,rad in [(arrays[0],'#293140',2),(arrays[idx],ACC,2)]:
        for sign in [-1,1]:
            for u,v in zip(aa['u'],aa['v']):
                px=c[0]+sign*u/9e9*size/2;py=c[1]-sign*v/9e9*size/2
                d.ellipse((px-rad,py-rad,px+rad,py+rad),fill=fill)
    text(d,(x,y+size+12),'u–v coverage  /  ±9 Gλ',18,MUTED)

def stage(i):
    m=metas[i];im=base(f'02  /  REMOVE TELESCOPES  /  {i+1:02d} OF 08');d=ImageDraw.Draw(im)
    title='The complete array' if i==0 else f"Without {' + '.join(m['removed'])}"
    text(d,(70,120),title,52,bold=True)
    text(d,(74,193),'Amplitude-only fit: no closure phase information' if i>=4 else 'Independent reconstruction from the same Gaussian start',23,MUTED)
    im.paste(heat(arrays[i]['restored'],660),(70,270));d=ImageDraw.Draw(im)
    d.rectangle((70,270,730,930),outline=LINE,width=2)
    text(d,(90,282),'M87*',22,bold=True);text(d,(90,886),'128 μas field  ·  20 μas beam',20,FG)
    d.line((574,870,677,870),fill=FG,width=4);text(d,(573,883),'20 μas',17)
    text(d,(790,275),'SPATIAL FREQUENCIES',19,MUTED,bold=True);uvplot(im,i,(790,325,390));d=ImageDraw.Draw(im)
    text(d,(1270,275),'TELESCOPES',19,MUTED,bold=True)
    for j,(code,name) in enumerate(NAMES.items()):
        active=code in m['stations'];fill=FG if active else '#4f5a69'
        d.ellipse((1270,327+j*49,1281,338+j*49),fill=ACC if active else LINE)
        text(d,(1300,317+j*49),name,24,fill)
        if not active:d.line((1300,335+j*49,1760,335+j*49),fill='#4f5a69',width=1)
    for x,value,label in [(790,str(len(m['stations'])),'telescopes'),(1120,str(m['visibilities']),'visibility samples'),(1500,str(m['closure_phases']),'closure phases')]:
        text(d,(x,808),value,67,ACC,bold=True);text(d,(x,895),label,20,MUTED)
    return im

def intro():
    im=base('01  /  FROM RADIO WAVES TO AN IMAGE');im.paste(heat(arrays[0]['restored'],770),(1080,165));d=ImageDraw.Draw(im)
    text(d,(70,205),'A black hole.',86,bold=True);text(d,(70,309),'Fewer telescopes.',76,bold=True)
    text(d,(75,464),'What survives when the array disappears?',31,ACC)
    for j,s in enumerate(['One public EHT observation.','Seven removals. Six computed images.','Every bright pixel comes from optimization.']):text(d,(75,570+j*48),s,27,MUTED)
    text(d,(75,829),'M87  /  227.1 GHz',23,bold=True)
    text(d,(75,873),'An educational reconstruction, not the collaboration image.',23,MUTED)
    return im

def compare():
    im=base('03  /  THE SAME DATA PIPELINE. LESS INFORMATION.');d=ImageDraw.Draw(im)
    text(d,(70,135),'Information is the instrument.',58,bold=True)
    text(d,(74,220),'Fixed prior, field, optimization budget and display scale across the first five reconstructions.',24,MUTED)
    for i in range(5):
        x=70+i*360;im.paste(heat(arrays[i]['restored'],330),(x,340));d=ImageDraw.Draw(im)
        text(d,(x,285),f"{len(metas[i]['stations'])} TELESCOPES",23,ACC,bold=True)
        text(d,(x,695),f"{metas[i]['visibilities']} visibilities",22)
        text(d,(x,740),f"{metas[i]['closure_phases']} closure phases",20,MUTED)
    text(d,(74,865),'A plausible image can still fit sparse data. Fit quality alone does not establish fidelity.',27,FG)
    text(d,(74,923),'Independent solutions  ·  Identical Gaussian prior  ·  Common linear brightness scale',22,MUTED)
    return im

def closing():
    im=base('04  /  REPRODUCIBLE BY DESIGN');d=ImageDraw.Draw(im)
    text(d,(70,160),'Real data. Visible assumptions.',62,bold=True)
    lines=[('SOURCE','EHT 2019-D01-01 / April 11, 2017 / low-band UVFITS'),('METHOD','Positive-pixel regularized imaging with eht-imaging'),('EVIDENCE',f"Full-array χ²: amplitude {metas[0]['chisq']['amp']:.2f}  /  closure phase {metas[0]['chisq']['cphase']:.2f}  /  log closure amplitude {metas[0]['chisq']['logcamp']:.2f}"),('LIMITS','One day, one band; fixed prior; calibration and image artifacts remain.'),('REPRODUCE','python scripts/fetch_data.py  →  reconstruct.py  →  render_demo.py')]
    for j,(label,value) in enumerate(lines):
        y=310+j*120;text(d,(75,y),label,19,ACC,bold=True);text(d,(75,y+38),value,28)
    return im

def no_data(i):
    m=metas[i];im=base(f'02  /  REMOVE TELESCOPES  /  {i+1:02d} OF 08');d=ImageDraw.Draw(im)
    count=len(m['stations'])
    text(d,(70,150),f'{count} telescope' + (' remains' if count==1 else 's remain'),68,bold=True)
    text(d,(74,265),'No interferometric measurements remain.',38,ACC)
    d.line((74,355,1840,355),fill=LINE,width=2)
    text(d,(74,430),'No reconstruction available',64,bold=True)
    text(d,(74,545),'A prior by itself would not be an image recovered from data.',30,MUTED)
    text(d,(74,610),'No image was computed or substituted for this stage.',30,MUTED)
    text(d,(74,770),'Remaining: '+(', '.join(NAMES[s] for s in m['stations']) or 'none'),28)
    text(d,(74,845),'0 visibility samples  /  0 closure phases',27,ACC)
    return im

def main():
    scenes=[(intro(),5)]+[(stage(i),6) for i in range(6)]+[(no_data(i),5) for i in [6,7]]+[(compare(),7),(closing(),7)]
    compare().save(OUT/'comparison.png');intro().save(OUT/'poster.png')
    fps=24;cmd=['ffmpeg','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'jansky.mp4')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
    total=sum(s for _,s in scenes)*fps;frame=0
    try:
        previous=None
        for scene,seconds in scenes:
            for j in range(seconds*fps):
                # Crossfades are presentation transitions, never scientific intermediate images.
                im=Image.blend(previous,scene,(j+1)/12) if previous is not None and j<12 else scene.copy()
                d=ImageDraw.Draw(im);d.rectangle((70,980,70+1780*(frame+1)/total,983),fill=ACC)
                proc.stdin.write(im.tobytes());frame+=1
            previous=scene
    finally:proc.stdin.close()
    if proc.wait():raise RuntimeError('ffmpeg failed')
    print(OUT/'jansky.mp4')
if __name__=='__main__':main()
