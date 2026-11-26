"""Smoke-test a built wheel in isolation, with research and Pillow forbidden."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def child(root,first='equipment'):
    root=root.resolve()
    import importlib.abc
    class NoResearch(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname=='PIL' or fullname.startswith('PIL.') or fullname in (
                'submediant.reference_audio','submediant.mallet_response_graph',
                'submediant.mallet_transfer_study','submediant.fitted_mallet_bridge',
                'submediant.xylophone_fitting','submediant.bar_geometry','submediant.bar_auto_modeler',
                'submediant.marimba_reference','submediant.register_bar_model',
                'submediant.physical_modeler','submediant.guitar_modeling','soundfile'):
                raise AssertionError('Audio runtime imported optional research/video: '+fullname)
    sys.meta_path.insert(0,NoResearch())
    sys.path.insert(0,str(root))
    import importlib
    importlib.import_module('submediant.sonic_model' if first=='sonic' else 'submediant.equipment_studio')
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
    from submediant.marimba_profile import load_marimba_profile
    assert len(load_marimba_profile().pins)==24
    definition=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,
        id='marimba-wheel',devices=[dict(id='xylo',label='Marimba',kind='marimba'),
        dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['xylo','out'],target=['mix','in'],gain=1)],master=['mix','out']))
    with EquipmentStudio(definition).session(song,binding).export(root/'marimba.wav') as result:
        assert result.frames>song.duration_frames and result.wav_sha256 not in hashes
    assert load_marimba_profile().id=='effective-marimba-register-v2'
    assert [p.name for p in (root/'submediant/data/marimba').glob('*.json')]==['register-v2.json']
    from dataclasses import replace
    from submediant.ukulele_profile import load_ukulele_profile
    assert load_ukulele_profile().tuning==(67,60,64,69)
    uke=replace(song,parts=(MusicalPart('part',InstrumentFamily.STRING,(Note('pluck',0,240,67,.7,'string-1'),)),))
    definition=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,
        id='ukulele-wheel',devices=[dict(id='xylo',label='Ukulele',kind='ukulele'),dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['xylo','out'],target=['mix','in'],gain=1)],master=['mix','out']))
    with EquipmentStudio(definition).session(uke,binding).export(root/'ukulele.wav') as result:
        assert result.frames>uke.duration_frames
    cedar=replace(uke,parts=(MusicalPart('part',InstrumentFamily.STRING,(Note('pluck',0,240,45,.7,'string-1'),)),))
    definition=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,
        id='cedar-wheel',devices=[dict(id='xylo',label='Cedar',kind='cedar-electric-guitar'),dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['xylo','out'],target=['mix','in'],gain=1)],master=['mix','out']))
    with EquipmentStudio(definition).session(cedar,binding).export(root/'cedar.wav') as result:
        assert result.frames>cedar.duration_frames
    print('Installed wheel: Cedar physical guitar plus xylophone, marimba and ukulele render; packaged profiles present; research/Pillow imports forbidden.')


def check(wheel):
    wheel=wheel.resolve()
    with tempfile.TemporaryDirectory(prefix='submediant-wheel-') as directory:
        root=Path(directory)
        with zipfile.ZipFile(wheel) as archive:archive.extractall(root)
        for first in ('equipment','sonic'):
            subprocess.run([sys.executable,'-I',str(Path(__file__).resolve()),'child',str(root),'--first',first],
                           cwd=root,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('check','child'));parser.add_argument('path',type=Path)
    parser.add_argument('--first',choices=('equipment','sonic'),default='equipment')
    args=parser.parse_args()
    if args.action=='check':check(args.path)
    else:child(args.path,args.first)
