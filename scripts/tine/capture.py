"""Isolate Pajupilli modes, drive and flux with scalar pow. Emit only measurements."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import numpy as np

src = (Path(sys.argv[1])/'src/tinepiano.cc').read_bytes()
assert hashlib.sha256(src).hexdigest() == '2d0c92b34cc8a21e97161dde92bd68e4fa4b4de65ecda50320e0c0f1dd0842dd'
work = Path(sys.argv[2])
work.mkdir(parents=True, exist_ok=True)

def code(i,j):
    return '\n'.join(src.decode().splitlines()[i-1:j])

host = """
#include <cmath>
#include <cstdio>
#include <algorithm>
struct Mode {double w,c,s,d,re, im=0,mass=1,cs=0,ss=0,ds=0;};
struct Key {
 Mode m[1], side, bar;
 int nm=1;
 double barDrive=0, feltX=0,w=0,delta=0,p=1,sens=1;
};
constexpr double dt_=1./24000, kBarWay=1, fx0=0;
Mode mode(double f,double loss,double amp){
 double w=2*M_PI*f;
 return {w,cos(w*dt_),sin(w*dt_),exp(-loss*dt_),amp};
}
void rotate(Mode& m,bool sub){
""" + code(641,645) + """
int main(){
 for(double f:{220.,440.}) for(double drive:{0.,12.}){
   Key K{{mode(f,1,1)},mode(f+2,1.3,.24),mode(f-3,3.,0)};
   K.barDrive=drive*K.bar.w;
   for(int i=0;i<48000;++i){
""" + code(695,696) + code(710,722) + """
    double row[]={K.m[0].re,y,x+y};
    fwrite(row,sizeof(row),1,stdout);
   }
 }
 for(int k:{0,1}) for(double a:{.8,.3,.5,pow(.6,1.4),pow(.25,1.4),1.}){
   Key K{};
   K.w=k?.0014:.001;
   K.delta=k?.0004:.0002;
   K.sens=k?.7:2.;
   for(int i=0;i<1024;++i){
    double phase=i*(2*M_PI/1024), x=.001*a*cos(phase),v=-.001*a*sin(phase),y=0,vy=0,emf=0;
""" + code(725,730).replace('fastPow','std::pow') + """
    fwrite(&emf,sizeof(double),1,stdout);
   }
 }
}
"""
sp.run(['g++','-x','c++','-std=c++17','-O2','-o',work/'host','-'],input=host.encode(),check=True)
data = sp.check_output([work/'host'])
(work/'raw.f64').write_bytes(data)
motion = np.frombuffer(data,float,count=4*48000*3).reshape(2,2,-1,3)
assert np.array_equal(motion[:,0,:,:2], motion[:,1,:,:2])
rms = np.sqrt(np.mean(motion[:,:,:,2].reshape(2,2,40,-1)**2,axis=-1))
depth = np.ptp(20*np.log10(rms[:,:,:10]),axis=-1)
loss = 10*np.log10(np.sum(rms[:,:,:10]**2,axis=-1)/np.sum(rms[:,:,-10:]**2,axis=-1))
pick = np.frombuffer(data,float,offset=motion.nbytes).reshape(2,6,1024)
levels = 20*np.log10(abs(np.fft.rfft(pick)[:,:,1:6])/512)
print(depth,loss,levels[:,:3],levels[:,3:,0],file=sys.stderr)
print(json.dumps(dict(depth=depth.tolist(),loss=loss.tolist(),levels=levels.tolist()),indent=2))
