"""Explicit slow check: flat cello WAV pin, same-gain shaped minute and note fill."""
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
import json,numpy as np
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.bowed_performance import BowedInterpretationOptions,BowedPerformer,BowedNote,BowTechnique
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.bowed_equipment import CelloDefinition
from submediant.phrase_directions import BeatClock
from submediant.bowed_dsp import BowedStringAudio
class FlatConfig(EquipmentStudioConfig):
 def get_bowed_interpretation_options(self):return replace(super().get_bowed_interpretation_options(),amplitude_shape=BowAmplitudeShape.flat())
Path('build/bowed-amplitude').mkdir(parents=True,exist_ok=True)
song=MusicalSong.load('examples/performance/grain-and-ember.song.json');studio=EquipmentStudioDefinition.load('studios/cello-room.equipment.json');binding=PerformanceBinding.load('examples/performance/grain-and-ember.binding.json')
with EquipmentStudio(studio,FlatConfig).session(song,binding).export('build/bowed-amplitude/grain-flat.wav') as result:
 pin=json.loads(Path('tests/fixtures/cello-amplitude-baseline.json').read_text())
 assert result.wav_sha256==pin['wavSha256'],'Flat shape changed the pre-amplitude waveform pin'
 if Path('build/bowed-amplitude/before.wav').exists(): assert result.wav==Path('build/bowed-amplitude/before.wav').read_bytes()
 print('Full pre-amplitude minute: flat reproduction WAV exact.',flush=True)
with EquipmentStudio(studio).session(song,binding).export('build/bowed-amplitude/grain-shaped.wav') as result:print('Shaped minute',result.wav_sha256,flush=True)
d=CelloDefinition('c','Cello');n=BowedNote('hold',0,60000,50,.65,'melody',bow=BowTechnique(string='string-2'))
notes=BowedPerformer(BowedInterpretationOptions()).resolve(d,(n,),(),BeatClock(120));x=BowedStringAudio(d,d.strings[1]).process(notes,{},84000).outputs['pitched']
a=float(np.sqrt(np.mean(x[12000:18000]**2)));b=float(np.sqrt(np.mean(x[48000:54000]**2)))
report=dict(earlyRms=a,lateRms=b,lateRelativeDb=float(20*np.log10(b/a)),flatReproducesPriorWav=True,priorWavSha256='739a4562336fc6dfe8cea14b7e5de48f4cb0c4931d8ef7440feaf0df7cc96304')
Path('build/bowed-amplitude/after-envelope.json').write_text(json.dumps(report,indent=2)+'\n');print(report)

# Composition diagnostics complement the scalar fill probe; no reference audio.
from pyiv import get_injector
from submediant.spectral_energy import BandAnalysisConfig,BandEnergyAnalyzer
analyzer=get_injector(BandAnalysisConfig()).inject(BandEnergyAnalyzer)
for name in ('grain-flat','grain-shaped'):
 analysis=analyzer.analyze_wav(Path('build/bowed-amplitude')/(name+'.wav'))
 Path('build/bowed-amplitude',name+'.bands.json').write_text(json.dumps(analysis.report(),indent=2,allow_nan=False)+'\n')
print('Eleven-band energy-share diagnostics written for the original flat/shaped composition.')
