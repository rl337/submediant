from pathlib import Path
from hashlib import sha256
import json, subprocess, ast
import numpy as np
import xml.etree.ElementTree as et
import scipy.linalg as la
base=Path('build/luthier2/duct17')
def read(name,digest):
 raw=(base/name).read_bytes()
 assert sha256(raw).hexdigest()==digest
 return raw.decode()
src=read('tmm_simulation.py','ad6b85e8170c52de2e5e5c9c9cd69aaca70c857081b2cbc7e32a790725c6fc10')
ctx=dict(np=np,C_SOUND=343.,RHO=1.2,CONE_R1=.002,CONE_R2=.020,CYL_RADIUS=.008,N_X=16)
for func in ast.parse(src).body:
 if isinstance(func,ast.FunctionDef) and (118<=func.lineno<=280 or func.name=='internal_field'):
  exec(ast.get_source_segment(src,func),ctx)
fields=[]
for length in [2.5,1.75]:
 ctx.update(L_TOTAL=length,CONE_X1=length/9,CONE_X2=length*10/9)
 for kind in ['cyl','cone']:
  for hz in [91,233,401]:
   xs,p,q=ctx['internal_field'](ctx['build_'+kind+'_segments'](16),hz,16)
   fields.append([length,kind,hz,p.real.tolist(),p.imag.tolist(),q.real.tolist(),q.imag.tolist()])
xml=et.fromstring(read('ModernFlute.xml','0abca6dd91145c7c2b37707dfdf4e7e9db8e42e027fa85ee396a53a363fa5496'))
tubes=[]
for part in xml.find('downstream'):
 if part.tag=='hole':
  tubes.append([float(part.findtext('length')),float(part.findtext('radius'))])
  break
 tubes.append([float(part.findtext('length')),(float(part.findtext('radius1'))+float(part.findtext('radius2')))/2])
def peaks(parts):
 # Lumped mass P1 elements. Natural inlet, zero end pressure.
 h=np.repeat(np.array(parts)[:,0]/1000/128,128)
 area=np.repeat(np.pi*(np.array(parts)[:,1]/1000)**2,128)
 g=area/h
 w=area*h/2
 diag=g+np.r_[0,g[:-1]]
 mass=w+np.r_[0,w[:-1]]
 return (343/(2*np.pi)*np.sqrt(la.eigh_tridiagonal(diag/mass,-g[:-1]/np.sqrt(mass[1:]*mass[:-1]),select='i',select_range=(0,3),eigvals_only=True))).tolist()
header=read('Instrument.h','fbcbed4dc4e4aa906be78ed0d4876fa51d318bd42f554958e480b57e00a25471')
body=read('Instrument.cpp','aed3c6bc551c936b02ba661c3586de0be3ed0a3f98868871c7bf34ea80e3b9f2')
code="""
#include <bits/stdc++.h>
struct BambooHall{using Stereo=std::array<float,2>;void prepare(double){} Stereo tick(float f){return {f,f};}};
namespace juce{template<class T>struct SmoothedValue{
T v;void reset(double,double){}void setCurrentAndTargetValue(T x){v=x;}void setTargetValue(T x){v=x;}
T getNextValue(){return v;} T getCurrentValue()const{return v;} T getTargetValue()const{return v;}};}
double probe;
"""+'\n'.join(header.splitlines()[3:])+'\n'+body.replace('#include "Instrument.h"','').replace('trackTuning (dc,w);','probe=dc;trackTuning (dc,w);')+"""
int main(){
 for(float b:{.12f,.4f,.8f})for(int m:{0,1}){
 auto v=dizi::presets[0];v[dizi::noise]=v[dizi::depth]=v[dizi::wet]=0;
 v[dizi::membrane]=m;v[dizi::breath]=b;
 dizi::Instrument a;a.prepare(48000,v);a.play(69,0);
 for(int i=0;i<48000;++i){auto y=a.render();double row[]={probe,a.membraneSample(),y[0]};fwrite(row,sizeof(row),1,stdout);}
 }}
"""
subprocess.run(['g++','-std=c++20','-O2','-x','c++','-','-o',base/'dizi'],input=code.encode(),check=True)
raw=np.frombuffer(subprocess.check_output([base/'dizi']),float).reshape(3,2,48000,3)
def onset(x):
 idx=np.flatnonzero(abs(x)>.001)
 return int(idx[0]) if len(idx) else None
def spectrum(x):
 return (abs(np.fft.rfft(x[24000:]))[220:2201:220]/12000).tolist()
stats=[]
for a,b in raw:
 stats.append([max(abs(a[:,0]-b[:,0])),max(abs(b[:,1])),onset(b[:,0]),onset(b[:,1]),onset(a[:,2]),onset(b[:,2]),spectrum(a[:,2]),spectrum(b[:,2])])
print(json.dumps(dict(fields=fields,sections=tubes,peaks=[peaks(tubes),peaks(tubes[:-1])],membrane=stats),allow_nan=False))
