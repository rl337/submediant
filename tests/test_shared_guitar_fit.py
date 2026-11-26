"""Constrained fits share only declared values and never consult development data."""
import unittest
from dataclasses import replace
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.shared_guitar_fit import fit_models

class SharedGuitarFitTests(unittest.TestCase):
    def test_constraint_and_separate_optima(self):
        start=(GuitarPhysicsModel(),GuitarPhysicsModel())
        def score(index,model):return (model.damping_slope-(.016,.032)[index])**2
        independent,report=fit_models(start,score,False)
        shared,joint=fit_models(start,score,True)
        self.assertEqual(shared[0].damping_slope,shared[1].damping_slope)
        self.assertLess(report['loss'],joint['loss'])
        self.assertEqual(start[0].damping_slope,.008)
        self.assertLessEqual(report['proposals'],72)
        self.assertLessEqual(joint['proposals'],66)
    def test_failure_and_cancellation(self):
        def fail(index,model):raise RuntimeError('scoring failure')
        with self.assertRaisesRegex(RuntimeError,'scoring'):fit_models((GuitarPhysicsModel(),)*2,fail,True)
        with self.assertRaises(InterruptedError):fit_models((GuitarPhysicsModel(),)*2,lambda i,m:0,True,cancel=lambda:True)
        with self.assertRaises(ValueError):fit_models((GuitarPhysicsModel(),replace(GuitarPhysicsModel(),damping_slope=.01)),lambda i,m:0,True)

if __name__=='__main__':unittest.main()
