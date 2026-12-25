"""REF12. Validate the repository's archival partitions without opening recordings."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.component_model import require


ROOT = Path(__file__).resolve().parents[1]
STUDIES = ROOT/'docs/inspiration'
DRUMS = STUDIES/'drum-synthesis-study'
DIMENSIONS = ROOT/'examples/instruments'


def partition(*groups):
    values = [v for group in groups for v in group]
    require(len(set(values))==len(values),'Overlapping holdouts')
    return sorted(values)


def cello(load, generate):
    report = load(STUDIES/'cello-reference-fit.json')
    require(report['controls']=={'color':7.} and report['windowFrames']==2048,'Cello probe changed')
    partition([report['trainingSeed']], report['validationSeeds'])
    scores = {}
    for label,key,seeds in [('train','trainingCandidates',[337]),('holdout','heldoutCandidates',[991,992,993])]:
        start, end = report[label+'Seconds']
        rows = report[key]
        require(len(rows)==31 and all(start*24000<=r['frame'] and r['frame']+2048<=end*24000
                                     and len(r['features'])==12 for r in rows),'Cello partition changed')
        for stage,color in [('Before',0.),('After',7.)]:
            score = float(np.mean([np.mean(abs(generate(r['midi'],color,seed)-r['features']))
                                   for r in rows for seed in seeds]))
            archived = report[label+stage]
            scores[label+stage] = dict(archived=archived,current=score,delta_db=score-archived)
    return dict(scores=scores,exact=all(abs(r['delta_db'])<=1e-6 for r in scores.values()),
                improves=all(scores[k+'After']['current']<scores[k+'Before']['current']
                             for k in ('train','holdout')))


def percussion(load):
    manifest = load(DRUMS/'reference-files.json')
    files = manifest['files']
    require(all(len({r[i] for r in files})==158 for i in range(3)) and len(files)==158,
            'Duplicate drum reference')
    paths = {r[0] for r in files}
    frozen = load(DRUMS/'validated_cymbals/selection-frozen.json')
    results = load(DRUMS/'validated_cymbals/test-report.json')
    scores = {}
    for name in ('crash','ride'):
        row = results[name]
        require(frozen[name]==dict(cv=row['selection'],selected=row['selected']),'Changed cymbal selection')
        for mic,repeats in [('mid',range(1,5)),('oh',[4])]:
            require(all(f'Samples/{mic}/{name}/{mic}_{name}_{name}_vl{layer}_rr{rr}.flac' in paths
                        for layer in (1,2,3) for rr in repeats),'Missing cymbal control')
            scores[name+'_'+mic] = [row['metrics'][model][mic]['attack_tail_overall_db_mae'][2]
                                   for model in ('fixed',row['selected'])]
    toms = load(DRUMS/'validated_toms/validation.json')
    for name in ('htom','ltom'):
        row = toms[name+'_center']
        require(all(f'Samples/mid/{name}/mid_{name}_center_vl{layer}.flac' in paths
                    for layer in range(1,17)) and row['held']==list(range(2,16,2)),'Changed tom controls')
        scores[name] = [row['MAE_all_attack_decay'][stage][0] for stage in ('gain','both')]
    return dict(counts=dict(Counter(p.split('/')[2] for p in paths)),scores_db=scores)


def violin(load):
    dimensions = load(DIMENSIONS/'violin-dimension-references.json')
    errata = load(DIMENSIONS/'violin-dimension-reference-errata.json')
    require(dimensions['units']=='mm' and errata['catalogueVersion']==dimensions['version'],'Violin units')
    correction, = errata['corrections']
    record, = [r for r in dimensions['records'] if r['id']==correction['record']]
    require(correction['source']==dimensions['sources'][record['source']]
            and correction['field']=='page' and record['page']==correction['original']==4
            and correction['corrected']==5 and correction['printedPage']==43,'Unexpected erratum')
    corrected = dict(record,page=correction['corrected'])
    return dict(length_conventions=dict(Counter(r['lengthConvention'] for r in dimensions['records'])),
                kreisler_pdf_page=corrected['page'],back_over_arch_mm=corrected['bodyLength'])


def bars(load):
    initial = load(STUDIES/'marimba-transfer-v1.protocol.json')
    later = load(STUDIES/'marimba-validation-v1.protocol.json')
    require({r['file']:r['sha256'] for r in initial['sources'].values()}==later['sources'],
            'Different marimba sources')
    require(partition(initial['train'],initial['validation'],initial['test'])==
            partition(later['training'],later['prediction'])==list(range(48,72)),'Marimba partition')
    v1,v2 = [load(STUDIES/f'xylophone-mallet-transfer-v{version}.protocol.json') for version in (1,2)]
    for k in ('mallets','training_pitches','validation_pitches','candidates'):
        require(v1[k]==v2[k],'Changed xylophone development')
    require(partition(v1['training_pitches'],v1['validation_pitches'],v1['test_pitches'],v2['test_pitches'])
            ==list(range(65,96)),'Xylophone partition')
    return dict(marimba_transfer_test=initial['test'],later_train_overlap=sorted(set(initial['test'])&set(later['training'])),
                later_prediction_overlap=sorted(set(initial['test'])&set(later['prediction'])),
                xylophone_first_test=v1['test_pitches'],first_status=v2['prior_trial']['outcome'],
                xylophone_second_test=v2['test_pitches'])


def verify(hashes):
    manifest = sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    require(manifest=='31975cb935952f609d88a1680395d544ff33f7cc5de55e5c9c4851638d8d7454',
            'REF12 source drift')


def main():
    from functools import lru_cache
    from fit_cello_reference import generated

    hashes = {}
    def load(path):
        data = path.read_bytes()
        hashes[str(path.relative_to(ROOT))] = sha256(data).hexdigest()
        return json.loads(data)
    report = dict(percussion=percussion(load),violin=violin(load),bars=bars(load),
                  cello=cello(load,lru_cache(None)(generated)),hashes=hashes)
    verify(hashes)
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))


if __name__=='__main__':
    main()
