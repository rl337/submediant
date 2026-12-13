"""Registered bottle/liquid/fill matrix with explicitly air-only previews."""
import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import zipfile

import numpy as np
from scipy import signal
from pyiv import get_injector

from scripts import luthier_vessel_study as base
from submediant.component_model import RATE, identity, require, record, integer
from submediant.luthier_vessels import GlassBottle, VesselStudyOptions, VesselStudyRenderer, vessel_catalog
from submediant.vessel_liquids import (
    LiquidMatrixConfig, LiquidMatrixBuilder, LiquidMatrixOptions, FilledAirOptions,
    FilledAirResolver, FilledGlassBottle, LiquidFill, LiquidMatrixCondition,
    reference_liquids, parse_liquid,
)

SOURCES=(*base.SOURCES,'src/submediant/vessel_liquids.py','scripts/luthier_liquid_matrix.py')
PENDING=('wall-added-mass','liquid-viscous-damping','free-surface-sloshing',
         'liquid-impact-and-bubbles','wind-feedback','temperature-interpolation')


def payload(condition):
    return dict(id=condition.id,series=condition.series,bottle=base.payload(condition.state.bottle),
                fill=asdict(condition.state.fill))


def restore(raw):
    require(isinstance(raw,dict),'Expected matrix condition')
    record(raw,('id','series','bottle','fill'))
    require(isinstance(raw['fill'],dict),'Expected fill record')
    record(raw['fill'],('liquid','volume_m3'))
    liquid=None if raw['fill']['liquid'] is None else parse_liquid(raw['fill']['liquid'])
    return LiquidMatrixCondition(raw['id'],raw['series'],FilledGlassBottle(
        base.restore(raw['bottle']),LiquidFill(liquid,raw['fill']['volume_m3'])))


def selected_config(p):
    class Selected(LiquidMatrixConfig):
        def get_options(self):return VesselStudyOptions(**p['rendererOptions'])
        def get_matrix_options(self):return LiquidMatrixOptions(**p['matrixOptions'])
        def get_filled_air_options(self):return FilledAirOptions(**p['resolverOptions'])
    return Selected()


def register(out,seed=337):
    integer(seed,0,2**32-1,'preview seed')
    out=base.run_path(out);require(not out.exists(),'Use a new liquid-matrix run directory')
    injector=get_injector(LiquidMatrixConfig())
    builder=injector.inject(LiquidMatrixBuilder)
    bottles=tuple(b for b in vessel_catalog() if isinstance(b,GlassBottle))
    liquids=reference_liquids();conditions=builder.build(bottles,liquids)
    p=dict(format='submediant.luthier-vessels',version=1,experimentType='liquid-property-matrix',
        createdUtc=datetime.now(timezone.utc).isoformat(),owner='Luthier',
        purpose='Reusable liquid/load parameterization and bottle x liquid x fill matrix',
        producerCommand=['scripts/instrument_study.py','luthier','liquid-matrix','register',str(out),'--seed',str(seed)],
        retention=dict(decision='retained evidence',reason='First liquid definitions, controlled-viscosity matrix and capability boundary'),
        matrixOptions=asdict(builder.options),resolverOptions=asdict(builder.resolver.options),
        rendererOptions=asdict(injector.inject(VesselStudyRenderer).options),
        referenceLiquids=[asdict(liquid) for liquid in liquids],conditions=[payload(row) for row in conditions],
        previewSeed=seed,previewDriveSeconds=4,
        airConditions=dict(temperature_c=20.,pressure_pa=101325.,
            qualification='Shared authored ambient conditions; sound speed inherited explicitly from each cavity. No temperature interpolation.'),
        conventions=dict(density='kg/m3',dynamicViscosity='Pa s; kinematic viscosity is derived as mu/rho',
            surfaceTension='N/m against air; not liquid-liquid interfacial tension',
            propertyTemperature='degrees C, a snapshot rather than an interpolation law',
            volume='m3; fill fractions refer to nominal labelled bottle capacity, not brim volume or liquid height',
            zeroFill='Canonical empty load with no liquid identity',
            reference='Published property references; not acoustically measured study specimens'),
        capabilities=dict(implemented=['displaced-air-volume','liquid-mass-bookkeeping','derived-kinematic-viscosity'],
            pending=PENDING,preview='Air-only impulse and passive turbulent-drive responses. Equal fill gives identical acoustics across liquids.'),
        limits=['Nominal and brimful capacities differ. Empty acoustic volume is inherited from the earlier approximate bottle definition.',
                '75% nominal fill is a study envelope, not verified neck clearance. Internal volume-height profiles remain unknown.',
                'Density, viscosity and surface tension do not modify glass modes or T60 in this adapter.',
                'Hypothetical viscosity-only controls are not real formulations. No fitting, acoustic acceptance or cave replacement.'],
        budget=dict(maxConditions=builder.options.max_conditions,maxUniqueAirStates=32,maxPreviewFrames=10*RATE),
        objective='Deterministic parameter resolution, units, neutral parity and declared acoustic invariance; no optimizer or reference-audio score',
        roles=dict(training=[],evaluation=[],reserved=[],references='Published property tables; no audio/media downloaded'),
        sourceFiles={name:base.digest(base.ROOT/name) for name in SOURCES},environment=base.environment())
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as archive:
        for name in SOURCES:archive.writestr(name,(base.ROOT/name).read_bytes())
    base.save(out/'protocol.json',p)
    base.save(out/'registered.json',dict(protocolSha256=base.digest(out/'protocol.json'),
        sourceArchiveSha256=base.digest(out/'source.zip')))
    return out


