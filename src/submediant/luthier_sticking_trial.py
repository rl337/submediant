"""MOVE03. Retain one best prefix for each pair of previous hand times."""
from hashlib import sha256
import json

from .component_model import require
from .luthier_sticking_study import StickingMeasurement, objective, evaluate


class AccentPlanner:
    def plan(self,pattern,gap):
        paths = {(0,-1):(0,0,'R')}
        for i in range(1,len(pattern)):
            next_paths = {}
            finals = []
            for state,(misses,changes,path) in paths.items():
                for j,hand in enumerate('RL'):
                    available = 150 if state[j]<0 else min(150,(i-state[j])*gap-40)
                    deviation = changes+int(hand!=pattern[i])
                    if i==len(pattern)-1:
                        finals.append((misses+int(available<130),-available,deviation,path+hand))
                    else:
                        updated = (i,state[1]) if j==0 else (state[0],i)
                        cost = (misses+int(available<30),deviation,path+hand)
                        if updated not in next_paths or cost < next_paths[updated]:
                            next_paths[updated] = cost
            if finals:
                return min(finals)[-1]
            paths = next_paths


class StickingTrial:
    def __init__(self, measurement: StickingMeasurement, planner: AccentPlanner):
        self.measurement,self.planner = measurement,planner

    def compare(self,raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base,'Sticking evidence mismatch')
        rows = []
        for old in base['cases']:
            pattern,gap = old['pattern'],old['gap_ms']
            path = self.planner.plan(pattern,gap)
            conflicts = objective(path,pattern,gap)[0]
            heights = evaluate(path,gap)
            rows.append(dict(before=old,path=path,heights_mm=heights,conflicts=conflicts,
                             fewer=old['conflicts']-conflicts,gain_mm=heights[-1]-old['height_mm']))
        passed = (all(r['path']==r['before']['target'] and r['fewer']>=0 for r in rows)
                  and sum(r['fewer'] for r in rows)>0 and sum(r['gain_mm'] for r in rows)>0)
        return dict(study=base['study'],cases=rows,implementation=type(self.planner).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),verdict='verified' if passed else 'refuted')


class StickingStudyConfig:
    def get_sticking_measurement_class(self): return StickingMeasurement
    def get_sticking_solver_class(self): return AccentPlanner
    def get_sticking_trial_class(self): return StickingTrial

    def configure_sticking(self):
        self.register(StickingMeasurement,self.get_sticking_measurement_class(),singleton=True)
        self.register(AccentPlanner,self.get_sticking_solver_class(),singleton=True)
        self.register(StickingTrial,self.get_sticking_trial_class(),singleton=True)
