import subprocess as sp, pathlib as pl, numpy as np
from scipy import signal
from concurrent.futures import ThreadPoolExecutor
base='https://raw.githubusercontent.com/sfzinstruments/virtuosity_drums/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc/Samples/snaremic/snare/'
def work(k):
 a,v=k; f=pl.Path(f'snaremic_snare_{a}_vl{v}.flac')
 if not f.exists(): sp.run(['curl','-fsSL','--max-time','12',base+f.name,'-o',str(f)],check=True)
 x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(f),'-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4')
 # Smoothed 1-ms power onset at 1% of first attack peak. Fixed measurement windows.
 p=np.convolve(x*x,np.ones(24)/24,'same'); j=max(0,np.flatnonzero(p>.01*np.max(p[:6000]))[0]-12); x=x[j:j+2400]
 F=np.fft.rfftfreq(4096,1/24000); mag=abs(np.fft.rfft(x*signal.windows.tukey(len(x),.12),4096))**2
 b=np.array([sum(mag[(F>=i)&(F<j)]) for i,j in zip([80,300,1000,3000],[300,1000,3000,9000])]); b/=sum(b)
 return a,v,round(10*np.log10(sum(x*x)),1),np.round(100*b,1).tolist(),round(np.searchsorted(np.cumsum(x*x),.9*sum(x*x))/24,1)
with ThreadPoolExecutor(max_workers=8) as ex:
 print('type layer energy_dB bands_percent E90_ms')
 for r in ex.map(work,[(a,k) for a in ('center','offcenter') for k in (1,4,8,14,20,28,34,36)]): print(*r)