def acoustic_key(cavity,p,renderer,drive_hash):
    # Include complete acoustic inputs and implementation/options, not liquid labels.
    return identity(dict(cavity=cavity,airConditions=p['airConditions'],sampleRate=RATE,
        renderer=renderer.implementation_id,options=renderer.options,driveSha256=drive_hash,
        previewDriveSeconds=p['previewDriveSeconds']))


def run(out):
    out=base.run_path(out);p=base.protocol(out)
    require(p.get('experimentType')=='liquid-property-matrix','Wrong experiment command')
    require(p['environment']==base.environment(),'Registered environment changed')
    for name,pin in p['sourceFiles'].items():
        require(name in SOURCES and base.digest(base.ROOT/name)==pin,'Registered source changed: '+name)
    conditions=tuple(restore(raw) for raw in p['conditions'])
    require(0<len(conditions)<=p['budget']['maxConditions'],'Invalid matrix budget')
    require(len({row.id for row in conditions})==len(conditions),'Duplicate condition IDs')
    injector=get_injector(selected_config(p));resolver=injector.inject(FilledAirResolver)
    renderer=injector.inject(VesselStudyRenderer)
    bottles=tuple(row.state.bottle for row in conditions if row.series=='empty')
    liquids=tuple(parse_liquid(raw) for raw in p['referenceLiquids'])
    rebuilt=injector.inject(LiquidMatrixBuilder).build(bottles,liquids)
    require(identity([payload(row) for row in rebuilt])==identity(p['conditions']),
            'Frozen condition inventory disagrees with registered definitions or axes')
    base.save(out/'started.json',dict(startedUtc=datetime.now(timezone.utc).isoformat()))
    count=round(p['previewDriveSeconds']*RATE)
    require(0<count<=p['budget']['maxPreviewFrames'],'Preview drive exceeds budget')
    t=np.arange(count)/RATE
    wind=base.rng(p['previewSeed'],'liquid-matrix-shared-air-drive').standard_normal(count)
    wind=signal.sosfilt(signal.butter(2,1800,fs=RATE,output='sos'),wind)
    wind*=.0015*np.minimum(t/.5,1)*np.minimum((p['previewDriveSeconds']-t)/.5,1)
    drive_hash=sha256(wind.astype('<f8').tobytes()).hexdigest()
    impulse=np.zeros(RATE);impulse[0]=1
    groups={};rows=[];clips={}
    for condition in conditions:
        state=condition.state;cavity=resolver.resolve(state)
        key=acoustic_key(cavity,p,renderer,drive_hash)
        if key not in groups:
            require(len(groups)<p['budget']['maxUniqueAirStates'],'Too many distinct air states')
            group='air-'+str(len(groups)+1).zfill(2)
            groups[key]=dict(id=group,acousticIdentity=key,cavity=asdict(cavity),
                impulse='audio/'+group+'-impulse.wav',wind='audio/'+group+'-wind.wav')
            clips[group+'-impulse']=renderer.response((cavity.mode(),),impulse)
            clips[group+'-wind']=renderer.response((cavity.mode(),),wind)
        liquid=state.fill.liquid
        rows.append(dict(id=condition.id,series=condition.series,bottleId=state.bottle.id,
            bottleLabel=state.bottle.label,liquidId=None if liquid is None else liquid.id,
            liquidLabel='Empty baseline' if liquid is None else liquid.label,
            nominalCapacityMl=state.bottle.nominal_capacity_ml,nominalFillFraction=state.nominal_fill_fraction,
            liquidVolumeMl=state.fill.volume_m3*1e6,liquidMassKg=state.fill.mass_kg,
            densityKgM3=None if liquid is None else liquid.density_kg_m3,
            dynamicViscosityPaS=None if liquid is None else liquid.dynamic_viscosity_pa_s,
            kinematicViscosityM2S=None if liquid is None else liquid.kinematic_viscosity_m2_s,
            surfaceTensionNM=None if liquid is None else liquid.surface_tension_n_m,
            propertyTemperatureC=None if liquid is None else liquid.temperature_c,
            remainingAirMl=cavity.air_volume_m3*1e6,airFrequencyHz=cavity.frequency_hz,
            previewGroup=groups[key]['id'],acousticIdentity=key,neckClearanceVerified=False,
            pendingMechanisms=list(p['capabilities']['pending'])))
    # One common gain; viscosity does not manufacture different output files.
    gain=min(1.,.85/max(float(np.max(abs(values))) for values in clips.values()))
    (out/'audio').mkdir()
    for name,values in clips.items():base.pcm16(out/'audio'/(name+'.wav'),values,gain)
    require(set(row['previewGroup'] for row in rows)==set(group['id'] for group in groups.values()),
            'Preview group coverage is incomplete')
    base.save(out/'definitions.json',dict(format='submediant.bottle-liquid-definitions',version=1,
        referenceLiquids=p['referenceLiquids'],conditions=p['conditions'],matrixOptions=p['matrixOptions'],
        resolverOptions=p['resolverOptions'],conventions=p['conventions'],airConditions=p['airConditions'],
        capabilities=p['capabilities'],limitations=p['limits']))
    base.save(out/'matrix.json',dict(format='submediant.bottle-liquid-matrix',version=1,
        rows=rows,airGroups=list(groups.values()),capabilities=p['capabilities'],
        conventions=p['conventions'],limitations=p['limits']))
    fields=[key for key in rows[0] if key!='pendingMechanisms']
    with (out/'matrix.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in rows:writer.writerow({key:row[key] for key in fields})
    report=dict(conditionCount=len(rows),seriesCounts={kind:sum(row['series']==kind for row in rows)
        for kind in ('empty','reference-liquid','viscosity-control')},uniqueAirStates=len(groups),
        listeningFiles=len(clips),commonListeningGain=gain,driveSha256=drive_hash,
        resolver=resolver.implementation_id,renderer=renderer.implementation_id,
        identicalResponseGroups={group['id']:[row['id'] for row in rows if row['previewGroup']==group['id']]
            for group in groups.values()},qualification='Reusable property/fill matrix and air-only study; viscosity-dependent sound is pending.')
    base.save(out/'report.json',report)
    page='<!doctype html><meta charset="utf-8"><title>Bottle liquid matrix</title><style>body{margin:32px;background:#10232a;color:#e2eceb;font:16px system-ui}a{color:#a9e5d2}table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #456;text-align:left}th{position:sticky;top:0;background:#19343b}select,button{font:inherit;margin:6px;padding:7px}audio{width:min(700px,100%)}.counterfactual{color:#ffd89a}</style>'
    temperatures=', '.join(f'{value:g}' for value in sorted({row['propertyTemperatureC'] for row in rows if row['propertyTemperatureC'] is not None}))
    page+=f'<h1>Bottle × liquid × fill matrix</h1><p>{len(rows)} parameter conditions · {len(groups)} distinct air states · property temperatures: {temperatures} °C</p><p>This is a reusable parameter matrix. Audio previews model displaced air only. Viscosity, liquid loading, sloshing and liquid impacts are not yet synthesized. Rows sharing an air group use the same preview.</p>'
    page+='<p><a href="matrix.csv">Download CSV</a> · <a href="matrix.json">Matrix JSON</a> · <a href="definitions.json">Complete typed-definition snapshots</a> · <a href="protocol.json">Sources and protocol</a></p>'
    page+='<label>Bottle <select id="bottle"><option value="">All bottles</option>'
    for bottle in dict.fromkeys(row['bottleId'] for row in rows):
        page+=f'<option value="{bottle}">{html.escape(next(r["bottleLabel"] for r in rows if r["bottleId"]==bottle))}</option>'
    page+='</select></label><label>Series <select id="series"><option value="">All series</option><option>empty</option><option>reference-liquid</option><option>viscosity-control</option></select></label><p id="playing">Choose an air-only preview.</p><audio id="player" controls></audio><table><thead><tr><th>Bottle</th><th>Series / liquid</th><th>Fill mL</th><th>Density kg/m³</th><th>Dynamic μ Pa·s</th><th>Surface tension N/m</th><th>Air Hz</th><th>Identical-response group</th></tr></thead><tbody>'
    by_group={group['id']:group for group in groups.values()}
    def display(value):return '—' if value is None else f'{value:.5g}'
    for row in rows:
        group=by_group[row['previewGroup']]
        style='counterfactual' if row['series']=='viscosity-control' else ''
        page+=f'<tr class="{style}" data-bottle="{row["bottleId"]}" data-series="{row["series"]}"><td>{html.escape(row["bottleLabel"])}</td><td>{html.escape(row["series"])}<br>{html.escape(row["liquidLabel"])}</td>'
        for key in ('liquidVolumeMl','densityKgM3','dynamicViscosityPaS','surfaceTensionNM','airFrequencyHz'):
            page+='<td>'+display(row[key])+'</td>'
        page+=f'<td>{group["id"]}<button data-audio="{group["wind"]}">Air drive</button><button data-audio="{group["impulse"]}">Ringdown</button></td></tr>'
    page+='</tbody></table><p>Viscosity-control rows are counterfactual Newtonian properties, not real liquid formulations. Fill percentages use nominal capacity. Neck clearance and internal height profiles are unverified. The inherited glass wall modes are not used in these previews.</p>'
    page+='<script>const player=document.querySelector("#player");for(const b of document.querySelectorAll("button[data-audio]"))b.onclick=()=>{player.src=b.dataset.audio;document.querySelector("#playing").textContent=b.closest("tr").cells[1].textContent+" · "+b.textContent;player.play()};function filter(){for(const row of document.querySelectorAll("tr[data-bottle]"))row.hidden=(bottle.value&&row.dataset.bottle!==bottle.value)||(series.value&&row.dataset.series!==series.value)}const bottle=document.querySelector("#bottle"),series=document.querySelector("#series");bottle.onchange=series.onchange=filter;</script>'
    with (out/'index.html').open('x') as stream:stream.write(page)
    for name,pin in p['sourceFiles'].items():require(base.digest(base.ROOT/name)==pin,'Source changed while rendering')
    files={str(path.relative_to(out)):base.digest(path) for path in sorted(out.rglob('*')) if path.is_file()}
    base.save(out/'.complete.pending.json',dict(files=files,status='liquid matrix complete; air-only previews; no acoustic acceptance'))
    base.audit(out,pending=True)
    os.link(out/'.complete.pending.json',out/'complete.json');(out/'.complete.pending.json').unlink()
    return base.audit(out)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    registration=commands.add_parser('register');registration.add_argument('out',type=Path);registration.add_argument('--seed',type=int,default=337)
    for name in ('run','audit'):commands.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':print(register(a.out,a.seed))
    elif a.action=='run':print(json.dumps(run(a.out),indent=2))
    else:print(json.dumps(base.audit(a.out),indent=2))


if __name__=='__main__':main()
