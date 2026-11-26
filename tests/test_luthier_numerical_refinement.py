import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_numerical_refinement import NumericalRefinementConfig, NumericalRefinement
from submediant.luthier_wideband import WidebandMechanics
from submediant.luthier_fholes import CutPlateSolver, CutPlateOptions, FHoleShape
from submediant.luthier_cut_body import volume_load, CutBodyOptions


class NumericalRefinementTests(unittest.TestCase):
    def test_shared_spectral_reduction_against_full_equilibrium(self):
        injector=get_injector(NumericalRefinementConfig());service=injector.inject(NumericalRefinement);mechanics=injector.inject(WidebandMechanics)
        system=CutPlateSolver(CutPlateOptions()).assemble(FHoleShape(),'uncut',.01,.001)
        reductions,values,vectors,metadata=service.reductions(system)
        self.assertLess(metadata['eigenResidual'],1e-6)
        patches=mechanics.patches(system,4);hz=np.array([211.,733.,1511.]);receivers=np.array([[0,0,1],[0,0,-1]])
        for damping in (.01,.04,.15):
            options=CutBodyOptions(damping_ratio=damping);reference=[]
            for f in hz:
                state=mechanics.direct(system,volume_load(system),system.options,options,.0035,.047,f)
                reference.append(mechanics.pressure(system,patches,4,system.options,.03,state,receivers,f))
            expected=np.array(reference).T;errors=[]
            for tier,reduced in reductions.items():
                with self.subTest(damping=damping,tier=tier):
                    self.assertLess(reduced.static_error.max(),1e-7)
                    actual=service.response(reduced,patches,4,options,.0035,.047,hz,receivers)
                    errors.append(np.linalg.norm(actual-expected)/np.linalg.norm(expected))
            self.assertLess(errors[-1],.01)

if __name__=='__main__':unittest.main()
