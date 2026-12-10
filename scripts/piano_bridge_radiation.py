"""Fixed-force test of piano bridge placement and coherent board radiation."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

from submediant.piano_physical_observation import PianoPanelObservation

from submediant.piano_panel_radiation import AIR_DENSITY, SOUND_SPEED, sine_integral
FREQUENCIES = np.arange(100., 6001., 5.)
POSITIONS = {'nominal': (.39, .29), 'along': (.42, .29), 'across': (.39, .32)}
VIEWS = {'normal': (0., 0.), '45-deg-length': (2**-.5, 0.),
         '45-deg-width': (0., 2**-.5)}
RANGES = ((100, 1000), (1000, 2000), (2000, 4000), (4000, 6000))



def transfers(panel, frequencies, mode_limit):
    """Return local mobility and far-field pressure-times-distance per unit force."""
    length, width, thick = panel.length_m, panel.width_m, panel.thickness_m
    surface_mass = panel.density_kg_m3 * thick
    mass = surface_mass * length*width/4
    dx, dy = (e*thick**3/(12*.95) for e in (panel.longitudinal_pa, panel.transverse_pa))
    orders = np.arange(1, 81)
    m,n = (axis.ravel() for axis in np.meshgrid(orders, orders,indexing='ij'))
    kx,ky = m/length,n/width
    mode_hz = panel.ribs_frequency_ratio*np.pi/2*np.sqrt(
        (dx*kx**4+2*np.sqrt(dx*dy)*kx*kx*ky*ky+dy*ky**4)/surface_mass)
    keep = mode_hz <= mode_limit
    m,n,mode_hz = m[keep],n[keep],mode_hz[keep]
    omega = 2*np.pi*frequencies
    natural = 2*np.pi*mode_hz
    gamma = np.log(1000)/np.clip(.34*(160/mode_hz)**.38,.025,.58)
    iw = 1j*omega[:,None]
    mobility = iw / (mass*(natural**2 - omega[:,None]**2 + 2*gamma*iw))
    shapes = {name: np.sin(np.pi*m*x)*np.sin(np.pi*n*y) for name,(x,y) in POSITIONS.items()}
    observation = {name:sine_integral(m,length,omega/SOUND_SPEED*x) *
                        sine_integral(n,width,omega/SOUND_SPEED*y) for name,(x,y) in VIEWS.items()}
    acceleration_scale = 1j*omega*AIR_DENSITY/(2*np.pi)
    result = {}
    for name, shape in shapes.items():
        velocity = mobility * shape
        radiation = {view:acceleration_scale*np.einsum('ij,ij->i', velocity, area)
                     for view,area in observation.items()}
        # A compact area integral drops each patch's propagation phase. For
        # a flat board it equals the strict far field in the normal direction.
        result[name] = dict(mobility=velocity@shape, radiation=radiation)
    return result


def difference(candidate, reference):
    return 20*np.log10(np.maximum(abs(candidate),1e-30)/np.maximum(abs(reference),1e-30))


def spectrum_summary(model):
    rows=[]
    reference=model['nominal']
    for low, high in RANGES:
        keep=(low<=FREQUENCIES)&(FREQUENCIES<high)
        for position, response in model.items():
            for view, pressure in response['radiation'].items():
                deltas=difference(pressure,reference['radiation']['normal'])[keep]
                rows.append(dict(range_hz=[low,high],bridge=position,view=view,
                    rms_pressure_delta_db=float(10*np.log10(
                        np.sum(abs(pressure[keep])**2)/np.sum(abs(reference['radiation']['normal'][keep])**2))),
                    local_mobility_delta_db=float(10*np.log10(np.sum(abs(response['mobility'][keep])**2)/
                        np.sum(abs(reference['mobility'][keep])**2))),
                    point_delta_p10_db=float(np.quantile(deltas,.1)),
                    point_delta_p90_db=float(np.quantile(deltas,.9))))
    return rows


def run(output):
    output.mkdir(parents=True,exist_ok=False)
    panel=PianoPanelObservation()
    prior=transfers(panel,FREQUENCIES,9000.)
    solution=transfers(panel,FREQUENCIES,12000.)
    check={}
    for position,response in solution.items():
        check[position]={}
        for name,signal in {'mobility':response['mobility'],**response['radiation']}.items():
            baseline=prior[position]['mobility'] if name=='mobility' else prior[position]['radiation'][name]
            check[position][name]=[float(np.median(abs(difference(signal,baseline)))),
                                   float(np.quantile(abs(difference(signal,baseline)),.95))]
    cancellations=[]
    with (output/'transfer.csv').open('x') as fp:
        writer=csv.writer(fp)
        writer.writerow(['hz','bridge','view','mobility_m_per_s_per_n','far_field_pa_m_per_n','phase_deg'])
        for name,response in solution.items():
            for view,pressure in response['radiation'].items():
                writer.writerows(zip(FREQUENCIES,[name]*len(pressure),[view]*len(pressure),
                    abs(response['mobility']),abs(pressure),np.angle(pressure,deg=True)))
                levels=20*np.log10(np.maximum(abs(pressure),1e-30))
                dips,prominence=find_peaks(-levels,prominence=14)
                keep=(FREQUENCIES[dips]>=1500)
                for i,depth in zip(dips[keep],prominence['prominences'][keep]):
                    cancellations.append(dict(hz=FREQUENCIES[i],bridge=name,view=view,notch_prominence_db=float(depth)))
    gaps=[]
    for height in (.02,.04):
        for view,(x,y) in VIEWS.items():
            projected=height*np.sqrt(1-x*x-y*y)
            phase=2*np.pi*FREQUENCIES*projected/SOUND_SPEED
            for ratio in (.1,10**-.5,1.):
                # Conditional level ratio, not a calibrated model of string
                # radiation. Compare with the board alone and vary only phase.
                effect=20*np.log10(np.maximum(abs(1+ratio*np.exp(1j*phase)),1e-30))
                gaps.append(dict(height_m=height,view=view,direct_to_board_amplitude=ratio,
                    range_2_to_6khz_db=[float(np.min(effect[FREQUENCIES>=2000])),float(np.max(effect[FREQUENCIES>=2000]))],
                    arbitrary_phase_floor_db=20*np.log10(1-ratio) if ratio<1 else None))
    result=dict(positions=POSITIONS,views=VIEWS,ranges=spectrum_summary(solution),notches=cancellations,
                air_gap=gaps,convergence_median_p95_db=check,
                qualifications='Unit-force transfer; baffled one-sided far field; uniform effective plate, no rib channels or feedback. '
                'Direct-string amplitudes are conditional bounds. No EQ or gain changes.')
    (output/'analysis.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    paths=[output/'analysis.json',output/'transfer.csv',Path(__file__)]
    (output/'complete.json').write_text(json.dumps({path.name:sha256(path.read_bytes()).hexdigest()
                                                   for path in paths},indent=2)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    run(parser.parse_args().output)
