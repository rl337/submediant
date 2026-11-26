import unittest
from types import SimpleNamespace
from dataclasses import replace
import numpy as np
from scipy import sparse,linalg
from pyiv import get_injector
from submediant.luthier_wideband import WidebandConfig,WidebandMechanics,WidebandOptions,WidebandPlateSolver
from submediant.luthier_fholes import CutPlateOptions,CutPlateSolver,FHoleShape
from submediant.luthier_cut_body import CutBodyOptions,volume_load
from submediant.luthier_spatial_body import SpatialSnapshot,SpatialBodyCompiler,SpatialOptions,patch_ports


class WidebandTests(unittest.TestCase):
    def test_mesh_budget_override_preserves_default(self):
        plate=CutPlateOptions(length_m=.355,width_m=.16)
        class Reached:
            def contains(self,*args):raise RuntimeError('Assembly reached')
        with self.assertRaises(ValueError):CutPlateSolver(plate).assemble(Reached(),'f',.001,.001)
        with self.assertRaisesRegex(RuntimeError,'Assembly reached'):
            WidebandPlateSolver(plate,WidebandOptions()).assemble(Reached(),'f',.001,.001)

    def test_nested_reduction_and_patch_conservation(self):
        service=get_injector(WidebandConfig()).inject(WidebandMechanics)
        system=CutPlateSolver(CutPlateOptions()).assemble(FHoleShape(),'uncut',.005,.001)
        reductions=service.reductions(system);small=reductions['targeted4'];large=reductions['targeted7']
        self.assertLessEqual(small.basis.shape[1],27);self.assertLessEqual(large.basis.shape[1],45)
        np.testing.assert_allclose(small.basis,large.basis[:,:small.basis.shape[1]],atol=1e-10)
        for divisions in (4,8,12,16):
            with self.subTest(divisions=divisions):
                matrix,xy=service.patches(system,divisions)
                np.testing.assert_allclose(np.asarray(matrix.sum(axis=0)).ravel(),volume_load(system),atol=1e-15)
                if divisions in (4,8):
                    ports,oldxy=patch_ports(system,large.basis,divisions)
                    np.testing.assert_allclose(matrix@large.basis,ports,rtol=1e-10,atol=1e-12)
                    np.testing.assert_allclose(xy,oldxy,atol=1e-14)

    def test_full_coupled_oracle_and_bilinear_pressure(self):
        service=get_injector(WidebandConfig()).inject(WidebandMechanics)
        plate=CutPlateOptions();options=CutBodyOptions();conductance=.047
        k=np.diag([1e6,4e6,9e6]);force=np.array([.3,.1,.2]);volume=np.array([.002,.004,-.001]);post=np.array([.5,-.1,.2])
        system=SimpleNamespace(stiffness=sparse.csc_matrix(k),mass=sparse.eye(3,format='csc'),force=force,right=post)
        ports=np.column_stack((force,volume,post));snapshot=SpatialSnapshot(plate,options,conductance,tuple(map(tuple,k)),tuple(map(tuple,ports)))
        xy=np.array([[plate.length_m*((i+.5)/4-.5),plate.width_m*((j+.5)/4-.5)] for i in range(4) for j in range(4)])
        observation=np.tile(volume/16,(16,1));body=SpatialBodyCompiler(SpatialOptions()).compile(snapshot,observation,xy,4)
        receivers=np.array([[0,0,1],[0,0,-1],[0,1,0],[1,1,1]/np.sqrt(3)])
        mb,kb,pb,vb,ma,kc=service.auxiliary(plate,options,.0035,conductance)
        mass=np.diag([1,1,1,mb,ma]);pp=np.r_[post,pb,0];vv=np.r_[volume,vb,1]
        stiffness=linalg.block_diag(k,kb,0)+options.post_stiffness_n_m*np.outer(pp,pp)+kc*np.outer(vv,vv)
        alpha,beta=options.damping()
        for hz in (200.,777.,1600.,3333.):
            with self.subTest(hz=hz):
                state=service.direct(system,volume,plate,options,.0035,conductance,hz)
                w=float(service.omega(hz));expected=np.linalg.solve((1+1j*w*beta)*stiffness+(-w*w+1j*w*alpha)*mass,np.r_[force,0,0])
                np.testing.assert_allclose(np.r_[state[0],state[1:3]],expected,rtol=1e-10,atol=1e-14)
                pressure=service.pressure(system,(sparse.csr_matrix(observation),xy),4,plate,options.rib_depth_m,state,receivers,hz)
                np.testing.assert_allclose(pressure,[body.transfer(np.array([hz]),r)[0] for r in receivers],rtol=1e-9,atol=1e-12)

if __name__=='__main__':unittest.main()
