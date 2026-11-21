"""Bounded pairwise reduction for block-size-independent note terminal phase.

Use NumPy's contiguous float64 pairwise grouping (128-value leaves, splits
aligned to eight) without retaining the note's frequency vector. The whole-
array oracle continues to call NumPy independently. Algorithm reference:
https://github.com/numpy/numpy/blob/v2.3.5/numpy/_core/src/umath/loops_utils.h.src
"""
import numpy as np
from .component_model import integer,require,MAX_FRAMES


def _tree(count):
    if count<=128:
        value=yield count
        return value
    half=(count//2)//8*8
    left=yield from _tree(half)
    right=yield from _tree(count-half)
    return left+right


class PhaseSum:
    def __init__(self,frames):
        integer(frames,1,MAX_FRAMES,'phase samples')
        self.tree=_tree(frames);self.need=next(self.tree);self.used=0
        self.pending=np.empty(128);self.value=None
    def add(self,values):
        require(self.value is None,'Phase reduction is complete')
        offset=0
        while offset<len(values):
            count=min(self.need-self.used,len(values)-offset)
            self.pending[self.used:self.used+count]=values[offset:offset+count]
            self.used+=count;offset+=count
            if self.used==self.need:
                value=float(self.pending[:self.need].sum());self.used=0
                try: self.need=self.tree.send(value)
                except StopIteration as finished:
                    self.value=finished.value
                    require(offset==len(values),'Too many phase samples')
                    self.pending=None;self.tree=None
