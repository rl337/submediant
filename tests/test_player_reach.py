"""Reachability, limb occupancy and independent scheduling policies."""
from dataclasses import replace
import unittest

from pyiv import get_injector

from submediant.component_model import RATE
from submediant.percussion_events import DrumStrike, HatPosition, HatState
from submediant.player_reach import LimbDemand, LimbPlanner, PlayerReachConfig, StraightReach


def planner(config=PlayerReachConfig):
    return get_injector(config()).inject(LimbPlanner)


class PlayerReachTests(unittest.TestCase):
    def test_prepared_limbs_and_conflict(self):
        first = LimbDemand(DrumStrike('a',0,'snare',.5),('right','left'),60)
        pedal = LimbDemand(HatPosition('b',0,'hat',HatState.CLOSED),('foot',),60)
        last = LimbDemand(DrumStrike('c',59,'ride',.5),('right',),10)
        for size in (1,17,128):
            result = planner().assign((first,pedal,last),size)
            self.assertEqual(result.assignments,(('left','foot','right'),))
            forced = replace(first,required='right')
            self.assertEqual(planner().assign((forced,pedal,last),size).first_conflict,'c')
            self.assertEqual(planner().assign((replace(first,reachable=None),last),size).status,'unknown')
            self.assertEqual(planner().assign((replace(first,reachable=()),),size).status,'infeasible')

    def test_exact_duration_and_replacement(self):
        class Slower(StraightReach):
            def duration(self,*args):
                return super().duration(*args)+1

        class Delayed(PlayerReachConfig):
            def get_reach_policy_class(self): return Slower

        first = LimbDemand(DrumStrike('a',0,'snare',.5),('hand',),10,position_mm=(0,0,0))
        middle = LimbDemand(DrumStrike('b',12,'kick',.5),('foot',),20,position_mm=(2,0,0))
        last = LimbDemand(DrumStrike('c',15,'tom',.5),('hand',),2,position_mm=(3,4,0))
        tasks = (first,middle,last)
        for config,expected in ((PlayerReachConfig,'feasible'),(Delayed,'infeasible'),(PlayerReachConfig,'feasible')):
            self.assertEqual(planner(config).assign(tasks,7,speed_mm_s=RATE).status,expected)
        shifted = replace(last,position_mm=(3,4,1))
        self.assertEqual(planner().assign((first,shifted),7,speed_mm_s=RATE).first_conflict,'c')
        self.assertEqual(planner().assign((first,replace(last,position_mm=None)),7,speed_mm_s=RATE).status,'unknown')

    def test_validation_and_budget(self):
        task = LimbDemand(DrumStrike('a',0,'snare',.5),('a','b'),1)
        later = replace(task,event=replace(task.event,id='b',frame=1))
        with self.assertRaisesRegex(ValueError,'ordered'):
            planner().assign((later,task),1)
        with self.assertRaisesRegex(ValueError,'budget'):
            planner().assign((task,later),1,max_paths=3)
        with self.assertRaisesRegex(ValueError,'speed'):
            planner().assign((replace(task,position_mm=(0,0,0)),),1)
        with self.assertRaisesRegex(ValueError,'position'):
            replace(task,position_mm=(1,2,3.1))
