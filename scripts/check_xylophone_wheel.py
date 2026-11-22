"""Smoke-test a built wheel in isolation, with research and Pillow forbidden."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def child(root):
    root=root.resolve()
    import importlib.abc
    class NoResearch(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname=='PIL' or fullname.startswith('PIL.') or fullname in (
                'submediant.reference_audio','submediant.mallet_response_graph',
                'submediant.mallet_transfer_study','submediant.fitted_mallet_bridge',
                'submediant.xylophone_fitting'):
                raise AssertionError('Audio runtime imported optional research/video: '+fullname)
    sys.meta_path.insert(0,NoResearch())
    sys.path.insert(0,str(root))
    import submediant
    assert Path(submediant.__file__).resolve().is_relative_to(root)
    from submediant import EquipmentStudio,EquipmentStudioDefinition
    from submediant.performance_model import MusicalSong,MusicalPart,Note,PerformanceBinding,PartAssignment
    from submediant.component_model import InstrumentFamily
    from submediant.xylophone_profile import DEFAULT_XYLOPHONE_PROFILE
    assert len(DEFAULT_XYLOPHONE_PROFILE.hits)==38
    song=MusicalSong('Installed wheel',1200,(MusicalPart('part',InstrumentFamily.PERCUSSION,
        (Note('hit',0,240,65,.7,'bar-65'),)),))
    binding=PerformanceBinding((PartAssignment('part','xylo'),))
    hashes=[]
    for mallet in ('hardrubber','rosewood'):
        definition=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,
            id='wheel',devices=[dict(id='xylo',label='Xylophone',kind='xylophone',mallet=mallet),
            dict(id='mix',label='Master',kind='mixer',gain=1)],
            connections=[dict(source=['xylo','out'],target=['mix','in'],gain=1)],master=['mix','out']))
        session=EquipmentStudio(definition).session(song,binding)
        with session.export(root/f'{mallet}.wav') as result:
            assert result.frames>song.duration_frames
            hashes.append(result.wav_sha256)
    assert hashes[0]!=hashes[1]
    print('Installed wheel: both mallets render; 38 recipes present; research/Pillow imports forbidden.')


def check(wheel):
    wheel=wheel.resolve()
    with tempfile.TemporaryDirectory(prefix='submediant-wheel-') as directory:
        root=Path(directory)
        with zipfile.ZipFile(wheel) as archive:archive.extractall(root)
        subprocess.run([sys.executable,'-I',str(Path(__file__).resolve()),'child',str(root)],
                       cwd=root,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('check','child'));parser.add_argument('path',type=Path)
    args=parser.parse_args()
    (check if args.action=='check' else child)(args.path)
