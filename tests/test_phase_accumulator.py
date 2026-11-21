"""Streaming terminal-phase sums retain the independent NumPy oracle order."""
import unittest
import numpy as np
from submediant.phase_accumulator import PhaseSum


class PhaseAccumulatorTests(unittest.TestCase):
    def test_pairwise_order_survives_every_leaf_and_input_boundary(self):
        rng=np.random.default_rng(337)
        for count in (1,7,8,127,128,129,1023,8193,240001):
            values=rng.uniform(20,2000,count)
            for size in (1,17,128,257,4093):
                with self.subTest(count=count,size=size):
                    accumulator=PhaseSum(count)
                    for start in range(0,count,size): accumulator.add(values[start:start+size])
                    self.assertEqual(accumulator.value,float(values.sum()))
                    with self.assertRaisesRegex(ValueError,'complete'): accumulator.add(np.ones(1))
    def test_overrun_and_invalid_lengths_reject(self):
        for count in (0,True,-1):
            with self.subTest(count=count),self.assertRaises(ValueError): PhaseSum(count)
        with self.assertRaisesRegex(ValueError,'Too many'): PhaseSum(3).add(np.ones(4))
