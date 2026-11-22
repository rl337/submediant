"""Hanging plug bends, protected length accounting and continuous schematic dashes."""
from math import hypot,ceil,cos,sin
import unittest
from submediant.patch_cable_geometry import terminal_turn,dashed_runs
from submediant.physical import _extended
from submediant.performance_layout import Rect,route
from submediant.tabletop_cable_lengths import CablePolicy,fit_cable,path_length,straight_runs

class PatchCableGeometryTests(unittest.TestCase):
    def test_quarter_turn_is_tangent_and_rotates_with_all_jack_normals(self):
        for axis in ((1.,0.),(-1.,0.),(0.,1.),(0.,-1.),(cos(.08),sin(.08)),(-cos(.08),-sin(.08))):
            with self.subTest(axis=axis):
                port=((300.,300.),axis);escape=(300+48*axis[0],300+48*axis[1])
                points,down=terminal_turn(port,escape,14)
                self.assertEqual(points[0],_extended(port));self.assertAlmostEqual(sum(a*b for a,b in zip(axis,down)),0)
                if abs(axis[0])>1e-8:self.assertGreater(down[1],0)
                else:self.assertGreater(down[0],0)
                for a,b,expected in ((points[0],points[1],axis),(points[-2],points[-1],down)):
                    dx,dy=b[0]-a[0],b[1]-a[1];length=hypot(dx,dy)
                    self.assertAlmostEqual((dx*expected[0]+dy*expected[1])/length,1.)
                bend_end=(points[-1][0]-8*down[0],points[-1][1]-8*down[1]);center=(bend_end[0]-14*axis[0],bend_end[1]-14*axis[1])
                first_arc=ceil(11/4)
                for p in points[first_arc:first_arc+25]:self.assertAlmostEqual(hypot(p[0]-center[0],p[1]-center[1]),14.,places=9)

    def test_dash_phase_is_subdivision_invariant_and_reaches_the_plug(self):
        simple=((0.,0.),(40.,0.));divided=tuple((float(x),0.) for x in range(0,41,2))
        normalize=lambda paths:tuple(straight_runs(p) for p in paths)
        self.assertEqual(normalize(dashed_runs(simple)),normalize(dashed_runs(divided)))
        runs=dashed_runs(((0.,0.),(12.,0.),(12.,20.)),terminal=0)
        self.assertEqual(runs[0][-1],(10.,0.));self.assertEqual(runs[1][0],(12.,5.));self.assertEqual(runs[1][-1],(12.,15.))
        self.assertEqual(dashed_runs(((0.,0.),(12.,0.),(12.,20.)))[-1][-1],(12.,20.))

    def test_fixed_terminal_geometry_survives_stock_length_fitting(self):
        a=((100.,100.),'right');b=((700.,100.),'left')
        prefix,_=terminal_turn(a,(148.,100.),14)
        target,_=terminal_turn(b,(652.,100.),14);suffix=tuple(reversed(target))
        body=(prefix[-1],(prefix[-1][0],180.),(suffix[0][0],180.),suffix[0])
        policy=CablePolicy(metres=(10.,))
        path,metres,turns=fit_cable(body,policy,lambda path:True,prefix=prefix,suffix=suffix)
        self.assertEqual(path[:len(prefix)],prefix);self.assertEqual(path[-len(suffix):],suffix)
        self.assertAlmostEqual(path_length(path),metres*policy.pixels_per_metre,delta=policy.tolerance_pixels)
        self.assertGreater(turns,0)

    def test_body_route_cannot_reverse_at_the_terminal_join(self):
        points=route((100,150),(100,50),Rect(0,0,300,300),(),(),start_direction=(0,1),end_direction=(0,-1))
        self.assertGreaterEqual(points[1][1]-points[0][1],16)
        self.assertGreaterEqual(points[-2][1]-points[-1][1],16)

    def test_orientation_follows_ascending_descending_and_level_spans(self):
        for source_y,target_y in ((100.,400.),(400.,100.),(100.,100.)):
            a=((300.,source_y),'right');b=((600.,target_y),'left')
            source,source_axis=terminal_turn(a,(348.,source_y),14,toward=b[0])
            target,target_axis=terminal_turn(b,(552.,target_y),14,toward=a[0])
            if target_y>source_y:
                self.assertGreater(source_axis[1],0);self.assertLess(target_axis[1],0)
            elif target_y<source_y:
                self.assertLess(source_axis[1],0);self.assertGreater(target_axis[1],0)
            else:self.assertGreater(source_axis[1],0);self.assertGreater(target_axis[1],0)
            incoming=tuple(reversed(target))
            if source_y!=target_y:self.assertGreater((incoming[1][1]-incoming[0][1])*(target_y-source_y),0)
        port=((300.,300.),'right')
        _,level=terminal_turn(port,(348.,300.),14,toward=(323.,278.))
        _,above=terminal_turn(port,(348.,300.),14,toward=(323.,277.99))
        self.assertGreater(level[1],0);self.assertLess(above[1],0)
