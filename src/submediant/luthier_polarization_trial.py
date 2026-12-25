"""XS06, XS07 and XS10. Signed relative motion of a two-axis string."""
from hashlib import sha256
import json
from math import pi, sqrt
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_polarization_study import PolarizationMeasurement, PROTOCOL


def peak(trace):
    return float(np.max(np.abs(trace)))


def gain(n, center, width):
    return np.sin(n*pi*center)*np.sinc(n*width/2)


class PolarizationSolver:
    def motion(self, angle, decay, speed, t):
        w = 2*pi*np.array(PROTOCOL['frequencies_hz'])[:,None]
        phase = w*t
        axis = np.array([np.cos(angle*pi/180),np.sin(angle*pi/180)])[:,None]
        envelope = axis*speed*np.exp(-decay*t)
        q = envelope*np.sin(phase)/w
        return q, envelope*np.cos(phase)-decay*q

    def pickup(self, string, mount):
        return string-mount

    def observe(self, velocity, distance, translation):
        p = PROTOCOL
        diagonal = velocity.sum(axis=0)/sqrt(2)
        pickups = np.array([self.pickup(gain(1,*a)*diagonal+translation,translation)
                            for a in p['apertures']])
        # Retain the common source support even at the more distant probe.
        delay = round(distance*RATE/p['speed_m_s'])
        microphone = np.pad(diagonal/distance,(delay,0))
        return pickups,microphone

    def fourth(self, row):
        n = PROTOCOL['mode']
        phase = np.array(PROTOCOL['phases_rad'])
        displacement = np.sin(n*pi*row['center'])*np.cos(phase)
        force = n*pi*np.cos(phase)
        velocity = -2*pi*row['hz']*gain(n,row['center'],row['width'])*np.sin(phase)
        return dict(displacement=displacement.tolist(),force=force.tolist(),velocity_s=velocity.tolist())


class PolarizationTrial:
    def __init__(self, measurement: PolarizationMeasurement, solver: PolarizationSolver):
        self.measurement,self.solver = measurement,solver

    def pair(self, row, mass):
        p = PROTOCOL
        angle,decay = row['angle_deg'],row['decay_s']
        frames = p['sample_frames']
        t = np.arange(frames[-1]+1)/RATE
        speed = sqrt(2*p['launch_j']/mass)
        w = 2*pi*np.array(p['frequencies_hz'])[:,None]
        q,v = self.solver.motion(angle,decay,speed,t)
        energy = mass/2*np.sum(v*v+(w*w+decay**2)*q*q,axis=0)
        near,far = p['distances_m']
        pickup,mic = self.solver.observe(v,near,0.)
        dry,distant = self.solver.observe(v,far,0.)
        translation = p['translation_m_s']*np.sin(2*pi*p['translation_hz']*t)
        moved,_ = self.solver.observe(v,near,translation)
        delay = round(far*RATE/p['speed_m_s'])-round(near*RATE/p['speed_m_s'])
        observation = dict(translation=peak(moved-pickup)/speed,
                           microphone=peak(distant-np.pad(mic*near/far,(delay,0)))/speed,
                           pickup=peak(pickup[:,frames]-row['pickups_m_s'])/speed,
                           near=peak(mic[-len(t):]-(v[0]+v[1])/sqrt(2))/speed,
                           onset=peak(mic[:-len(t)])/speed)
        identical = np.array_equal(pickup,dry)
        dynamic = dict(displacement=peak(w*(q[:,frames]-row['displacement_m']))/speed,
                       velocity=peak(v[:,frames]-row['velocity_m_s'])/speed,
                       energy=peak(energy[frames]-row['energy_j'])/p['launch_j'],
                       final=abs(float(energy[-1]/p['launch_j'])-float(np.exp(-decay))),
                       balance=(max(0.,float(np.max(np.diff(energy))))/p['launch_j'] if decay else
                                peak(energy/p['launch_j']-1)))
        mid = RATE//4
        min_axis = float(np.min(abs(v[:,mid]))/speed)
        active = True
        if angle==45 and not decay:
            dynamic.update(null=peak(pickup[:,mid])/speed,
                           revival=peak(pickup[:,-1]-pickup[:,0])/speed)
            active = min_axis>.5
        return dict(target=row, displacement_m=q[:,frames].tolist(),velocity_m_s=v[:,frames].tolist(),
                    energy_j=energy[frames].tolist(),pickups_m_s=pickup[:,frames].tolist(),
                    min_axis_fraction=min_axis,identical_dry=identical,delay_frames=delay,
                    observation_error=observation,dynamic_error=dynamic,
                    XS06=identical and max(observation.values())<=p['tolerance'],
                    XS07=active and max(dynamic.values())<=p['tolerance'])

    def compare(self, raw):
        frozen = self.measurement.baseline()
        require(json.loads(raw)==frozen,'Polarization baseline mismatch')
        rows = [self.pair(r,frozen['modal_mass_kg']) for r in frozen['targets']]
        modes = []
        for target in frozen['modes']:
            after = self.solver.fourth(target)
            scales = dict(displacement=1.,force=pi*PROTOCOL['mode'],velocity_s=2*pi*target['hz'])
            errors = {k:peak(np.array(after[k])-target[k])/s for k,s in scales.items()}
            modes.append(dict(target=target,after=after,errors=errors,
                              XS10=max(errors.values())<=PROTOCOL['tolerance']))
        verdicts = {key:'verified' if all(r[key] for r in cases) else 'refuted'
                    for key,cases in [('XS06',rows),('XS07',rows),('XS10',modes)]}
        return dict(frozen,targets=rows,modes=modes,verdicts=verdicts,
                    implementation=type(self.solver).__qualname__,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if set(verdicts.values())=={'verified'} else 'refuted')
