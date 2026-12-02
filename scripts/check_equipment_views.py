"""Reopen a real retained booth performance and render V1 views with DSP forbidden.

Run: PYTHONPATH=src .venv/bin/python scripts/check_equipment_views.py
Outputs under build/ are disposable. The SVGs embed their provenance/coverage.
Typography qualification in this proof uses installed Menlo on macOS; choose
--font-path explicitly on other platforms and qualify that font/render environment.
"""
from submediant.equipment_representation_model import GraphLayout,ComponentPlot
import argparse
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
from pyiv import get_injector
from submediant.component_model import SignalRef
from submediant.source_takes import SourceTakePackage
from submediant.production_audio import file_hash
from submediant.production_storage import package_path
from submediant.equipment_representation import EquipmentViewRenderer,EquipmentViewConfig,ViewTypographyOptions
from submediant.equipment_representation_model import (RepresentationFamily as F,ViewSize,EquipmentViewRequest as Request,EquipmentViewOptions as Options,RouteOccurrence)
from submediant.performance_execution import PerformanceRenderer
from submediant.performance_spool import SpoolingExecutor
from submediant.source_capture import RecordedSignalCapture
from submediant.mastering import MasteringService


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('build/equipment-views-v1'))
    parser.add_argument('--font-path',default='/System/Library/Fonts/Menlo.ttc')
    args=parser.parse_args();root=Path(__file__).resolve().parents[1];out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    class Config(EquipmentViewConfig):
        def get_typography_options(self):return ViewTypographyOptions(args.font_path)
    renderer=get_injector(Config()).inject(EquipmentViewRenderer)
    with tempfile.TemporaryDirectory(prefix='retained-view-proof-',dir=out) as tmp:
        package=SourceTakePackage(Path(tmp)/'take')
        package.initialize('view-proof',song=root/'examples/performance/padded-booth-guitar.song.json',
                           studio=root/'studios/padded-booth-guitar.equipment.json',binding=root/'examples/performance/padded-booth-guitar.binding.json')
        manifest=package.build()
        before={a.path:file_hash(package_path(package.path,a.path)) for a in manifest.artifacts}
        with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('synthesis')),patch.object(SpoolingExecutor,'render',side_effect=AssertionError('DSP')),\
             patch.object(RecordedSignalCapture,'render',side_effect=AssertionError('recapture')),patch.object(MasteringService,'build',side_effect=AssertionError('mastering')):
            with package.open_view() as result:
                result.copy_wav(out/'booth-reference.wav')
                rig=tuple(Request(d.id,(d.id,),F.SCHEMATIC,ViewSize(1200,500)) for d in result.plan.effective_studio.devices)
                routes=tuple(RouteOccurrence(c.source.device,c.source.port,c.target.device,c.target.port) for c in result.plan.effective_studio.routing)
                views={'schematic':(rig,Options(854,1400),routes)}
                samples=[('schematic',('amp',),F.SCHEMATIC,None,None),('minimal',('amp',),F.MINIMAL,None,None),
                         ('numeric',('amp',),F.NUMERIC,'gain',None),('meter',('mix',),F.METER,None,SignalRef(('mix',),'left')),
                         ('polar',('booth-mic',),F.PLOT,None,None),('face',('amp',),F.FACE,None,None),
                         ('internals',('booth-mic',),F.GRAPH,None,None)]
                for name,path,family,setting,signal in samples:
                    req=Request(name,path,family,ViewSize(3000,3000),setting,signal,plot=ComponentPlot.POLAR if family is F.PLOT else None,graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL) if family is F.GRAPH else None)
                    views['family-'+name]=((req,),Options(854,1200 if family is F.GRAPH else 800 if family is F.PLOT else 600,start_frame=1000,stop_frame=2000),())
                for plot in (ComponentPlot.WAVEFORM,ComponentPlot.SPECTRUM):
                    name=plot.value
                    req=Request(name,('amp',),F.PLOT,ViewSize(1200,1000),signal=SignalRef(('amp',),'out'),plot=plot)
                    views[name]=((req,),Options(854,800,start_frame=1000,stop_frame=2000),())
                views['same-amplifier']=(tuple(Request(name,('amp',),family,ViewSize(1200,600),setting,signal,plot=ComponentPlot.POLAR if family is F.PLOT else None,graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL) if family is F.GRAPH else None)
                    for name,_,family,setting,signal in samples if family in (F.SCHEMATIC,F.MINIMAL,F.NUMERIC,F.FACE)),Options(854,1800),())
                meter=Request('meter',('mix',),F.METER,ViewSize(1000,600),signal=SignalRef(('mix',),'left'))
                for start in (0,24000,90000):
                    views['meter-window-'+str(start)]=((meter,),Options(854,600,start_frame=start,stop_frame=start+1000),())
                reports={}
                for name,(requests,options,routes) in views.items():
                    view=renderer.render(result,requests,options,routes=routes)
                    (out/(name+'.svg')).write_text(view.svg);reports[name]=view.manifest
                (out/'view-manifests.json').write_text(json.dumps(reports,indent=2))
        after={a.path:file_hash(package_path(package.path,a.path)) for a in manifest.artifacts}
        assert before==after
        report=dict(status='passed',zeroAudioExecutions=True,renderId=manifest.render_id,artifactHashesUnchanged=before,views=list(reports))
        (out/'proof.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))


if __name__=='__main__':main()
