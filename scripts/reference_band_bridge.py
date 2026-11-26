"""Check PCM provenance and bridge full-domain bands to prior bandwidth scores."""
import argparse,json
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts.reference_band_study import audit,StudyConfig
from scripts.urmp_phrase_study import save,digest
from submediant.frequency_residual import FrequencyResidualAnalyzer

def run(study,out):
    import soundfile as sf
    audit(study)
    if out.exists():raise ValueError('Preserve completed bridge report')
    protocol=json.loads((study/'protocol.json').read_text());tracks=[]
    f=get_injector(StudyConfig()).inject(FrequencyResidualAnalyzer)
    for family in ('violin','viola','cello'):
        paths={n:Path(next(p for p in protocol['inputs'] if p.endswith('/'+family+'/'+n+'.wav'))) for n in ('reference','original','selected')}
        source_report=paths['reference'].parent/'report.json';prior=json.loads(source_report.read_text());waves={};provenance={}
        for name,path in paths.items():
            info=sf.info(path);assert info.samplerate==24000 and info.channels==1 and info.subtype=='PCM_24'
            x,_=sf.read(path);waves[name]=x
            provenance[name]=dict(path=str(path),sha256=digest(path),frames=len(x),subtype=info.subtype,sourceCommonGain=prior['common_headroom'],fades='none; source exports whole fixed-gain excerpt')
        assert len({len(x) for x in waves.values()})==1
        r=f.transform(waves['reference']);weights=f.whole_weights(r);results={}
        for name in ('original','selected'):
            score=f.score(r,f.transform(waves[name]),np.ones(len(f.freq)),weights)['normalized_error_percent']
            expected=prior['results'][name]['whole_phrase']['unfiltered']['normalized_error_percent'];difference=score-expected
            assert abs(difference)<.001,(family,name,difference)
            results[name]=dict(pcmNrmsePercent=score,priorNativeNrmsePercent=expected,differencePercentagePoints=difference)
        tracks.append(dict(family=family,provenance=provenance,results=results));print(family,results,flush=True)
    save(out,dict(studyCompleteSha256=digest(study/'complete.json'),bridge='Same periodic-Hann frame protocol and prior80–10000Hz bandwidth; tolerance0.001 percentage points for PCM24 quantization.',tracks=tracks))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.study,a.output)
