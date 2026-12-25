"""Playback coverage interventions. Keep each changed response isolated."""
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_playback_coverage_study import (BLOCK, PROTOCOL, PlaybackCoverageMeasurement,
                                              PlaybackCoverageStudyConfig, bar, digest, probes)


class PlaybackIntervention:
    def pluck(self, model):
        return replace(model,pluck_fraction=.32)

    def board(self, model):
        return replace(model,mechanics=replace(model.mechanics,soundboard_mix=.4))

    def strike(self, probe):
        return replace(probe,closure=BLOCK+1)

    def cases(self):
        physical, uku, recipe, native, simple, bass, solid, beam, key, pocket, old, new = probes()
        return (replace(physical,model=self.pluck(physical.model)),
                replace(uku,model=self.pluck(uku.model)), recipe,native,simple,bass,solid,
                replace(beam,model=bar(2.,.2)),replace(key,model=self.board(key.model)),
                pocket,replace(old,strike_first=True),replace(new,strike_first=True))


class PlaybackCoverageTrial:
    def __init__(self, measurement: PlaybackCoverageMeasurement, intervention: PlaybackIntervention):
        self.measurement, self.intervention = measurement, intervention

    def compare(self, raw):
        captures = self.measurement.snapshot()
        before = self.measurement.baseline(captures)
        require(json.loads(raw)==before,'Playback coverage baseline mismatch')
        rows = []
        for probe,(old,reference) in zip(self.intervention.cases(),captures,strict=True):
            row,signal = self.measurement.capture(probe)
            require(old['name']==row['name'] and old['frames']==row['frames'],'Unpaired replay')
            rows.append(self.pair(old,reference,row,signal))
        originals = {probe.name:(probe,pair) for probe,pair in zip(probes(),captures,strict=True)}
        beam,bar_pair = originals['bar']
        hat,hat_pair = originals['rock-v2']
        alias = self.measurement.capture(replace(beam,model=bar(2.,.4)))
        delayed = self.measurement.capture(self.intervention.strike(hat))
        rows.append(self.pair(*bar_pair,*alias,control='compensated'))
        rows.append(self.pair(*hat_pair,*delayed,control='delayed'))
        replay = self.measurement.baseline()
        verdicts = {}
        for key, retry in (('XS01','RE17'),('XK30','RE16')):
            cases = [r for r in rows if r['study']==key]
            for name,field in ((key,'passed'),(retry,'refined')):
                passed = replay==before and cases and all(r[field] for r in cases)
                verdicts[name] = 'verified' if passed else 'refuted'
        return dict(before,paired=rows,baseline_sha256=digest(raw),fresh_replay=replay==before,
                    intervention=type(self.intervention).__qualname__,
                    trial_sha256=digest(Path(__file__).read_bytes()),verdicts=verdicts,
                    verdict='verified' if all(v=='verified' for v in verdicts.values()) else 'refuted')

    def pair(self, old, reference, row, signal, control='primary'):
        name = row['name']
        delta = float(np.max(abs(reference-signal)))
        changed = delta > PROTOCOL['minimum_delta']
        if control=='delayed':
            expected = changed and np.array_equal(reference[:BLOCK],signal[:BLOCK])
        elif name in ('physical','ukulele','keyboard'):
            expected = changed and row['identity']!=old['identity']
        elif name=='bar' and control=='primary':
            expected = changed and np.max(abs(.5*reference-signal))<=1e-12
        else:
            expected = row==old
        parity = all(r['partitions'][0]['digest']==r['whole'] for r in (row,old))
        limit = PROTOCOL['refinement']['max_difference']
        refined = all(p['maximum_error']<=limit and p['same_pcm16']
                      for r in (row,old) for p in r['partitions'])
        study = 'XK30' if name in ('bar','keyboard','pocket','rock-v1','rock-v2') else 'XS01'
        return dict(study=study,control=control,after=row,peak_difference=delta,
                    expected=bool(expected),passed=bool(expected and parity),
                    refined=bool(expected and refined))


class PlaybackTrialConfig(PlaybackCoverageStudyConfig):
    def get_playback_intervention_class(self):
        return PlaybackIntervention

    def get_playback_trial_class(self):
        return PlaybackCoverageTrial

    def configure(self):
        super().configure()
        self.register(PlaybackIntervention,self.get_playback_intervention_class(),singleton=True)
        self.register(PlaybackCoverageTrial,self.get_playback_trial_class(),singleton=True)
