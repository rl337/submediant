"""RE60. Calibrated source with a prescribed first pass, then loaded development attacks."""
from hashlib import sha256
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import os
import subprocess
import sys

import numpy as np
from pyiv import get_injector
from acceptance import jetquality
from acceptance.config import AcceptanceConfig
from submediant.pressure_analysis import CurvatureSeparator

PINS = {
    4:'e7a97bbd4d644d727d5ba737a73fff4434d5c72523d611ce5ceeebbc441b1b3b',
    6:'b5df573d877796416e8d137d9122ab7b2bdd94caee5cba6333aa527f440da7bf'
}
PJ = '066976b4340ef19eb4c53dccdb098b36f41644bf'

def git(*args):
    return subprocess.check_output(['git',*args])

def baseline(path,reader,separator):
    code=git('show','d72ebf9:scripts/b34_jet.py')
    path.parent.mkdir(exist_ok=True,parents=True)
    driver=path.parent/'previous.py'
    driver.write_bytes(code)
    old=run_path(str(driver))
    if not path.exists():
        old['baseline'](path,reader)
        for face in PINS:
            old['calibration'](path,face)
    records={}
    for face,pin in PINS.items():
        raw=(path/f'face{face}/observations.json').read_bytes()
        assert sha256(raw).hexdigest()==pin
        records[face]=json.loads(raw)
    output=StringIO()
    with redirect_stdout(output):
        old['controls'](reader)
        old['analyze'](path,reader,separator)
    log=output.getvalue()
    assert log.count('False False False False')==8
    print('paired reference',sha256(log.encode()).hexdigest())
    return old,records

CPP=r"""
}
namespace pajupilli {
constexpr int ticks=208;
double observations[384][9];
double traces[2][2][ticks][9];
void observe(const Bore& b,int ec,double jet,double* dst) {
    *dst++=jet;
    for(int face:{4,6}){
        const int k=ec+face;
        *dst++=b.s.p()[k];
        *dst++=b.s.p()[k+1];
        *dst++=b.s.u()[k];
        *dst++=b.interfaceArea(k);
    }
}
double pulse(double t) {
    return t<0||t>12 ? 0 : .5-.5*std::cos(std::acos(-1.)*t/6);
}
void isolated(const Bore& snapshot,int ec,int which) {
    for (int sign:{1,-1}) {
        auto copy=std::make_unique<Bore>(snapshot);
        Bore& b=*copy;
        b.s=BoreState{};
        const double C=b.courant();
        const double r=(C-1)/(C+1);
        for(int n=0;n<ticks;++n){
            // Absorb the residual at the source after subtracting the incident pressure.
            const double neighbor=b.s.p()[ec+1]-sign*pulse(n-1-1/C);
            const double source=b.s.p()[ec]-sign*pulse(n-1);
            float old,J;
            b.step(ec,&old,&J);
            const double current=b.s.p()[ec+1]-sign*pulse(n-1/C);
            b.s.p()[ec]=float(sign*pulse(n)+neighbor+r*(current-source));
            observe(b,ec,C,traces[which][sign<0][n]);
        }
    }
}
void tap(const Bore& b,int ec,double jet) {
    if(calls==48||calls==176) isolated(b,ec,calls==176);
    observe(b,ec,jet,observations[calls++]);
}
void cylinders(){
    int i=0;
    for(int cells:{20,28}){
        Bore b(48000.);
        b.setCourant(1.);
        b.setBore([](double){return .018;},.5*b.dx(),cells*b.dx(),true);
        if(b.footCell()!=cells-1||b.embCell()!=0) throw std::runtime_error("length");
        for(int k=0;k<cells-1;++k){
            b.k.au[k]=1;
            b.k.bu[k]=float(b.dt()*b.interfaceArea(k)/(Bore::kRho*b.dx()));
            for(auto& row:b.k.ck) row[k]=0;
        }
        isolated(b,0,i++);
    }
}
void dump() {
    if(fwrite(traces,sizeof traces,1,stdout)!=1) throw std::runtime_error("pulse");
}
}
int main(){
    pajupilli::cylinders();
    pajupilli::dump();
    for(int aim:{0,100}) for(int seed:{17,29}) for(int ramp:{8,32}){
        Attack attack;
        capture(attack,0,aim,seed,ramp);
        pajupilli::dump();
        if(fwrite(pajupilli::observations,sizeof pajupilli::observations,1,stdout)!=1) return 1;
    }
}
"""

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    pj=Path(os.environ['PJ']).resolve()
    listing=git('-C',str(pj),'ls-tree',PJ+':src').decode().splitlines()
    for line in listing:
        _,kind,digest,name=line.split(maxsplit=3)
        if kind!='blob': continue
        local=out/name
        local.write_bytes((pj/'src'/name).read_bytes())
        assert git('hash-object',str(local)).decode().strip()==digest
    host=git('show','dec7828:scripts/luthier2_jet_forecast.cc').decode().split('#include "crossings.inc"')[0]
    (out/'main.cc').write_text(host.replace('i<count;', 'i<384;')+CPP)
    lines=(out/'flute.cc').read_text().splitlines()
    assert 'float(2 * x0 - pOld)' in lines[810]
    lines.insert(811,'    tap(bore_,ec_,turb);')
    lines.insert(15,'void tap(const Bore&,int,double);')
    (out/'probe.cc').write_text('\n'.join(lines)+'\n')
    subprocess.run(['g++','-std=c++17','-O2','-ffunction-sections','-fdata-sections','main.cc',
                    'probe.cc','tube.cc','bore.cc','designs.cc','instruments.cc',
                    '-Wl,--gc-sections','-o','calibrate'],cwd=out,check=True)
    a,b=[subprocess.check_output(['./calibrate'],cwd=out,env={}) for _ in range(2)]
    assert a==b
    (out/'observations.f64').write_bytes(a)

