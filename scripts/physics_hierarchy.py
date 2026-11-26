"""Audit generated physics models without changing their playback or acceptance."""
import argparse,json
from pathlib import Path
from hashlib import sha256
from dataclasses import asdict
from submediant.component_model import require
from submediant.instrument_candidate import InstrumentCandidate
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.ukulele_profile import UkuleleProfile
from submediant.sonic_model import SonicModel

ROOT=Path(__file__).resolve().parents[1]


def read(path):return json.loads(path.read_text())
def pin(path):return dict(path=str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),sha256=sha256(path.read_bytes()).hexdigest())


def string_parameters(model):
    return dict(pluck_fraction=dict(value=model.pluck_fraction,unit='fraction of each speaking length',meaning='triangular initial displacement apex'),
        fundamental_t60_seconds=dict(value=model.fundamental_t60_seconds,unit='s',meaning='effective fundamental decay'),
        damping_slope=dict(value=model.damping_slope,unit='dimensionless',meaning='coefficient of n²-1 in modal decay-rate law'))


def describe(model):
    if isinstance(model,GuitarPhysicsModel):
        return dict(structural_family='plucked-string',excitation='triangular-release-from-rest',resonator='harmonic-string',
            damping='T60_n=T60_1/(1+slope*(n*n-1))',observation='finite-aperture-normalized-magnetic-velocity',downstream='finite-electrical-lowpass',
            common_parameters=string_parameters(model),distinct_parameters=dict(pickup_fraction=model.pickup_fraction,pickup_width=model.pickup_width,
                electrical_tau_seconds=model.electrical_tau_seconds,output_scale=model.output_scale),
            handling=model.handling is not None,qualification=model.qualification)
    if isinstance(model,UkuleleProfile):
        return dict(structural_family='plucked-string',excitation='triangular-release-from-rest-with-gaussian-spatial-smoothing',resonator='harmonic-string',
            damping='T60_n=T60_1/(1+slope*(n*n-1))',observation='normalized-endpoint-force-proxy',downstream='one-way-L1-body-filter',
            common_parameters=string_parameters(model),distinct_parameters=dict(contact_width=model.contact_width,force_scale=model.force_scale,
                body_modes=[asdict(m) for m in model.body_modes]),handling=False,qualification=model.qualification)
    require(isinstance(model,SonicModel),'Only physics-generated model families belong in this audit')
    notes=model.notes
    return dict(structural_family='struck-bar',excitation='finite-normalized-contact-pulse',resonator='signed-inharmonic-modal-bank',
        damping='per-note-per-mode-effective-T60',observation='effective-recording-domain-modal-weights',downstream='none',
        common_parameters={},distinct_parameters=dict(pitch_count=len(notes),pitches=[n.pitch for n in notes],
            contact_tau_seconds=[n.response.contact_tau_seconds for n in notes],
            first_note_modes=[asdict(m) for m in notes[0].response.modes]),handling=False,
        qualification=notes[0].response.evidence)


