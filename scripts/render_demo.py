"""Station-removal plates from saved reconstructions; see EHT Paper IV, Fig. 14."""
from pathlib import Path
import json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import colormaps, font_manager
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'demo'; W,H=1920,1080
METAS=[json.loads((ROOT/'results'/f'stage_{i}'/'metrics.json').read_text()) for i in range(8)]
ARRAYS=[np.load(ROOT/'results'/f'stage_{i}'/'arrays.npz') for i in range(6)]
VMAX=float(ARRAYS[0]['restored'].max())
FONT=font_manager.findfont('DejaVu Serif')

def text(d,xy,s,size=26,fill='black'):
    d.text(xy,s,font=ImageFont.truetype(FONT,size),fill=fill)

def heat(a,size):
    rgb=(colormaps['afmhot'](np.clip(a/VMAX,0,1))[...,:3]*255).astype('uint8')
    return Image.fromarray(rgb).resize((size,size),Image.Resampling.BICUBIC)

def panel(im,index,x,y,size,label):
    im.paste(heat(ARRAYS[index]['restored'],size),(x,y));d=ImageDraw.Draw(im)
    text(d,(x+20,y+16),label,27,'white')
    length=size*20/128
    d.line((x+25,y+size-55,x+25+length,y+size-55),fill='white',width=3)
    text(d,(x+25,y+size-47),'20 μas',21,'white')
    r=size*20/128/2
    cx=x+size-r-22;cy=y+size-r-20
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline='white',width=2)

def scale(im,x,y,width):
    strip=np.repeat(np.linspace(0,VMAX,width)[None,:],14,axis=0)
    rgb=(colormaps['afmhot'](strip/VMAX)[...,:3]*255).astype('uint8')
    im.paste(Image.fromarray(rgb),(x,y));d=ImageDraw.Draw(im)
    d.rectangle((x,y,x+width-1,y+13),outline='black')
    text(d,(x,y+20),'0',20);text(d,(x+width-20,y+20),'1',20)

def uv(im,index,x,y,size):
    d=ImageDraw.Draw(im)
    for v in [-8,-4,0,4,8]:
        q=x+(v+9)/18*size;r=y+(9-v)/18*size
        d.line((q,y,q,y+size),fill='#e2e2e2');d.line((x,r,x+size,r),fill='#e2e2e2')
        text(d,(q-15,y+size+10),str(v),21)
        text(d,(x-38,r-13),str(v),21)
    for a,color in [(ARRAYS[0],'#dddddd'),(ARRAYS[index],'black')]:
        for sign in [-1,1]:
            for u,v in zip(a['u'],a['v']):
                px=x+(sign*u/1e9+9)/18*size;py=y+(9-sign*v/1e9)/18*size
                d.ellipse((px-2,py-2,px+2,py+2),fill=color)
    d.rectangle((x,y,x+size,y+size),outline='black',width=2)
    text(d,(x+size/2-36,y+size+47),'u (Gλ)',25)
    text(d,(x,y-45),'v (Gλ)',25)

def stage(i):
    im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
    text(d,(95,55),'M87 / 11 April 2017 / 227.1 GHz',34)
    m=METAS[i]
    panel(im,0,95,190,540,'Full array')
    if i<6:
        panel(im,i,665,190,540,f"{len(m['stations'])} stations")
        uv(im,i,1330,220,435)
    else:
        d.rectangle((665,190,1205,730),outline='#b0b0b0',width=1)
        text(d,(715,390),'No reconstruction',32)
        text(d,(715,443),'0 visibilities',26)
        text(d,(1330,305),f"{len(m['stations'])} stations",32)
    scale(im,95,750,1110);d=ImageDraw.Draw(im)
    text(d,(390,810),'Intensity / full-array peak',24)
    removed=', '.join(m['removed']) or 'none'
    text(d,(95,880),'Removed: '+removed,29)
    text(d,(95,938),f"{m['visibilities']} visibilities; {m['closure_phases']} closure phases",26)
    text(d,(95,1010),'128 μas field; 20 μas restoring beam; fixed display scale',23)
    return im

def compare():
    im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
    text(d,(95,35),'M87 / cumulative station removal',34)
    for i in range(6):
        x=260+(i%3)*480;y=105+(i//3)*452
        panel(im,i,x,y,380,f"{len(METAS[i]['stations'])} stations")
        text(ImageDraw.Draw(im),(x,y+390),f"{METAS[i]['visibilities']} visibilities",23)
    text(ImageDraw.Draw(im),(95,1010),'20 μas restoring beam; common linear intensity scale',24)
    return im

def main():
    OUT.mkdir(exist_ok=True)
    scenes=[(stage(i),7) for i in range(6)]+[(stage(i),5) for i in [6,7]]+[(compare(),13)]
    stage(0).save(OUT/'poster.png');compare().save(OUT/'comparison.png')
    stage(3).resize((960,540),Image.Resampling.LANCZOS).save(OUT/'stage-preview.png')
    proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
        '-r','24','-i','-','-an','-c:v','libx264','-threads','4','-preset','fast','-crf','19','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(OUT/'jansky.mp4')],stdin=subprocess.PIPE)
    try:
        for im,seconds in scenes:
            data=im.tobytes()
            for _ in range(seconds*24):proc.stdin.write(data)
    finally:proc.stdin.close()
    if proc.wait():raise RuntimeError('FFmpeg failed')
if __name__=='__main__':main()
