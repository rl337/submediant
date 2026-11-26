"""Bounded repeated refinement accepts only objective improvements."""
import unittest
from dataclasses import replace
from scripts.refine_bowed_physics import coordinate_refine
from submediant.bowed_physics import scratch_model

class BowedRefinementTests(unittest.TestCase):
    def test_repeated_sweeps_improve_and_record_all_rounds(self):
        m=scratch_model('violin');calls=[]
        def objective(x):calls.append(x.identity);return (x.rolloff-1.75)**2
        best,report=coordinate_refine(m,objective)
        self.assertLess(report['training_loss'],report['initial_loss'])
        self.assertGreater(best.rolloff,m.rolloff+.2)
        self.assertEqual(len(report['rounds']),3)
        self.assertLessEqual(report['proposals'],144)
        self.assertEqual(len(calls),len(set(calls)))
        self.assertEqual(report['unique_objective_calls'],len(calls))
        losses=[report['initial_loss']]+[t['loss'] for t in report['trace'] if t['accepted']]
        self.assertTrue(all(a>b for a,b in zip(losses,losses[1:])))
        self.assertEqual(m.rolloff,1.)

    def test_nonimproving_rounds_preserve_parent(self):
        m=replace(scratch_model('cello'),bow_fraction=.04)
        best,report=coordinate_refine(m,lambda x:0.)
        self.assertEqual(best,m)
        self.assertTrue(all(r['sweeps']==1 for r in report['rounds']))
        self.assertTrue(any(t['cached'] for t in report['trace']))
