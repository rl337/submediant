"""Replay batch 33 on the three isolated numerical wind references."""
import json
from pathlib import Path
from itertools import product
from hashlib import sha256
import os
import subprocess
import sys

import numpy as np
from pyiv import get_injector

from acceptance import jetquality, holes, holesweeps, ventsweep
from submediant.jet_quality import JetQuality, JetQualityConfig
from submediant.hole_network import ExteriorNetwork, HoleNetworkConfig, VentedBore, OpenJunction
from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.wind_acoustics import AirProperties, Cylinder, BoreSolver
from submediant.wind_valve import ResonancePeaks


def baseline(quality, solver, exterior, vents):
    clear = adverse = lag_error = pitch_error = 0
    for role, x, y, lag, truth in jetquality.controls((41, 53)):
        q = quality.assess(x, y)
        if role == 'clear':
            assert q.accepted
            clear += 1
            lag_error = max(lag_error, abs(q.reading.frames-lag))
            pitch_error = max(pitch_error, *abs(np.array(q.reading.carrier_hz)-truth))
        else:
            assert not q.accepted
            adverse += 1
            assert {'weak': q.weak, 'periodic': q.repeated, 'double': q.mixed,
                    'edge': q.lag_edge, 'outside': q.pitch_edge}[role]
    assert (clear, adverse, lag_error) == (12, 60, 0) and pitch_error < 20
    print('RE52', clear, adverse, lag_error, pitch_error, quality.jet_coverage())
    host = holes.HolesActions(None, solver, exterior, None)
    for mm, (_, air, hz, _, ref, prior, trial, _) in zip(
            (30,120,70), host._pairs([30,120,70]), strict=True):
        corrected, _ = holes.retune(hz, prior, ref, air.speed_m_s)
        print('RE42', mm, holes.metrics(hz, corrected, ref), holes.metrics(hz, trial, ref))
    sweep = ventsweep.VentsweepActions(solver, vents)
    for name in ('shut','distal','both','cross'):
        print('RE50', name, sweep.openwind_sweep(fingering=name))


def archived(name):
    return subprocess.check_output(['git','show',name], text=True)


def jet(root, quality):
    keys = list(product((0,100),(17,29),(8,32)))
    control = root/'keys'
    control.write_text(''.join(f'{a} {s} {t} 0\n' for a,s,t in keys))
    source = archived('06027db:scripts/incoming/probe.sh')
    # Each copy resets the instrument. Alter only the prescribed turbulence sample.
    source = source.replace("15a void tap", "15a double kick(); void tap")
    source = source.replace("-e '811a", """-e '/const double turb = /s/;$/ + kick();/' \\
    -e '811a""").replace('2*x0-pOld,bore_.s.p()[ec_+1],bore_.s.u()[ec_],bore_.interfaceArea(ec_)',
                           'bore_.s.p()[ec_+4],bore_.s.p()[ec_+5],bore_.s.u()[ec_+4],bore_.interfaceArea(ec_+4)')
    source = source.replace('void tap(double jet', '''int frame = -1;
double kick() { return calls==frame ? 0.1 : 0.; }
void tap(double jet''')
    # next now stores distal pressure. The original equality compared window taps.
    source = source.replace('if (float(dry.next[i])!=dry.pressure[i] || ', 'if (!std::isfinite(dry.next[i]) || ')
    source = source.replace('    target(back);', '''    target(back);
    for(int i=0;i<cutoff;++i) std::printf(",[%.17g,%.17g]",dry.jet[i],back[i]);''')
    script = root/'capture.sh'
    script.write_text(source.replace(
        '    Attack dry, wet;', '''    for (int offset : {-1,48,176}) {
    pajupilli::frame=offset;
    Attack dry, wet;''').replace('  if (fields!=EOF','  }\n  if (fields!=EOF'))
    subprocess.run(['bash',script,root/'host',control],check=True)
    records = json.loads((root/'host/observations.json').read_text())
    counts = {(aim,ramp): 0 for aim,ramp in product((0,100),(8,32))}
    for key, (x0,_), i in zip(keys,jetquality.development(),range(0,len(records),3),strict=True):
        group = records[i:i+3]
        assert all(tuple(row[:3])==key for row in group)
        x,y = np.array(group[0][-288:]).T
        np.testing.assert_array_equal(x,x0)
        q = quality.assess(x,y)
        lags = [q.reading.frames]
        for row, pos in zip(group[1:],(48,176),strict=True):
            jet,pressure = np.array(row[-288:]).T
            np.testing.assert_array_equal(jet[:pos],x[:pos])
            assert abs(jet[pos]-x[pos]-.1)<1e-12
            np.testing.assert_array_equal(pressure[:pos],y[:pos])
            response = abs(pressure[pos:pos+33]-y[pos:pos+33])
            assert response.max()>0 and sum(response==response.max())==1
            lags.append(int(response.argmax()))
        qualified = min(lags)>0 and max(lags)<32 and np.ptp(lags)<=1
        counts[key[0],key[2]] += int(q.accepted and qualified)
        print('jet',key,lags,float(q.reading.correlation),q.reading.carrier_hz,
              bool(q.accepted),bool(qualified),bool(q.accepted and qualified))
    print("coverage",counts,all(counts.values()))


