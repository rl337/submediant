"""Registered, mesh-checked f-hole physics; no sample fitting or instrument promotion."""
import argparse
import json
import zipfile
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import special
from pyiv import get_injector
from scripts.luthier_geometry_study import GeometryStudyConfig
from scripts import luthier_body_response_study as prior
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save, digest
from submediant.luthier_fholes import FHoleShape, ApertureSolveOptions, ApertureSolver, CutPlateOptions, CutPlateSolver, analytic_frequencies

ROOT = Path(__file__).resolve().parents[1]


class FHoleStudyConfig(GeometryStudyConfig):
    def get_aperture_options(self): return ApertureSolveOptions()
    def get_plate_options(self): return CutPlateOptions()
    def configure(self):
        super().configure()
        self.register_instance(ApertureSolveOptions, self.get_aperture_options())
        self.register_instance(CutPlateOptions, self.get_plate_options())
        self.register(ApertureSolver, ApertureSolver, singleton=True)
        self.register(CutPlateSolver, CutPlateSolver, singleton=True)


def read(path): return json.loads(path.read_text())


def register(out):
    if out.exists(): raise ValueError('Use a new experiment directory')
    shape = FHoleShape(); out.mkdir(parents=True); files = snapshot()
    with zipfile.ZipFile(out/'source.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for n, b in files.items(): archive.writestr(n, b)
    protocol = dict(version=3, shape=asdict(shape), plate=CutPlateOptions().payload(), aperture=asdict(ApertureSolveOptions()),
        areaReferenceM2=shape.area_reference(), apertureStepsM=[.0015, .001, .00075, .0005], plateStepsM=[.002, .0015, .001, .0008],
        modes=64, fineModes=128, code={n: sha256(b).hexdigest() for n, b in files.items()}, archiveHash=digest(out/'source.zip'), inputs={},
        objective='No recording objective, fitting, or selection. Fixed physical controls and convergence gates before any sonic inference.',
        controls='Uncut plate, paired authored S-slot/eye f-hole approximation, equal-total-area circular pair. Same flat rectangular plate, material, simply supported rim, fixed bridge patches and lateral torque loading.',
        gates=dict(conductanceRelativeChange=.02, complianceRelativeChange=.03, mobilityRelativeChange=.15, modalRelativeChange=.10, modalStaticFraction=.97, cutoffRelativeGap=.005, analyticConductanceError=.04),
        convergenceNorm='Unweighted complex L2 over fixed500log frequencies30–3000Hz; finer/larger-model response norm is denominator. Local absolute-difference profile retained; no pointwise relative ratios at nulls.',
        modalCutoff='Finest check starts at128modes, computes16extra and includes adjacent modes until >=0.5% next-frequency gap. Bounded extra inventory; fail cutoff gate if insufficient. No audio/error-based mode selection.',
        budget=dict(apertureSolves=20, plateSolves=15),
        stop='Fixed resolution ladder; preserve failed checks; do not generate instrument audio or infer timbre if mechanical/radiation support is inadequate.',
        sources=['https://doi.org/10.1098/rspa.2014.0905', 'https://isma2017.cirmmt.mcgill.ca/proceedings/pdf/ISMA_2017_paper_34.pdf',
                 'https://saullocastro.github.io/pyfe3d/shell_quad4.html'],
        limits=['All contours, dimensions and wood parameters are authored hypotheses, not measurements of the recorded violin.',
            'Flat200x120mm rectangular plate coupon, not whole violin outline, arching, ribs, bridge flexibility, bassbar or soundpost.',
            'MITC4 transverse shear moduli are separate authored wood priors; rotations are slope components, not physical axis rotations.',
            'Boundary is w=0 with rotations free; hole edges natural/free. Staircase cuts require refinement; fixed physical contact patches do not shrink with mesh.',
            'Aperture solve uses constant square cells, exact self integral, centroid off-diagonal approximation. Finite-wall t/A term is approximate.',
            'Mechanical input mobility is not far-field pressure or an audio equalizer. No claim to have explained hollow timbre.',
            'No sample corpus accessed; no new dataset licensing assumption. Existing URMP identity and instrument-measurement gaps remain unresolved.'])
    save(out/'protocol.json', protocol); save(out/'registered.json', dict(protocolHash=digest(out/'protocol.json')))


def context(out):
    p = prior.protocol(out)
    plate = {k: v for k, v in p['plate'].items() if k not in ('format', 'version')}
    class Selected(FHoleStudyConfig):
        def get_aperture_options(self): return ApertureSolveOptions(**p['aperture'])
        def get_plate_options(self): return CutPlateOptions(**plate)
    inj = get_injector(Selected())
    return p, FHoleShape(**p['shape']), inj.inject(ApertureSolver), inj.inject(CutPlateSolver)


def airflow(out):
    p, shape, solver, _ = context(out)
    if (out/'airflow-started.json').exists(): raise ValueError('Preserve airflow attempt')
    save(out/'airflow-started.json', dict(protocolHash=digest(out/'protocol.json')))
    records = {}; calls = 0
    for kind in ('f', 'circle', 'ellipse'):
        rows = []
        for step in p['apertureStepsM']:
            report, points, flux = solver.contour(shape, kind, step, p['areaReferenceM2']); calls += 1
            rows.append(report); print('Airflow', kind, step, report['thinConductivityM'], flush=True)
            if step == p['apertureStepsM'][-1]: np.savez_compressed(out/(kind+'-airflow.npz'), points=points, flux=flux)
        records[kind] = rows
    step = p['apertureStepsM'][-1]
    single = solver.contour(shape, 'f', step, p['areaReferenceM2'], single=True)[0]; calls += 1
    distant = solver.contour(replace(shape, separation_m=.08), 'f', step, p['areaReferenceM2'])[0]; calls += 1
    analytic = []
    for a, b in ((.01, .01), (.02, .005)):
        for step in (.001, .0005):
            x = (np.arange(-int(np.ceil(a/step)), int(np.ceil(a/step)))+.5)*step
            y = (np.arange(-int(np.ceil(b/step)), int(np.ceil(b/step)))+.5)*step
            xx, yy = np.meshgrid(x, y, indexing='ij'); mask = (xx/a)**2+(yy/b)**2 <= 1
            check, _ = solver.solve(np.column_stack((xx[mask], yy[mask])), step); calls += 1
            exact = float(np.pi*a/special.ellipk(1-(b/a)**2))
            analytic.append(dict(a=a, b=b, step=step, exactThinConductivityM=exact, numerical=check,
                                 relativeError=abs(check['thinConductivityM']/exact-1)))
    if calls > p['budget']['apertureSolves']: raise ValueError('Aperture solve budget exceeded')
    save(out/'airflow.json', dict(records=records, isolatedHole=single, distantPair=distant, solveCount=calls, analyticChecks=analytic))


def mechanics(out):
    p, shape, _, solver = context(out)
    if (out/'mechanics-started.json').exists(): raise ValueError('Preserve mechanical attempt')
    save(out/'mechanics-started.json', dict(protocolHash=digest(out/'protocol.json')))
    records = {}; calls = 0
    for kind in ('uncut', 'f', 'circle'):
        rows = []
        for step in p['plateStepsM']:
            system = solver.assemble(shape, kind, step, p['areaReferenceM2'])
            report, displacement = solver.analyze(system, p['modes']); calls += 1
            report['requestedSpacingM'] = step; rows.append(report)
            print('Plate', kind, step, 'compliance', report['staticRockingComplianceM_N'], 'modal fraction', report['modalStaticFraction'], flush=True)
            save(out/('plate-'+kind+'-'+str(step)+'.json'), report)
            if step == p['plateStepsM'][-1]:
                fine, _ = solver.analyze(system, p['fineModes'], complete_clusters=True); calls += 1
                report['fineModeCheck'] = fine
                np.savez_compressed(out/(kind+'-plate.npz'), nodes=system.nodes, displacement=displacement, material=system.material_mask)
        records[kind] = rows
    if calls > p['budget']['plateSolves']: raise ValueError('Plate solve budget exceeded')
    save(out/'mechanics.json', dict(records=records, solveCount=calls, analyticUncutHz=analytic_frequencies(solver.options).tolist()))


def relative_response(a, b):
    x = np.array(a['mobilityReal'])+1j*np.array(a['mobilityImag'])
    y = np.array(b['mobilityReal'])+1j*np.array(b['mobilityImag'])
    return float(np.linalg.norm(x-y)/np.linalg.norm(y))


def report(out):
    p = prior.protocol(out)
    if (out/'complete.json').exists(): raise ValueError('Preserve completed report')
    air = read(out/'airflow.json'); mech = read(out/'mechanics.json'); gates = {}; summary = {}
    for kind, rows in air['records'].items():
        change = abs(rows[-1]['thinConductivityM']/rows[-2]['thinConductivityM']-1)
        gates['air-'+kind] = dict(relativeChange=change, areaRelativeChange=abs(rows[-1]['areaM2']/rows[-2]['areaM2']-1), passed=change <= p['gates']['conductanceRelativeChange'])
    gates['analytic-air'] = dict(maximumFineError=max(r['relativeError'] for r in air['analyticChecks'] if r['step'] == .0005),
        passed=all(r['relativeError'] <= p['gates']['analyticConductanceError'] for r in air['analyticChecks'] if r['step'] == .0005))
    for kind, rows in mech['records'].items():
        change = abs(rows[-1]['staticRockingComplianceM_N']/rows[-2]['staticRockingComplianceM_N']-1)
        mobility = relative_response(rows[-2], rows[-1]); modal = relative_response(rows[-1], rows[-1]['fineModeCheck'])
        fraction = rows[-1]['fineModeCheck']['modalStaticFraction']
        fine = rows[-1]['fineModeCheck']; cutoff = fine['cutoffRelativeGap']
        coarse_response = np.array(rows[-2]['mobilityReal'])+1j*np.array(rows[-2]['mobilityImag'])
        fine_response = np.array(rows[-1]['mobilityReal'])+1j*np.array(rows[-1]['mobilityImag'])
        local = abs(coarse_response-fine_response)/np.max(abs(fine_response))
        gates['plate-'+kind] = dict(complianceRelativeChange=change, mobilityRelativeChange=mobility, modalRelativeChange=modal,
            modalStaticFraction=fraction, highestRetainedHz=fine['modesHz'][-1], cutoffRelativeGap=cutoff,
            localMobilityDifferenceRelativeToFinePeak=local.tolist(), holeAreaRelativeChange=abs(rows[-1]['holeAreaM2']/rows[-2]['holeAreaM2']-1) if kind != 'uncut' else None,
            passed=change <= p['gates']['complianceRelativeChange'] and mobility <= p['gates']['mobilityRelativeChange']
            and modal <= p['gates']['modalRelativeChange'] and fraction >= p['gates']['modalStaticFraction'] and cutoff >= p['gates']['cutoffRelativeGap'])
    f = air['records']['f'][-1]; circle = air['records']['circle'][-1]
    base = mech['records']['uncut'][-1]['staticRockingComplianceM_N']
    summary.update(thinConductanceFtoCircle=f['thinConductivityM']/circle['thinConductivityM'],
        finiteWallConductanceFtoCircle=f['finiteWallConductivityM']/circle['finiteWallConductivityM'],
        equalCavityAirFrequencyFtoCircle=float(np.sqrt(f['finiteWallConductivityM']/circle['finiteWallConductivityM'])),
        pairInteractionReduction=1-f['thinConductivityM']/(2*air['isolatedHole']['thinConductivityM']),
        rockingComplianceRatios={k: rows[-1]['staticRockingComplianceM_N']/base for k, rows in mech['records'].items()},
        fineAcousticAreaRatio=f['areaM2']/circle['areaM2'], fineMechanicalAreaRatio=mech['records']['f'][-1]['holeAreaM2']/mech['records']['circle'][-1]['holeAreaM2'],
        allGatesPassed=all(v['passed'] for v in gates.values()))
    contrasts = {}
    for kind in ('f', 'circle'):
        ratios = [a['staticRockingComplianceM_N']/b['staticRockingComplianceM_N'] for a, b in zip(mech['records'][kind], mech['records']['uncut'])]
        contrasts[kind+'-uncut-compliance'] = dict(values=ratios, lastRelativeChange=abs(ratios[-1]/ratios[-2]-1))
    ratios = [a['thinConductivityM']/b['thinConductivityM'] for a, b in zip(air['records']['f'], air['records']['circle'])]
    contrasts['f-circle-airflow'] = dict(values=ratios, lastRelativeChange=abs(ratios[-1]/ratios[-2]-1))
    save(out/'report.json', dict(summary=summary, convergence=gates, contrasts=contrasts, analyticApertureChecks=air['analyticChecks'], limits=p['limits'], qualification='Physical coupon diagnostics only; not fitted timbre or a playable violin.'))
    plot(out, p, air, mech); prior.protocol(out); save(out/'complete.json', prior.pins(out))
    print(json.dumps(dict(summary=summary, convergence={k:{a:b for a,b in v.items() if not isinstance(b,list)} for k,v in gates.items()}, contrasts=contrasts), indent=2))


def plot(out, p, air, mech):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), layout='constrained')
    shape = FHoleShape(**p['shape']); x = np.linspace(-.055, .055, 600); y = np.linspace(-.055, .055, 600)
    for ax, kind in zip(axes[0], ('f', 'circle', 'ellipse')):
        mask = shape.contains(x[:, None], y[None, :], kind, p['areaReferenceM2'])
        ax.imshow(mask.T, extent=(-55, 55, -55, 55), origin='lower', cmap='Greys', interpolation='nearest')
        ax.set(title=kind+' · authored contour', xlabel='Length direction (mm)', ylabel='Width direction (mm)')
    for kind, rows in air['records'].items():
        axes[1, 0].plot([r['spacingM']*1000 for r in rows], [r['thinConductivityM']*1000 for r in rows], 'o-', label=kind)
    axes[1, 0].set(title='Aperture conductance convergence', xlabel='Cell size (mm)', ylabel='Thin conductivity (mm)'); axes[1, 0].legend()
    for kind, rows in mech['records'].items():
        axes[1, 1].plot([r['requestedSpacingM']*1000 for r in rows], [r['staticRockingComplianceM_N']*1e6 for r in rows], 'o-', label=kind)
        r = rows[-1]['fineModeCheck']; response = abs(np.array(r['mobilityReal'])+1j*np.array(r['mobilityImag']))
        axes[1, 2].semilogx(r['frequenciesHz'], 20*np.log10(np.maximum(response, 1e-15)), label=kind)
    axes[1, 1].set(title='Bridge rocking compliance', xlabel='Requested cell size (mm)', ylabel='Micrometres / N'); axes[1, 1].legend()
    axes[1, 2].set(title='Mechanical bridge mobility · not audio response', xlabel='Hz', ylabel='dB re 1 m/s/N'); axes[1, 2].legend()
    fig.suptitle('Luthier f-hole isolation · fixed plate/material/patch loads · no recording fit')
    fig.savefig(out/'f-hole-physics.png', dpi=150); plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout='constrained')
    for ax, kind in zip(axes, ('uncut', 'f', 'circle')):
        data = np.load(out/(kind+'-plate.npz')); nodes = data['nodes']; u = data['displacement']; shape = np.array(data['material'].shape)+1
        z = u.reshape(shape); mask = data['material']
        # Nodal displacement includes zero orphan nodes; show cuts explicitly over it.
        ax.imshow(z.T*1e6, origin='lower', extent=(-100, 100, -60, 60), cmap='coolwarm', vmin=-max(abs(u))*1e6, vmax=max(abs(u))*1e6)
        overlay = np.ma.masked_where(mask.T, np.ones(mask.T.shape))
        ax.imshow(overlay, origin='lower', extent=(-100, 100, -60, 60), cmap='gray', vmin=0, vmax=1)
        ax.set(title=kind+' static deformation (own color scale)', xlabel='mm', ylabel='mm')
    fig.savefig(out/'plate-deformation.png', dpi=150); plt.close(fig)


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='action', required=True)
    for name in ('register', 'airflow', 'mechanics', 'report', 'run', 'audit', 'summary'): sub.add_parser(name).add_argument('out', type=Path)
    a = parser.parse_args(arguments)
    if a.action == 'register': register(a.out)
    elif a.action == 'airflow': airflow(a.out)
    elif a.action == 'mechanics': mechanics(a.out)
    elif a.action == 'report': report(a.out)
    elif a.action == 'audit': prior.audit(a.out)
    elif a.action == 'summary': prior.audit(a.out); print(json.dumps(read(a.out/'report.json'), indent=2))
    else: airflow(a.out); mechanics(a.out); report(a.out); prior.audit(a.out)


if __name__ == '__main__': main()
