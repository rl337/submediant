import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_fixed_boundary import EnrichedModalBank,FixedBoundaryConfig
from submediant.luthier_spatial_body import SpatialOptions
from submediant.luthier_discretization import DiscretizationAnalyzer
from submediant.luthier_resonance_attribution import ResonanceAttributor


class ResonanceAttributionTests(unittest.TestCase):
    def test_permuted_modes_aperture_dominance_and_coherent_accounting(self):
        service=get_injector(FixedBoundaryConfig()).inject(ResonanceAttributor)
        frequency=np.array([200.,600.,1200.]);damping=np.array([20.,40.,60.]);force=np.array([1.,-.3,.2])
        obs=np.vstack((np.eye(3),np.ones((2,3))*100));positions=np.zeros((5,3));positions[:,2]=np.linspace(-.02,.02,5)
        def bank(hz,c,r,o):
            squared=(2*np.pi*hz)**2
            return EnrichedModalBank(DiscretizationAnalyzer.coefficients(squared,c,r,24000),o,positions,o.sum(axis=0),squared,c,r,SpatialOptions(),'0'*64)
        a=bank(frequency,damping,force,obs);order=np.array([2,0,1]);b=bank((frequency*1.01)[order],damping[order]*1.02,force[order]*[1.1,.9,1.],obs[:,order])
        hz=np.arange(100.,1501.,2.);result=service.compare(a,b,hz,np.array([[0,0,1],[0,0,-1]]))
        self.assertTrue(result['available']);self.assertAlmostEqual(result['allocationSum'],1.,places=10)
        self.assertEqual(result['unmatched']['oldModes'],[])
        for row in result['clusters']:
            self.assertTrue(row['unambiguousSingleton'])
            self.assertAlmostEqual(row['signedAllocation'],row['poleOnlyAllocation']+row['residueOnlyAllocation']+row['interactionAllocation'],places=10)
            self.assertEqual(int(order[row['newModes'][0]]),row['oldModes'][0])
        self.assertFalse(service.compare(a,a,hz,np.array([[0,0,1]]))['available'])
        clustered=bank(np.array([200.,200.4,1200.]),damping,force,obs)
        changed=bank(np.array([200.1,200.5,2000.]),damping*1.01,force,obs)
        receivers=np.array([[0,0,1],[0,0,-1]])
        report=service.compare(clustered,changed,hz,receivers)
        ia=[i for row in report['clusters'] for i in row['oldModes']];ib=[i for row in report['clusters'] for i in row['newModes']]
        self.assertEqual(len(ia),len(set(ia)));self.assertEqual(len(ib),len(set(ib)))
        self.assertEqual(set(ia)|set(report['unmatched']['oldModes']),set(range(3)))
        self.assertEqual(set(ib)|set(report['unmatched']['newModes']),set(range(3)))
        ca=np.array([clustered.components(hz,r) for r in receivers]);cb=np.array([changed.components(hz,r) for r in receivers])
        delta=cb.sum(axis=1)-ca.sum(axis=1);reconstructed=np.zeros_like(delta)
        for row in report['clusters']+[report['unmatched']]:
            contribution=cb[:,row['newModes']].sum(axis=1)-ca[:,row['oldModes']].sum(axis=1)
            reconstructed+=contribution
            self.assertAlmostEqual(float(np.vdot(contribution,delta).real/np.vdot(delta,delta).real),row['signedAllocation'],places=10)
        np.testing.assert_allclose(reconstructed,delta,rtol=1e-12,atol=1e-12)

if __name__=='__main__':unittest.main()
