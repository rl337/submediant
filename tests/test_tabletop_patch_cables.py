"""Distinct fan-in/fan-out jacks and actual standard-length cable geometry."""
from dataclasses import replace
import unittest
from submediant.component_model import PortKind
from submediant.performance_layout import ConnectionEnd,Rect
from submediant.tabletop_cable_separation import validate_patch_geometry,route_cables
from submediant.tabletop_cable_lengths import CablePolicy,fit_cable,path_length,straight_runs
from submediant.tabletop_layout import validate_cable
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from test_equipment_performance import fixture
from test_tabletop_equipment import tabletop

class TabletopPatchCableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        song,studio,binding=fixture();cls.layout=EquipmentStudio(tabletop(studio)).session(song,binding).plan.layout
    def test_shared_logical_ports_have_distinct_pose_transformed_jacks(self):
        layout=self.layout
        for end,owner,port in ((ConnectionEnd.SOURCE,'cabinet','out'),(ConnectionEnd.TARGET,'mix','in')):
            cables=[c for c in layout.connections if not c.scope and (c.source if end is ConnectionEnd.SOURCE else c.target).path==(owner,) and (c.source if end is ConnectionEnd.SOURCE else c.target).port==port]
            self.assertGreaterEqual(len(cables),2)
            points=[layout.connection_port(c,end)[0] for c in cables]
            self.assertEqual(len(points),len(set(points)))
            for c in cables:
                socket=next(s for s in layout.patch_sockets if s.connection_id==c.id and s.end is end)
                pose=next(p for p in layout.poses if p.key==owner)
                self.assertEqual(layout.connection_port(c,end),pose.port((socket.point,socket.side)))
        validate_patch_geometry(layout)
    def test_legend_uses_actual_jacket_colors(self):
        from test_component_panel_layout import skin_factory
        from submediant.skin_model import ATOMCORE
        bound=skin_factory().bind(ATOMCORE)
        for c in self.layout.connections:
            if not c.scope:self.assertEqual(bound.renderer.connection_color(bound.definition,c,0),c.cable_color)

    def test_corrupt_or_missing_socket_fails(self):
        sockets=self.layout.patch_sockets;used=[i for i,s in enumerate(sockets) if s.connection_id is not None];i=used[0]
        with self.assertRaises(ValueError):validate_patch_geometry(replace(self.layout,patch_sockets=sockets[:i]+sockets[i+1:]))
        altered=list(sockets);altered[i]=replace(altered[i],point=(altered[i].point[0],altered[i].point[1]+1))
        with self.assertRaises(ValueError):validate_patch_geometry(replace(self.layout,patch_sockets=tuple(altered)))
    def test_actual_cable_length_and_coil(self):
        for c in self.layout.connections:
            if c.scope or c.kind is not PortKind.AUDIO:continue
            with self.subTest(c=c.id):
                self.assertIn(c.cable_metres,self.layout.cable_policy.metres)
                self.assertAlmostEqual(path_length(c.physical_path),c.cable_metres*self.layout.cable_policy.pixels_per_metre,delta=self.layout.cable_policy.tolerance_pixels)
                validate_cable(self.layout,c)
                other=next(v for v in self.layout.cable_policy.metres if v!=c.cable_metres)
                with self.assertRaisesRegex(ValueError,'nominal'):validate_cable(self.layout,replace(c,cable_metres=other))
    def test_enumeration_does_not_change_cables(self):
        contracts=tuple((c.scope,c.source,c.target,c.kind,c.gain) for c in self.layout.connections if not c.scope)
        first=route_cables(self.layout,contracts);second=route_cables(self.layout,tuple(reversed(contracts)))
        self.assertEqual(first,second)
    def test_overlaps_are_allowed_and_jackets_are_distinct(self):
        from itertools import combinations
        from math import hypot
        wires=[c for c in self.layout.connections if not c.scope]
        self.assertEqual(len(wires),len({c.cable_color for c in wires}))
        # The fixture has shared straight runs. They must be accepted while its
        # distinct socket and per-wire component-clearance checks still pass.
        def overlaps(a,b,c,d):
            ux,uy=b[0]-a[0],b[1]-a[1];vx,vy=d[0]-c[0],d[1]-c[1]
            determinant=ux*vy-uy*vx;dx,dy=c[0]-a[0],c[1]-a[1]
            if abs(determinant)>1e-8:
                t=(dx*vy-dy*vx)/determinant;u=(dx*uy-dy*ux)/determinant
                return 0<t<1 and 0<u<1
            length=hypot(ux,uy)
            if length<8 or abs(ux*dy-uy*dx)>1e-6:return False
            t=(dx*ux+dy*uy)/length;u=((d[0]-a[0])*ux+(d[1]-a[1])*uy)/length
            return min(length,max(t,u))-max(0,min(t,u))>8
        shared=any(overlaps(a,b,c,d) for one,two in combinations(wires,2)
            for a,b in zip(one.physical_path,one.physical_path[1:])
            for c,d in zip(two.physical_path,two.physical_path[1:]))
        self.assertTrue(shared,'Fixture must exercise cable overlaps or crossings')
        validate_patch_geometry(self.layout)
        for wire in wires:validate_cable(self.layout,wire)

    def test_nested_coils_fit_stock_length_without_coincident_turns(self):
        policy=CablePolicy(metres=(10.,));base=((100.,300.),(700.,300.))
        path,metres,turns=fit_cable(base,policy,lambda path:True)
        self.assertGreater(turns,1);self.assertEqual(path[0],base[0]);self.assertEqual(path[-1],base[-1])
        from math import dist
        self.assertLessEqual(max(dist(a,b) for a,b in zip(path,path[1:])),4+1e-9)
        self.assertAlmostEqual(path_length(path),metres*policy.pixels_per_metre,delta=policy.tolerance_pixels)
        self.assertGreater(len(set(path)),64*turns-8)
        with self.assertRaisesRegex(ValueError,'standard cable'):fit_cable(base,replace(policy,metres=(.1,)),lambda path:True)
        with self.assertRaisesRegex(ValueError,'standard cable'):fit_cable(base,policy,lambda path:False)

    def test_policy_validation(self):
        for kwargs in ({'metres':(2,1)},{'metres':(1,1)},{'pixels_per_metre':0},{'tolerance_pixels':0},{'drape_pixels':-1},{'coil_aspect':.5},{'terminal_radius':0},{'terminal_continuation':1}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):CablePolicy(**kwargs)

    def test_injected_policy_changes_geometry_but_not_audio(self):
        song,studio,binding=fixture();studio=tabletop(studio)
        song=replace(song,duration_frames=4800,parts=(replace(song.parts[0],notes=(replace(song.parts[0].notes[0],duration_frames=2400),)),))
        class OtherInventory(EquipmentStudioConfig):
            def get_cable_policy(self):return CablePolicy(pixels_per_metre=80.)
        before=EquipmentStudio(studio).session(song,binding).render()
        after=EquipmentStudio(studio,OtherInventory).session(song,binding).render()
        self.assertEqual(before.wav,after.wav);self.assertEqual(before.render_id,after.render_id)
        self.assertEqual(after.layout.cable_policy.pixels_per_metre,80.)
        self.assertNotEqual(tuple(c.physical_path for c in before.layout.connections),tuple(c.physical_path for c in after.layout.connections))

    def test_inaccessible_route_and_bounded_retries_fail_explicitly(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from submediant.performance_layout import route
        from submediant.tabletop_cable_separation import _route_cables
        with self.assertRaisesRegex(ValueError,'No unobscured'):
            route((20,50),(80,50),Rect(0,0,100,100),(SimpleNamespace(box=Rect(40,0,20,100)),),())
        contracts=tuple((c.scope,c.source,c.target,c.kind,c.gain) for c in self.layout.connections if not c.scope)
        _route_cables.cache_clear()
        with patch('submediant.tabletop_layout.physical_connection',side_effect=ValueError('blocked approach')) as attempt:
            with self.assertRaisesRegex(ValueError,'Could not route .* clear coiled cable: blocked approach'):route_cables(self.layout,contracts)
            self.assertEqual(attempt.call_count,1)

    def test_gentle_drape_preserves_endpoints_and_reverses_without_flipping(self):
        from submediant.tabletop_cable_lengths import draped_path
        from math import dist,atan2,degrees
        base=((0.,100.),(200.,100.));path=draped_path(base,6);reverse=draped_path(tuple(reversed(base)),6)
        self.assertEqual(path[0],base[0]);self.assertEqual(path[-1],base[-1])
        self.assertAlmostEqual(max(y for x,y in path)-100,6)
        self.assertLess(max(dist(a,b) for a,b in zip(path,reversed(reverse))),1e-9)
        first=(path[1][0]-path[0][0],path[1][1]-path[0][1])
        self.assertLess(abs(degrees(atan2(first[1],first[0]))),2)

    def test_off_center_oval_coil_has_no_kink_in_draped_feeders(self):
        from submediant.tabletop_cable_lengths import coiled_path,sampled_path,coil_polygon
        from math import atan2,pi
        path=sampled_path(coiled_path(((0.,200.),(500.,200.)),0,.3,20,2,1,drape=6,aspect=.9))
        angles=[atan2(b[1]-a[1],b[0]-a[0]) for a,b in zip(path,path[1:]) if a!=b]
        delta=[abs((b-a+pi)%(2*pi)-pi) for a,b in zip(angles,angles[1:])]
        self.assertLess(max(delta),12*pi/180)
        polygon=coil_polygon(1,2,.9)
        self.assertGreater(polygon[80][0],polygon[16][0])
        self.assertLess(polygon[32][1],2.)

    def test_clearance_can_fall_back_to_zero_sag_at_the_same_stock_length(self):
        policy=CablePolicy(metres=(10.,));base=((100.,300.),(700.,300.))
        # A tight terminal corridor permits no sideways motion near this end.
        def clear(path):return all(abs(y-300)<1e-9 for x,y in path if x<120)
        path,metres,turns=fit_cable(base,policy,clear)
        self.assertEqual(metres,10.);self.assertTrue(clear(path))
        self.assertAlmostEqual(path_length(path),1000,delta=policy.tolerance_pixels)

    def test_schematic_links_have_no_coils_or_physical_length(self):
        links=[c for c in self.layout.connections if not c.scope and c.kind is not PortKind.AUDIO]
        self.assertTrue(links)
        for c in links:
            self.assertIsNone(c.cable_metres);self.assertEqual(c.coil_turns,0);self.assertEqual(c.terminal_paths,())
            for a,b in zip(c.points[1:-1],c.points[2:-1]):self.assertTrue(a[0]==b[0] or a[1]==b[1])
            validate_cable(self.layout,c)
