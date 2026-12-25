"""P68. Disconnect the driver and inject repeatable per-attack excitation."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from .component_model import require
from .luthier_excitation_study import Attack, ExcitationMeasurement, PROTOCOL, measure, spectrum


class ExcitationDesign:
    def passive(self, delay):
        return spectrum(delay, False)

    def noise(self, attack: Attack, gain, block):
        rng = Random(attack.seed)
        length = PROTOCOL['attack_frames']
        for start in range(0, length, block):
            yield from ((2*rng.random()-1)*PROTOCOL['noise_amplitude']
                        for _ in range(min(block, length-start)))


class ExcitationTrial:
    def __init__(self, measurement: ExcitationMeasurement, design: ExcitationDesign):
        self.measurement, self.design = measurement, design

    def compare(self, evidence):
        before = json.loads(evidence)
        require(before==self.measurement.baseline(), 'P68 baseline mismatch')
        pipes = []
        for row in before['pipes']:
            passive = self.design.passive(row['delay'])
            peaks = passive['peaks_hz']
            expected = row['expected_hz']
            ratios = [f/peaks[0] for f in peaks]
            forced = row['forced']['peaks_hz'][0]
            passed = (len(peaks)==3 and abs(forced-row['driver_hz']) <= 2.5 and
                      abs(peaks[0]/expected[0]-1) <= .01 and
                      all(abs(ratio/ideal-1) <= .01 for ratio, ideal in zip(ratios, [1,3,5])))
            pipes.append(dict(before=row, passive=passive, ratios=ratios,
                              delta_hz=peaks[0]-forced, passed=passed))
        cases = []
        for row in before['cases']:
            attack = Attack(**row['attack'])
            traces = [[measure(attack, gain, list(self.design.noise(attack, gain, block)))
                       for gain in PROTOCOL['gains']] for block in (PROTOCOL['attack_frames'], 127)]
            low, high = traces[0]
            control, unpaired = row['independent']
            require(all(r['onset_ms'] is not None for r in (low, high, control, unpaired)),
                    'Inconclusive. Missing attack')
            advance = low['onset_ms']-high['onset_ms']
            passed = (low==control and low['input_sha256']==high['input_sha256'] and
                      control['input_sha256']!=unpaired['input_sha256'] and
                      traces[0]==traces[1] and advance >= 1)
            cases.append(dict(before=row, matched=traces[0], advance_ms=advance,
                              delta_high_ms=high['onset_ms']-unpaired['onset_ms'],
                              partition_invariant=traces[0]==traces[1], passed=passed))
        tuning = all(row['passed'] for row in pipes)
        paired = all(row['passed'] for row in cases) and any(row['delta_high_ms'] for row in cases)
        verdicts = {key:'verified' if ok else 'refuted' for key,ok in [('P68a',tuning),('P68b',paired)]}
        return dict(study=PROTOCOL['id'], pipes=pipes, cases=cases, verdicts=verdicts,
                    verdict='verified' if tuning and paired else 'refuted',
                    implementation=type(self.design).__qualname__,
                    baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