def waves(trace,face,C,separator):
    p,q,flow,area=trace[:,1 if face==4 else 5:][:,:4].T
    assert np.ptp(area)==0 and area[0]>0
    return separator.separate(np.vstack(([0.,0.],np.column_stack((p,q)))),
                              flow,1.18*349.5/area[0],courant=C)

def score(out,old,records,reader,separator):
    old['controls'](reader)
    raw=(out/'observations.f64').read_bytes()
    print('snapshot',sha256(raw).hexdigest())
    assert sha256(raw).hexdigest()=='671c23c61203fb25a7072d74e3d592efbd525ddf51cbd4cb69ad3a167da68cd6'
    data=np.frombuffer(raw,'<f8').reshape(-1,9)
    assert np.isfinite(data).all()
    def take(n):
        nonlocal data
        result,data=data[:n],data[n:]
        return result
    for cells,control in zip((20,28),take(832).reshape(2,2,208,9),strict=True):
        for sign,t in zip((1,-1),control,strict=True):
            np.testing.assert_allclose(t[:,0],1.,atol=1e-12,rtol=0)
            for face in (4,6):
                w=waves(t,face,1.,separator)
                incident,arrival=6+face+1,6+2*cells-face-1
                leak=max(abs(w.incoming_pa[:incident+7]))
                tail=max(abs(w.incoming_pa[arrival+7:]))
                print('path',cells,sign,face,incident,arrival,leak,tail,
                      abs(w.outgoing_pa).argmax(),abs(w.incoming_pa).argmax(),
                      max(abs(w.outgoing_pa)),max(abs(w.incoming_pa)))
                assert max(leak,tail)<.05
                for value,center in [(w.outgoing_pa,incident),(w.incoming_pa,arrival)]:
                    def matches(v):
                        peak=abs(v).argmax()
                        return abs(peak-center)<=1 and abs(v[peak]*sign-1)<.05
                    assert matches(value) and not matches(-value) and not matches(np.roll(value,4))
    coverage={(a,r):0 for a in (0,100) for r in (8,32)}
    mismatch=[]
    for i,key in enumerate(old['KEYS']):
        trials=take(832).reshape(2,2,208,9)
        live=take(384)
        times={}
        active_peaks={}
        for face in (4,6):
            row=records[face][5*i]
            assert tuple(row[:3])==key
            np.testing.assert_array_equal(live[:,0],np.array(row[12:])[:,0])
            np.testing.assert_array_equal(live[:,1 if face==4 else 5:][:,:3],row[9])
            active=waves(live,face,.975,separator).incoming_pa
            np.testing.assert_allclose(active,np.array(row[12:])[:,1],atol=1e-10,rtol=0)
            for start,trial in zip((48,176),trials,strict=True):
                # The pre-intervention gate includes the original jet-pulse
                # maxima on both signed copies and their central difference.
                j=1 if start==48 else 2
                signals=[np.array(records[face][5*i+k][12:])[:,1]-active for k in (j,j+2)]
                signals.append((signals[0]-signals[1])/2)
                active_peaks[face,start]=[old['bracket'](s[start:]) for s in signals]
                lags=[]
                for sign,slot in zip((1,-1),trial,strict=True):
                    np.testing.assert_allclose(slot[:,0],.975,atol=1e-12,rtol=0)
                    w=waves(slot,face,.975,separator)
                    peak=abs(w.outgoing_pa[:20]).argmax()
                    assert abs(peak-(6.5+(face+.5)/.975))<=1
                    mismatch.append(abs(w.outgoing_pa[peak]*sign-1))
                    assert mismatch[-1]<.10
                    for bound in (96,192):
                        window=abs(w.incoming_pa[20:7+bound])
                        lag=14+window.argmax()
                        assert np.count_nonzero(window==window.max())==1 and 14<lag<bound
                        lags.append(int(lag))
                times[face,start]=lags
        q=reader.assess(live[:288,0],active[:288])
        resolved=all(np.ptp(times[f,48]+times[f,176])<=1 for f in (4,6))
        directional=all(1<=a-b<=3 for start in (48,176) for a,b in zip(times[4,start],times[6,start]))
        delays=times[6,48]+times[6,176]+[q.reading.frames]
        support=min(delays)>0 and max(delays)<32 and np.ptp(delays)<=1
        stable=all(np.ptp(peaks)<=1 and all(0<a<96 and 0<b<192 for a,b in peaks)
                   for peaks in active_peaks.values())
        direction=all(1<=a-b<=3 for start in (48,176)
                      for a,b in zip(active_peaks[4,start][-1],active_peaks[6,start][-1]))
        aligned=all(np.ptp(times[k]+list(np.ravel(active_peaks[k])))<=1 for k in times)
        active_lags=[q.reading.frames]+[active_peaks[6,s][-1][1] for s in (48,176)]
        causal=min(active_lags)>0 and max(active_lags)<32 and np.ptp(active_lags)<=1
        qualified=resolved and directional and support and stable and direction and aligned and causal and q.accepted
        coverage[key[0],key[2]]+=int(qualified)
        print('loaded',key,times,resolved,directional,support,q.accepted,q.reading.frames,q.reading.correlation,
              active_lags,stable,direction,aligned,causal)
    assert len(data)==0
    print('worst outgoing error',max(mismatch),'coverage',coverage,'pass',all(coverage.values()))

if __name__=='__main__':
    inject=get_injector(AcceptanceConfig()).inject
    reader=inject(jetquality.JetqualityActions)
    separator=inject(CurvatureSeparator)
    root,out=map(Path,sys.argv[1:3])
    old,records=baseline(root,reader,separator)
    if not out.exists():build(out)
    score(out,old,records,reader,separator)
