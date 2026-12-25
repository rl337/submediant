"""Reduced state and native reconstruction trials against frozen detailed sessions."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from .component_model import RATE, identity, require
from .equipment_model import decode_device
from .equipment_studio import EquipmentStudioConfig
from .luthier_playback_fidelity_study import (PROBES, PROTOCOL, DetailedStudio, FidelityConfig,
                                              PlaybackFidelityMeasurement, relative)
from .percussion_preparation import AcousticPreparation, PreparationOptions
from .reference_energy_bands import ReferenceBandAnalyzer
from .xylophone_dsp import XylophoneKernelProvider


class CompactBars(XylophoneKernelProvider):
    implementation_id = 'submediant.experimental-compact-bar-v1'

    def prepare(self,hits):
        kernels = super().prepare(hits)
        return {key:values.astype('<f4') for key,values in kernels.items()}


class ShortPlate(AcousticPreparation):
    implementation_id = 'submediant.experimental-short-plate-chunks-v1'


class CompactConfig(EquipmentStudioConfig):
    def get_xylophone_kernel_provider_class(self): return CompactBars


class ShortPlateConfig(EquipmentStudioConfig):
    def get_acoustic_preparation_class(self): return ShortPlate
    options = PreparationOptions(mode_block_frames=1024)
    def get_preparation_options(self): return self.options


class ReconstructedStudio:
    def __init__(self, detailed: DetailedStudio):
        self.detailed = detailed

    def budget(self,probe):
        if probe.study=='CORE11':
            return probe.budget
        if probe.device=='kit':
            return ShortPlateConfig.options.mode_block_frames
        if probe.device=='bars':
            return 32
        require(probe.device in ('guitar','piano'),'Unsupported reduction')
        return 16

    def build(self,probe,value,taps):
        if probe.study=='CORE11':
            data = dict(kind=probe.device,id='source',label='Probe')
            if probe.device=='rock-drum-kit':
                data.update(modelVersion='2',pieces=[dict(id='kick',label='Kick',role='kick',
                                                          controls=dict(pitch=value))])
            else:
                data[probe.parameter] = value
            return decode_device(json.loads(json.dumps(data))),EquipmentStudioConfig
        if probe.device=='guitar':
            return self.detailed.build(replace(probe,budget=self.budget(probe)),value,taps)
        device,config = self.detailed.build(probe,value,taps)
        if probe.device=='piano':
            profile = replace(device.profile,partials=self.budget(probe))
            return replace(device,profile=profile),config
        if probe.device=='bars':
            return device,CompactConfig
        require(probe.device=='kit','Unsupported studio')
        return device,ShortPlateConfig


def elapsed(times):
    require(len(times)==2 and all(len(row)==PROTOCOL['repeats'] for row in times),
            'Incomplete timing evidence')
    totals = []
    for row in times:
        for t in row:
            require(set(t)=={'build_ns','render_ns'} and all(type(x) is int and x>0 for x in t.values()),
                    'Invalid playback timings')
            totals.append(sum(t.values()))
    return totals


def error(before,after,key):
    a,b = (x[key] for x in before)
    c,d = (x[key] for x in after)
    return dict(signal=[relative(c,a),relative(d,b)],edit=relative(d-c,b-a))


def accurate(errors):
    return (errors['edit'] is not None and errors['edit']<PROTOCOL['max_edit']
            and max(errors['signal'])<PROTOCOL['max_signal'])


class FidelityTrial:
    def __init__(self, measurement: PlaybackFidelityMeasurement, studio: ReconstructedStudio,
                 bands: ReferenceBandAnalyzer):
        self.measurement,self.studio,self.bands = measurement,studio,bands

    def pair(self,probe,group,times,taps):
        data,runs,outputs = self.measurement.measure(self.studio,probe,PROTOCOL['repeats'])
        for before,after in zip(group['cases'],data['cases'],strict=True):
            require(all(before[k]==after[k] for k in ('value','frames','gesture')),
                    'Mismatched gesture or support')
        old,new = elapsed(times),elapsed(runs)
        errors = {k:error(taps,outputs,k) for k in taps[0]}
        bands = [self.bands.compare_samples(x['pcm16']/32768,y['pcm16']/32768,sample_rate=RATE)
                 for x,y in zip(taps,outputs,strict=True)]
        retained = self.studio.budget(probe)
        if probe.study=='RE20':
            original = probe.held_out or (errors['device']['edit'] is not None and
                                          errors['pcm16']['edit'] is not None and
                                          errors['pcm16']['edit']>errors['device']['edit'])
            passed = (original and retained<probe.budget and accurate(errors['bridge'])
                      and accurate(errors['device']))
        elif probe.study=='CORE10':
            passed = (retained<probe.budget and max(new)<=PROTOCOL['limit_ns']
                      and data['changed']['pcm16']>0 and accurate(errors['pcm16']))
        else:
            require(probe.study=='CORE11','Unsupported playback trial')
            passed = (data==group and data['changed']['pcm16']>0 and
                      data['cases'][0]['render']!=data['cases'][1]['render'])
        return dict(data,retained=retained,timings=runs,delta_ns=[b-a for a,b in zip(old,new,strict=True)],
                    errors=errors,percentiles=bands,passed=passed)

    def compare(self,raw):
        baseline = json.loads(raw)
        require(baseline.get('timing_sha256')==identity(baseline.get('timings')),
                'Playback timing mismatch')
        current,taps = self.measurement.baseline(repeats=1)
        current.update(timings=baseline['timings'],timing_sha256=baseline['timing_sha256'])
        require(current==baseline,'Playback baseline mismatch')
        pairs = [self.pair(*args) for args in zip(PROBES,baseline['groups'],baseline['timings'],
                                                  taps,strict=True)]
        verdicts = {study:'verified' if all(row['passed'] for row in pairs if row['probe']['study']==study)
                    else 'refuted' for study in ('RE20','CORE10','CORE11')}
        return dict(baseline,paired=pairs,verdicts=verdicts,baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.studio).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(g['passed'] for g in pairs) else 'refuted')


class FidelityTrialConfig(FidelityConfig):
    def get_reconstructed_studio_class(self): return ReconstructedStudio
    def get_fidelity_trial_class(self): return FidelityTrial

    def configure(self):
        super().configure()
        self.register(ReconstructedStudio,self.get_reconstructed_studio_class(),singleton=True)
        self.register(FidelityTrial,self.get_fidelity_trial_class(),singleton=True)
