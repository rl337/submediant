"""Prepare immutable projected geometry for bounded offline violin fitting."""
import argparse
import multiprocessing
import resource
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import luthier_fixed_boundary_study as fixed
from scripts import luthier_source_inference_study as prior
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_fixed_boundary import FixedBoundaryConfig,FixedBoundaryGeometry,FixedCutBoundary,FixedBoundaryPlateSolver,EnrichedBodyCompiler
from submediant.luthier_numerical_refinement import NumericalRefinement
from submediant.luthier_body_assembly import RadiationSnapshot
from submediant.luthier_fholes import FHoleShape


def task(args):
    output,name,factor=args;out=Path(output);p=fixed.read(out/'protocol.json')
    folder=out/f'{name}-{factor}'
    if (folder/'complete.json').exists():prior.verify(folder);return
    folder.mkdir();start=time.monotonic()
    parent=Path(p['parent']);fp=fixed.protocol(parent,False)
    gp=fixed.read(Path(fp['geometryProtocol']));old=RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    case=next(c for c in fp['cases'] if c['name']==name)
    plate,options,conductance=fixed.case_options(old,gp,case)
    boundary=FixedCutBoundary.from_shape(plate,FHoleShape(**gp['shape']),fp['baseSpacing'],gp['area'])
    inj=get_injector(FixedBoundaryConfig());geometry=inj.inject(FixedBoundaryGeometry)
    system=FixedBoundaryPlateSolver(plate,boundary,factor,geometry.options).assemble_fixed(fp['baseSpacing'],gp['area'])
    print('Geometry eigensolve',name,factor,len(system.force),flush=True)
    reductions,_,vectors,proof=inj.inject(NumericalRefinement).reductions(system);del vectors
    matrix,xy=geometry.patches(system,boundary,factor,16)
    np.testing.assert_allclose(xy,fixed.base_positions(boundary,16),rtol=0,atol=1e-13)
    arrays={'xy':fixed.base_positions(boundary,16),'boundary':boundary.holes}
    for tier in (96,144):
        r=reductions[tier]
        arrays.update({f'k{tier}':r.stiffness,f'ports{tier}':r.projected_ports,f'patches{tier}':matrix@r.basis})
    bank=inj.inject(EnrichedBodyCompiler).compile(reductions[144],(matrix,arrays['xy']),16,options,case['body']['back'],conductance)
    taskname=('iowa-pooled' if name=='iowa' else name)+f'-fixed-{factor}'
    archived=fixed.load_bank(parent/taskname/f'{name}-actual')
    hz=np.linspace(30,3600,181)
    a=fixed.bank_response(bank,hz);b=fixed.bank_response(archived,hz)
    relative=float(np.linalg.norm(a-b)/np.linalg.norm(b))
    if relative>1e-7:raise ValueError('Rebuilt geometry differs from archived baseline')
    np.savez_compressed(folder/'projection.npz',**arrays)
    save(folder/'metadata.json',dict(source=name,factor=factor,plate=plate.payload(),case=case,conductance=conductance,
        reduction=proof,reconstructedResponseRelativeError=relative,seconds=time.monotonic()-start,
        peakBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,representedBoundary='Frozen 1.8mm raster; subdivided without contour movement'))
    prior.finish(folder);print('Geometry sealed',name,factor,relative,flush=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('parent',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args(argv)
    if a.output.exists():raise ValueError('Use a new output directory')
    fixed.protocol(a.parent,False);prior.verify(a.parent)
    a.output.mkdir(parents=True);code=prior.archive(a.output)
    save(a.output/'protocol.json',dict(version='projected-fixed-geometry-v1',parent=str(a.parent.resolve()),
        inputs={str((a.parent/n).resolve()):digest(a.parent/n) for n in ('complete.json','protocol.json','source.zip')},
        code=code,archiveHash=digest(a.output/'source.zip'),tasks=[(s,f) for s in ('iowa','tinysol') for f in (2,3)],workers=2,
        purpose='No audio fitting. Save equivalent reduced stiffness, ports and radiation integrals for the same shared compiler.'))
    save(a.output/'registered.json',dict(protocolHash=digest(a.output/'protocol.json')))
    with ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context('spawn')) as pool:
        list(pool.map(task,[(str(a.output),s,f) for s in ('iowa','tinysol') for f in (2,3)]))
    prior.finish(a.output)

if __name__=='__main__':main()
