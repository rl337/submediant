import sys,json,re,pathlib,subprocess as sp,concurrent.futures as cf
import numpy as np
from scipy import signal
j=json.load(open('big-rusty-tree.json'))
base=f"https://raw.githubusercontent.com/sfzinstruments/karoryfer.big-rusty-drums/{j['sha']}/"
def raw(p):
 q=pathlib.Path(p).name
 if not pathlib.Path(q).exists(): sp.run(['curl','-fsSL','--max-time','12',base+p,'-o',q],check=True)
 x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',q,'-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4').astype(float)
 e=np.convolve(x*x,np.ones(24)/24,'same'); a=max(0,np.flatnonzero(e>.005*max(e))[0]-12)
 x=np.pad(x[a:],(0,max(0,12000-(len(x)-a))))[:12000]
 w=x[480:6000]; F=np.fft.rfftfreq(16384,1/24000); Z=abs(np.fft.rfft(w*np.hanning(len(w)),16384))
 f=F[(F>34)&(F<225)][np.argmax(Z[(F>34)&(F<225)])]
 return q,f,x
data={}
for k in (14,15,18,22):
 files=[q for t in j['tree'] if (q:=t['path']).startswith(f'Samples/tom_{k}/center/cl/') and re.search(r'vl\d+_rr[12]\.flac$',q)]
 layers=sorted(set(int(re.search('vl(\d+)_',p)[1]) for p in files))
 mid=layers[len(layers)//2]; data[k]=[p for p in files if f'vl{mid}_rr' in p]
with cf.ThreadPoolExecutor(max_workers=8) as ex:
 ret={k:list(ex.map(raw,v)) for k,v in data.items()}
from scipy.io import wavfile
out=np.zeros(4*24000)
for i,(k,rr) in enumerate(ret.items()):
 print(k,[(x[0],round(x[1],1)) for x in rr]); a=rr[0][2].copy();a[-1200:]*=np.linspace(1,0,1200);out[i*24000:i*24000+len(a)]=a*.68/max(abs(a))
wavfile.write('Big-Rusty-tom-sizes.wav',24000,np.rint(32767*out).astype(np.int16))