def audit(output,extras=()):
    require(not output.exists(),'Preserve existing hierarchy audit; choose a new output')
    rows=[];missing=[]
    cedar=ROOT/'src/submediant/data/cedar/effective-v1.json';data=read(cedar)
    rows.append(dict(id='cedar-current',deployment='native-current',evidence_status='user-accepted effective fit; handling/coupling authored',
        source=pin(cedar),identity=data['source_candidate'],mechanisms=describe(GuitarPhysicsModel.parse(data['model'])),
        resonance=True,output_gain=data['output_gain'],physical_dimensions='unknown'))
    uke=ROOT/'src/submediant/data/ukulele/effective-v1.json'
    from submediant.instrument_candidate import parse_ukulele_profile
    model=parse_ukulele_profile(read(uke)['profile'])
    rows.append(dict(id='ukulele-current',deployment='native-current',evidence_status='authored physics prior; packaged file explicitly says not fitted',
        source=pin(uke),identity=model.identity,mechanisms=describe(model),resonance=False,physical_dimensions='unknown'))
    marimba=ROOT/'src/submediant/data/marimba/register-v2.json';data=read(marimba);model=SonicModel.parse(json.dumps(data['model']))
    rows.append(dict(id='marimba-current',deployment='native-current',evidence_status='user-accepted effective register fit',
        source=pin(marimba),identity=model.identity,mechanisms=describe(model),resonance=False,physical_dimensions='geometry-informed, dimensions not identified'))
    xylo=ROOT/'src/submediant/data/xylophone/effective-tilt-v2.json';data=read(xylo)
    rows.append(dict(id='xylophone-current',deployment='native-current',evidence_status='accepted empirical-tilt fit compiled to pinned integer VM recipes',
        source=pin(xylo),identity=data['parameterIdentity'],mechanisms=dict(structural_family='struck-bar',excitation='compiled-contact-filter',
            resonator='compiled-modal-VM-bank',damping='effective-fitted-modal-T60',observation='effective-modal-weights-with-empirical-tilt',downstream='compiled-recipe',
            common_parameters={},distinct_parameters=data['parameters'],qualification=data['qualification']),resonance=False,
        physical_dimensions='unknown; compiler recipe is not recovered bar geometry'))
    paths=[ROOT/'build/cedar-two-path-v1/scratch-fit/candidate.json',ROOT/'build/solid-guitar-v1/scratch-fit/candidate.json',
        ROOT/'build/solid-guitar-v1/inherited-fit/candidate.json',ROOT/'build/unified-modeler-ukulele-v2/candidate.json',*extras]
    for path in dict.fromkeys(paths):
        if not path.exists():missing.append(str(path));continue
        candidate=InstrumentCandidate.parse(path.read_text())
        if not isinstance(candidate.model,(GuitarPhysicsModel,UkuleleProfile,SonicModel)):
            raise ValueError('Hand-authored recipe candidate is not a physics parent: '+str(path))
        analysis=path.with_name('analysis.json');report=read(analysis) if analysis.exists() else {}
        fit=report.get('fit') or {}
        rows.append(dict(id=str(path.parent.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path.parent),deployment='experimental-artifact',
            evidence_status='not automatically accepted or independent merely because generated',source=pin(path),identity=candidate.identity,
            mechanisms=describe(candidate.model),resonance=candidate.resonance is not None,physical_dimensions='unknown unless separate verified evidence',
            fit={k:fit[k] for k in ('method','status','baseline_loss','selected_training_loss','bound_contacts','termination') if k in fit},
            evaluation_rows=sum(r['entry']['role']=='evaluation' for r in report.get('comparisons',[]))))
    selection=ROOT/'build/ukulele-fit-v1/selection.json'
    if selection.exists():
        data=read(selection);selected=data['selected'];model=parse_ukulele_profile(data['candidates'][selected]['profile'])
        rows.append(dict(id='ukulele-study-selected-'+selected,deployment='study-selection-not-packaged',evidence_status='selected in historical calibration; later study decisions require reconciliation before promotion',
            source=pin(selection),identity=model.identity,mechanisms=describe(model),resonance=False,physical_dimensions='unknown'))
    for row in rows:
        key=row['id'];family=row['mechanisms']['structural_family']
        if key in ('cedar-current','marimba-current','xylophone-current'):
            row['evidence_basis']=['audio-calibrated effective parameters','authored physical/observation assumptions']
        elif key.startswith('ukulele-study-selected-') or row.get('fit',{}).get('status')=='calibrated-development':
            row['evidence_basis']=['audio-calibrated experimental parameters']
        else:row['evidence_basis']=['authored physics prior or unresolved artifact provenance; inspect source study']
        row['measured_geometry_available']=False
        if key=='xylophone-current':row['backend']='pinned integer Wiggle modal VM'
        elif family=='struck-bar':row['backend']='floating effective struck-bar response'
        elif row['mechanisms']['observation']=='normalized-endpoint-force-proxy':row['backend']='floating endpoint-force string plus one-way body'
        else:row['backend']='floating normalized magnetic-velocity string'
        row['performance_capabilities']=(['plucks','expanded up/down strums','phase-following bends/slides','authored receiver availability'] if key=='cedar-current'
            else ['plucks','expanded up/down strums; ordinary-note candidate contract'] if family=='plucked-string'
            else ['strikes','complete natural rings; exact-pitch inventory'])
    report=dict(format='submediant.physics-hierarchy-audit' ,version=1,scope='metadata/profile audit only; no corpus reads, refit, acceptance or playback changes',models=rows,missing_artifacts=missing,
        shared_mechanisms=[dict(family='plucked-string',members=[r['id'] for r in rows if r['mechanisms']['structural_family']=='plucked-string'],
            established=['harmonic modes','triangular initial displacement','same modal damping-law form'],
            not_established=['shared numeric defaults','measured tension, length or density','shared gain units','shared body/pickup observation']),
            dict(family='struck-bar',members=[r['id'] for r in rows if r['mechanisms']['structural_family']=='struck-bar'],
                established=['finite contact excitation','inharmonic modal responses','finite modal decay'],
                not_established=['identical compiler arithmetic','shared geometry/material parameters','shared fitted modal ratios'])],
        misleading_matches=['ukulele contact_width is Gaussian spatial smoothing; guitar pickup_width is observation aperture; bar contact_tau_seconds is temporal contact',
            'ukulele force_scale and guitar output_scale have different normalization and observation meanings',
            'multiple candidates from one specimen or inherited seed are not independent evidence',
            'solid-body fits hitting pickup-width bounds are evidence to investigate, not parent defaults'],
        migration_gates=['Keep generated candidates unparented until accepted','Resolve parent specifications to immutable snapshots',
            'First extraction preserves current PCM/identities; changing compiler math is a separate versioned experiment',
            'Compare constrained shared fits with separate fits on locked evaluation groups before sharing numeric values',
            'Reconcile fitted ukulele releases with the packaged prior before replacing it'])
    output.mkdir(parents=True);(output/'audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(output/'audit.json')
    for row in rows:print(row['id']+': '+row['mechanisms']['structural_family']+' / '+row['deployment']+' / '+row['evidence_status'])


def extract_magnetic(output):
    from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,FAMILY
    from submediant.instrument_description import canonical_json
    require(not output.exists(),'Preserve existing template extraction')
    paths=[ROOT/'src/submediant/data/cedar/effective-v1.json',ROOT/'build/cedar-two-path-v1/scratch-fit/candidate.json',
        ROOT/'build/solid-guitar-v1/scratch-fit/candidate.json',ROOT/'build/solid-guitar-v1/inherited-fit/candidate.json']
    originals=[]
    for path in paths:
        data=read(path)
        model=GuitarPhysicsModel.parse(data['model']) if data.get('format')=='submediant.accepted-cedar' else InstrumentCandidate.parse(path.read_text()).model
        require(isinstance(model,GuitarPhysicsModel),'Expected magnetic-string model')
        originals.append((path,model))
    # These equal values were fixed by the experiment, not learned across instruments.
    shared={key:originals[0][1].payload()[key] for key in ('mode_count','output_scale','release_frames')}
    require(all(all(model.payload()[key]==value for key,value in shared.items()) for path,model in originals),'Shared experiment settings diverged; do not silently infer a new parent')
    parent=PhysicalModelTemplate('normalized-magnetic-string-v1',FAMILY,canonical_json(shared),
        'Common structural magnetic-string contract. These three values are shared fixed experiment settings, not learned or measured physical constants. Every fitted tonal value remains an explicit child override.')
    output.mkdir(parents=True);(output/'parent.json').write_text(parent.to_json()+'\n');rows=[]
    for i,(path,model) in enumerate(originals):
        child=TemplateDerivation(parent.identity,canonical_json({k:v for k,v in model.payload().items() if k not in shared}),
            'Exact extraction from existing generated profile; no fitting or acceptance decision')
        restored=child.resolve(parent);require(restored.payload()==model.payload(),'Template extraction changed executable profile')
        stem=('cedar-current','cedar-scratch','solid-scratch','solid-inherited')[i]
        (output/(stem+'-derivation.json')).write_text(child.to_json()+'\n')
        (output/(stem+'-resolved.json')).write_text(canonical_json(restored.payload())+'\n')
        rows.append(dict(id=stem,source=pin(path),resolved_profile_sha256=sha256(canonical_json(restored.payload()).encode()).hexdigest(),exact_parameter_reconstruction=True))
    (output/'lineage.json').write_text(json.dumps(dict(parent_identity=parent.identity,models=rows,
        scope='Tonal profile and optional handling only. Native gain, resonance and availability remain owned by the existing Cedar release. Historical candidate/request identities are not rewritten.',
        playback='Uses resolved model only; no live template lookup',numeric_parent_learned=False),indent=2)+'\n')
    print(output/'lineage.json')


def resolve(parent_path,derivation_path,output):
    from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,resolved_payload
    from submediant.instrument_description import canonical_json
    parent=PhysicalModelTemplate.parse(parent_path.read_text());child=TemplateDerivation.parse(derivation_path.read_text())
    model=child.resolve(parent)
    with output.open('x') as stream:stream.write(canonical_json(resolved_payload(model))+'\n')
    print(output)


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('parameterize');p.add_argument('output',type=Path);p.add_argument('candidates',type=Path,nargs='+')
    p=sub.add_parser('verify-parameterization');p.add_argument('study',type=Path);p.add_argument('output',type=Path)
    p=sub.add_parser('audit');p.add_argument('output',type=Path);p.add_argument('--candidate',type=Path,action='append',default=[])
    sub.add_parser('extract-magnetic').add_argument('output',type=Path)
    sub.add_parser('extract-bars').add_argument('output',type=Path)
    p=sub.add_parser('audition-bar');p.add_argument('resolved',type=Path);p.add_argument('output',type=Path)
    sub.add_parser('reconcile-ukulele').add_argument('output',type=Path)
    p=sub.add_parser('resolve');p.add_argument('parent',type=Path);p.add_argument('derivation',type=Path);p.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.action=='parameterize':
        from scripts.parameterized_parent_study import parameterize
        parameterize(args.candidates,args.output)
    elif args.action=='verify-parameterization':
        from scripts.parameterized_parent_study import verify
        verify(args.study,args.output)
    elif args.action=='audit':audit(args.output,tuple(p.resolve() for p in args.candidate))
    elif args.action=='extract-magnetic':extract_magnetic(args.output)
    elif args.action=='extract-bars':
        from scripts.bar_hierarchy import extract
        extract(args.output)
    elif args.action=='audition-bar':
        from scripts.bar_hierarchy import audition
        audition(args.resolved,args.output)
    elif args.action=='reconcile-ukulele':
        from scripts.ukulele_hierarchy import reconcile
        reconcile(args.output)
    else:resolve(args.parent,args.derivation,args.output)
