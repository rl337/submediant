"""Control planning is per render, while excitation stays block-local and exact."""
from hashlib import sha256
from unittest.mock import patch
import unittest,json,platform,scipy
from pathlib import Path
import numpy as np
from submediant.audio_component import BlockOptions
from submediant.percussion_events import CymbalStrike,HatPosition,HatState,Choke,DrumStrike
from submediant.percussion_acoustics import AcousticExcitation
from submediant.percussion_preparation import AcousticPreparation,PreparationOptions
from submediant.percussion_models import RockHiHatDefinition
from submediant import percussion_models as models,percussion_legacy as legacy
from submediant.percussion_dsp import CymbalAudio


def events():return (HatPosition('opened',0,'hat',HatState.OPEN),CymbalStrike('a',30,'hat',.6),DrumStrike('unrelated',30,'snare',.5),HatPosition('closed',900,'hat',HatState.CLOSED),CymbalStrike('b',900,'hat',.4),Choke('stop',1450,'hat'))
def voice(kind):
    if kind=='acoustic':return AcousticExcitation(RockHiHatDefinition('hat','Hat'),337,AcousticPreparation(PreparationOptions()))
    return CymbalAudio(legacy.RockHiHatDefinition('hat','Hat'),337)
def render(kind,size):
    blocks=list(voice(kind).audio_blocks(events(),{},3600,BlockOptions(size)))
    return {p:np.concatenate([b.outputs[p] for b in blocks]) for p in blocks[0].outputs}

def digests(outputs):return {p:sha256(v.astype('<f8').tobytes()).hexdigest() for p,v in outputs.items()}

class PercussionPlanningCacheTests(unittest.TestCase):
    def test_raw_audio_matches_pre_optimization_oracle_across_blocks(self):
        baseline=json.loads((Path(__file__).parent/'fixtures/percussion-planning-baseline.json').read_text())
        environment=dict(system=platform.system(),release=platform.release(),machine=platform.machine(),numpy=np.__version__,scipy=scipy.__version__)
        for kind in ('acoustic','legacy'):
            for size in (17,257,2048):
                with self.subTest(kind=kind,size=size):
                    output=render(kind,size);expected=baseline['paths'][kind]
                    for port,values in output.items():
                        # Full PCM stays exact on every platform; raw hashes also
                        # enforce every float bit in the original numerical environment.
                        if environment==baseline['rawHashEnvironment']:
                            self.assertEqual(sha256(values.astype('<f8').tobytes()).hexdigest(),expected['rawSha256'][port])
                        self.assertEqual(sha256(np.rint(values*32767).astype('<i2').tobytes()).hexdigest(),expected['pcmSha256'][port])
    def test_profiles_and_spans_are_not_resolved_again_in_later_blocks(self):
        for kind in ('acoustic','legacy'):
            with self.subTest(kind=kind),patch.object(models,'cymbal_voice_span',wraps=models.cymbal_voice_span) as spans:
                v=voice(kind);state=v.block_state(events(),3600)
                from submediant.audio_component import AudioBlock
                try:
                    v.process_block(events(),{},AudioBlock(0,600,3600),state);count=spans.call_count
                    self.assertEqual(count,2)
                    for start in (600,1200,1800,2400,3000):v.process_block(events(),{},AudioBlock(start,600,3600),state)
                    self.assertEqual(spans.call_count,count)
                finally:v.release_block_state(state)
            # Each fresh render owns its own cache and produces the same waveform.
            self.assertEqual(digests(render(kind,257)),digests(render(kind,257)))

if __name__=='__main__':unittest.main()
