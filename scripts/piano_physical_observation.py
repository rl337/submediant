"""Render force, motion, and pressure diagnostics on previously examined C5 clips."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy
from statistics import mean

import numpy as np
from pyiv import get_injector

from submediant.instrument_candidate import InstrumentCandidate
from submediant.piano_physical_observation import PianoPanelObservation, string_bridge_force
from submediant.reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandConfig


def rms(signal):
    return float(np.sqrt(np.mean(signal**2)))


def run(candidate_path, study_path, output):
    output.mkdir(parents=True, exist_ok=False)
    candidate = InstrumentCandidate.parse(candidate_path.read_text())
    p = candidate.model
    h = p.action.hammer
    panel = PianoPanelObservation()
    old = runpy.run_path(str(study_path))
    spec = json.loads((study_path.parent/'corpus-v2.json').read_text())
    analyzer = get_injector(ReferenceBandConfig()).inject(ReferenceBandAnalyzer)
    pins = {str(path):sha256(path.read_bytes()).hexdigest()
            for role in ('development','evaluation')
            for _,_,_,_,path in old['paths_for'](spec,'c5',role)}
    protocol=dict(candidate=candidate.identity, inputs=pins, panel=asdict(panel),
                  window='First 75 ms', cohort='Exposed development and prior evaluation pitches',
                  physical_gains_applied=False, spectral_input='Divide Pa by peak only when required by normalized-float analyzer. Shares are scale-invariant.', observation='One stiff string and fixed bridge feeding a one-way panel. Compact on-axis radiation proxy.')
    (output/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    rows=[]
    for role in ('development','evaluation'):
        for item in old['examples'](spec,'c5',role):
            pitch, velocity = item['pitch'],item['velocity']
            frac = (pitch-p.low_pitch)/(p.high_pitch-p.low_pitch)
            knots = p.mechanics.registers
            fields = [float(np.interp(pitch,[row.pitch for row in knots],[getattr(row,name) for row in knots]))
                      for name in ('tuning_cents','strike_fraction')]
            cents, strike = fields
            nominal = 440*2**((pitch-69+cents/100)/12)
            stiffness = p.bass_inharmonicity + frac**2*(p.treble_inharmonicity-p.bass_inharmonicity)
            t60 = p.bass_t60_seconds*(p.treble_t60_seconds/p.bass_t60_seconds)**frac
            rate,frames = 24000,21600
            force = h.contact_force_newtons(nominal,velocity,False)
            impulse = float(force.sum()/rate)
            bridge = string_bridge_force(h,force,nominal,stiffness,strike,t60,p.partial_damping,frames,p.partials)
            motion,pressure = panel.observe(bridge)
            ref = analyzer.energy.analyze_samples(item['samples'][:1800],sample_rate=rate)
            analysis_input = pressure[:1800]
            analysis_divisor = max(1., float(np.max(abs(analysis_input))))
            modeled = analyzer.energy.analyze_samples(analysis_input/analysis_divisor,sample_rate=rate)
            bands = analyzer.compare_analyses(ref,modeled,analyzer.fit(ref))
            moved = 50*sum(abs(a-b) for a,b in zip(bands['reference']['shares'],bands['predicted']['shares']))
            # Pa and PCM have no known common scale. Preserve percentile shares,
            # never present their absolute power ratio as agreement in loudness.
            rows.append(dict(key=item['key'],pitch=pitch,layer=item['layer'],velocity=velocity,
                             hammer_impulse_ns=impulse,hammer_peak_n=float(force.max()),bridge_force_n=rms(bridge[:1800]),
                             bridge_velocity_m_s=rms(motion[:1800]),compact_pressure_pa=rms(pressure[:1800]),spectral_input_divisor=analysis_divisor,
                             recorded_rms_pcm=rms(item['samples'][:1800]),band_share_to_move=moved,
                             schema=bands['schema'],reference_shares=bands['reference']['shares'],
                             proxy_shares=bands['predicted']['shares']))
    summary={}
    for region,low,high in (('bass',0,51),('middle',52,75),('treble',76,127)):
        matched=[r for r in rows if low<=r['pitch']<=high]
        summary[region]=dict(clips=len(matched),**{key:float(math.exp(mean(math.log(r[key]) for r in matched)))
                            for key in ('hammer_impulse_ns','bridge_force_n','bridge_velocity_m_s','compact_pressure_pa','recorded_rms_pcm')},
                            mean_band_share_to_move=mean(r['band_share_to_move'] for r in matched))
    assert all(sha256(Path(path).read_bytes()).hexdigest()==digest for path,digest in pins.items())
    (output/'analysis.json').write_text(json.dumps(dict(notes=rows,summary=summary),indent=2,allow_nan=False)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('prior_corpus_script',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run(args.candidate,args.prior_corpus_script,args.output)
