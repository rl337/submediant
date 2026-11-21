"""Fixed versus selected render with identical seed and first-50ms energy."""
from pathlib import Path
import json
import numpy as np
from scipy.io.wavfile import write
from cymbal_model import RATE, STRENGTHS, synthesize
home=Path(__file__).resolve().parent
buf=np.zeros(round(27.2*RATE))
cues=[]
for kind,start in [('crash',0.),('ride',13.8)]:
 for policy,t0 in [('fixed',start),('combined',start+6.8)]:
  for k,(name,v) in enumerate(zip(['soft','medium','hard'],STRENGTHS)):
   at=t0+2.1*k
   y=synthesize(kind,v,1971+k,policy=policy,seconds=2.28,attack_match=True)
   idx=round(at*RATE); n=min(len(y),len(buf)-idx)
   buf[idx:idx+n]+=y[:n]
   cues.append(dict(seconds=round(at,2),kind=kind,policy=policy,strength=name))
factor=min(1.,.93/max(np.abs(buf)))
write(home/'Cymbal-dynamics-fixed-vs-fitted.wav',RATE,np.int16(np.clip(buf*factor,-1,1)*32767))
(home/'audition-cues.json').write_text(json.dumps(cues,indent=2))
