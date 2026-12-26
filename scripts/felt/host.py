import json,sys,subprocess,hashlib
from pathlib import Path
from acceptance.felt import *
root=Path(sys.argv[1])
def verified(name,digest):
 raw=(root/name).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==digest
 return raw.decode()
verified('hammer.h','856fc0473c75763a78bb893debef8f516ce68d68ea1a8072dadb82d14723015b')
verified('hammer.cpp','cabd44fbd4ac63ed102f8a60dc9825dfce1f86a857dfdabd742f695c28c30fde')
(root/'utils.h').touch()
src=verified('TaoHammer.cc','38c010e2fce7e321faa58a8d993938707ad0d31b5c57f35dc51f4eea441fecaa')
body=src[src.index('void TaoHammer::update()'):src.index('TaoHammer &TaoHammer::setHeight')]
cpp="""
#include <cstdio>
#include <cstdlib>
#include "hammer.h"
struct TaoHammer {
 struct Port {
  float target=0, value=0;
  float getPosition(){return target;}
  void applyForce(float f){value=f;}
 } interfacePoint;
 bool active=true, targetInstrument=true;
 void deactivate(){active=false;}
 enum Mode{nocontact,contact};
 Mode mode=nocontact;
 int numImpacts=0,maxImpacts=0;
 float mass=.008,gravity=0,damping=1,force=0,collisionForce=0,hardness=0,position=0,velocity=0;
 void update();
};
"""+body+"""
int main(int argc,char**argv) {
 int rate=atoi(argv[1]);
 int limit=atoi(argv[2]);
 double t=1./rate;
 TaoHammer h;
 h.maxImpacts=limit;
 h.velocity=-1.5*t;
 h.hardness=80000*t*t;
 Hammer q;
 q.set(rate,.008f,2e9f,2.3f,30.f,atof(argv[3]),atoi(argv[4]));
 q.strike(1.5f);
 double v,w,y=0;
 while(scanf("%lf%lf",&v,&w)==2){
   double f,x;
   if(limit){
    h.interfacePoint.target=-y;
    h.interfacePoint.value=0;
    x=-y-h.position;
    h.update();
    f=-h.interfacePoint.value/(t*t);
    y+=.5*(v+w)*t;
   }else{
    f=q.load(v,w);
    x=q.getX();
   }
   printf("%.15g %.15g %d\\n",f,x,h.numImpacts);
 }
}
"""
target=root/'host'
subprocess.run(['g++','-O2','-std=c++17','-I'+str(root),root/'hammer.cpp','-x','c++','-','-o',target],input=cpp.encode(),check=True)
import io
def measure(rate,limit,alpha,delay,amplitude):
 u=return_pulse(rate,amplitude)
 raw=''.join(f'{a} {b}\n' for a,b in zip(u,u[1:]))
 cmd=list(map(str,[target,rate,limit,alpha*1e-6,round(delay*rate/1000)]))
 result=np.loadtxt(io.BytesIO(subprocess.check_output(cmd,input=raw.encode())))
 return dict(hz=rate,limit=limit,us=alpha,ms=delay,echo=amplitude,
             completed=int(result[-1,-1]),hits=pulse_runs(rate,*result[:,:2].T))
results=[measure(rate,0,alpha,delay,a) for rate in (192000,384000)
 for alpha,delay,a in [(0,.25,7),(0,5,7),(0,2.75,7),(0,5,0),(50,5,7),(100,5,7)]]
results+=[measure(rate,n,0,0,7) for rate in (192000,384000,768000) for n in (1,4)]
print(json.dumps(results,indent=2,allow_nan=False))