def holes_retry(root, exterior, peaks):
    path = root/'direct.m'
    path.write_text(archived('5f16748:scripts/holesweeps/direct.m')
                    .replace('[30 120 70 95]', '[30 120 70 55]'))
    def load(name):
        a,b = np.split(np.loadtxt(root/name,delimiter=',').T,2)
        return np.ascontiguousarray(a+1j*b)
    for repeat in range(2):
        subprocess.run(['octave-cli','-qfH','-p',os.environ['ACMT'],'direct.m'],cwd=root,check=True)
        digest = sha256()
        for name in ('sweeps','local30','local120','local70','local55'):
            digest.update((root/name).read_bytes())
        print('ACMT',digest.hexdigest())
        if repeat:
            assert first==digest.hexdigest()
        first = digest.hexdigest()
    b,y,d,*refs = load('sweeps')
    tube = Cylinder(.43,.008)
    air = AirProperties(1.199299679293463,343.9860383375852)
    hz = np.arange(40.25,2450.26,.125)
    # Check alignment against the historic 1 Hz products before scoring.
    frozen = holes.observed('ports')
    historic = (frozen[:,:7]+1j*frozen[:,7:]).T
    np.testing.assert_allclose(np.array([b,y,d,*refs[:3]])[:,::8],historic[:6],rtol=1e-11,atol=1e-12)
    for mm,ref in zip((30,120,70,55),refs,strict=True):
        local = load(f'local{mm}').reshape(3,2,129)
        if mm!=55:
            fixed, bracket = holesweeps.reference(mm)
            np.testing.assert_allclose(ref,fixed,rtol=1e-11,atol=1e-12)
            np.testing.assert_allclose(local,bracket,rtol=1e-11,atol=1e-12)
        target = holesweeps.brackets(ref,local)
        ports = tuple(OpenJunction(x,y,b,d) for x in (.22,.22+mm*.001))
        def response(coupled, reciprocal=False):
            return exterior.impedance(tube,air,hz,ports,1/9,coupled=coupled,reciprocal=reciprocal)
        print('reciprocal sensitivity',mm,holes.metrics(hz,response(True,True),ref))
        corrected, shift = holes.retune(hz,response(False),ref,air.speed_m_s)
        low = abs(hz[holes.extrema(corrected)[0]] - hz[holes.extrema(ref)[0]])
        changes = []
        for candidate in (corrected,response(True)):
            centers = holesweeps.measure(peaks.quartic,candidate,.125)
            quartic = abs(centers[1:]-target[1:]).mean()
            changes.append(np.array((*holes.metrics(hz,candidate,ref)[1:],quartic)))
        before,after = changes
        success = (low<=.25 and (after<before).all() and
                   after[0]<1e-7 and after[1]<=.125 and after[2]<1e-6 and
                   after[3]+1/65536 < before[3]-1/65536)
        print('RE42',mm,'shift mm',1000*shift,'low',low,'before',before,'after',after,'pass',success)


def vents_retry(solver, vents, peaks):
    from openwind import ImpedanceComputation
    from importlib.metadata import version
    assert version('openwind')=='0.12.4'
    grid = np.arange(60.125,2200.126,.125)
    def centers(z):
        return np.concatenate([peaks.extrema(z,grid[0],.125,3,dip=dip) for dip in (False,True)])
    for length,radius,a,b in ((.54,.0075,.28,.395),(.49,.008,.25,.36)):
        tube = Cylinder(length,radius)
        model = ImpedanceComputation(
            grid,[[0.,radius],[length,radius]],
            [['label','position','length','radius'],['near',a,.006,.003],['far',b,.007,.004]],
            [['label','shut','distal','both','cross'],['near','x','x','o','o'],['far','x','o','o','x']],
            temperature=20.,losses=False,radiation_category='unflanged',
            matching_volume=False,compute_method='TMM',note='shut')
        air = AirProperties(*map(float,model.get_entry_coefs('rho','c')))
        digest = sha256()
        for name in ('shut','distal','both','cross'):
            model.set_note(name)
            reference = model.impedance
            digest.update(reference.tobytes())
            _, original = ventsweep.geometry(name)
            holes = ((a,original[0][1]),(b,original[1][1]))
            old = ventsweep.ideal(solver,air,tube,holes,grid)
            new = vents.impedance(tube,air,grid,holes)
            bins = ventsweep.extrema(reference)
            exact = centers(reference)
            before,after = (max(abs(centers(z)-exact)) for z in (old,new))
            raw = [float(max(abs(grid[ventsweep.extrema(z)]-grid[bins]))) for z in (old,new)]
            rel = max(abs(new[bins]/reference[bins]-1))
            print('RE50',length,name,raw,before,after,rel,after<before and after<=.125 and rel<=.01)
        print('OpenWInD',length,digest.hexdigest())


if __name__ == '__main__':
    quality = jetquality.JetqualityActions(get_injector(JetQualityConfig()).inject(JetQuality))
    network = get_injector(HoleNetworkConfig())
    exterior = network.inject(ExteriorNetwork)
    vents = network.inject(VentedBore)
    acoustics = get_injector(AcousticModelConfig())
    solver = acoustics.inject(BoreSolver)
    peaks = acoustics.inject(ResonancePeaks)
    root = Path(sys.argv[1])
    root.mkdir(parents=True,exist_ok=False)
    baseline(quality,solver,exterior,vents)
    jet(root,quality)
    holes_retry(root,exterior,peaks)
    vents_retry(solver,vents,peaks)
