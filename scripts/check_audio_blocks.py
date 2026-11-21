#!/usr/bin/env python3
"""Compare block-size variants with frozen short waveform/PCM oracles."""
import argparse,json,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]


def main():
    from submediant.audio_component import BlockOptions
    from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
    from submediant.equipment_model import EquipmentStudioDefinition
    from submediant.performance_model import MusicalSong,PerformanceBinding
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/audio-block-verification')
    args=parser.parse_args();output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((ROOT/'tests/fixtures/audio-history-baseline.json').read_text());report={}
    for room in ('cedar','neon'):
        song=MusicalSong.load(ROOT/'tests/fixtures/guitar-techniques.song.json')
        definition=EquipmentStudioDefinition.load(ROOT/f'studios/{room}-room.equipment.json')
        binding=PerformanceBinding.load(ROOT/f'examples/performance/{room}.binding.json')
        batch=EquipmentStudio(definition).session(song,binding).render()
        assert batch.wav_sha256==frozen[room]['wavSha256']
        variants=[]
        for size in (127,2048,4093):
            class Config(EquipmentStudioConfig):
                def get_block_options(self): return BlockOptions(size)
            with EquipmentStudio(definition,Config).session(song,binding).export(output/f'{room}-{size}.wav') as result:
                assert result.wav==batch.wav,'Block size changed quantized PCM'
                assert result.frames==batch.frames and set(result.signals)==set(batch.signals)
                differences=[]
                for ref,expected in batch.signals.items():
                    maximum=0.;index=0;exact=True
                    for start in range(0,len(expected),65536):
                        values=result.signals[ref][start:start+65536];reference=expected[start:start+65536]
                        error=np.abs(values-reference);local=int(np.argmax(error));exact=exact and np.array_equal(values,reference)
                        if error[local]>maximum: maximum=float(error[local]);index=start+local
                        np.testing.assert_allclose(values,reference,atol=2e-12,rtol=0,err_msg=str(ref))
                    differences.append(dict(signal='/'.join((*ref.path,ref.port)),maxAbsoluteError=maximum,sample=index,exact=exact))
                variants.append(dict(blockFrames=size,wavSha256=result.wav_sha256,pcmExact=True,signals=differences,residentSamples=result.signals.resident_samples))
                print(room,size,'PCM exact','max error',max(d['maxAbsoluteError'] for d in differences),flush=True)
        report[room]=variants
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'verification.json')


if __name__=='__main__': main()
