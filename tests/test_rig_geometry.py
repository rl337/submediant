"""Off-grid tabletop placement and stable colored rubber cable jackets."""
import unittest

from submediant.physical import _cable, cable_jacket, cable_path
from submediant.rig_geometry import _overlaps, stagger_devices


class RigGeometryTests(unittest.TestCase):
    def test_off_grid_positions_keep_same_case_and_clearance(self):
        base=[(50+i*168,70,126,102) for i in range(5)]
        keys=["amp","chord","snare","lead","bass"]
        limits=(25,38,850,180)
        actual=stagger_devices(base,keys,bounds=limits)
        self.assertEqual(actual,stagger_devices(base,keys,bounds=limits))
        self.assertGreater(len({p[1] for p in actual}),2)
        for index,(x,y,w,h) in enumerate(actual):
            u,v,a,b=base[index]
            self.assertEqual((w,h),(a,b))
            self.assertLessEqual(abs(x-u),10)
            self.assertLessEqual(abs(y-v),19)
            self.assertTrue(limits[0]<=x and limits[1]<=y)
            self.assertTrue(x+w<=limits[0]+limits[2] and y+h<=limits[1]+limits[3])
            self.assertFalse(any(_overlaps((x,y,w,h),other,11) for other in actual[:index]))

    def test_jackets_are_distinct_stable_and_not_the_trace(self):
        paths=[cable_path(((20,y),"right"),((256,y),"left")) for y in range(20,150,7)]
        palette={cable_jacket(path,True) for path in paths}
        self.assertGreater(len(palette),3)
        self.assertEqual([cable_jacket(p,False) for p in paths],
                         [cable_jacket(tuple(list(p)),False) for p in paths])
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow is optional")
        im=Image.new("RGB",(300,80))
        _cable(ImageDraw.Draw(im),paths[0],True,"#ffffff",0.,42,jacket="#805332")
        self.assertEqual(im.getpixel((120,20)),(128,83,50))


class ChassisRotationTest(unittest.TestCase):
    def test_rotation_stable_alternating_and_fitted(self):
        from submediant.physical import atomcore_room_layout
        from submediant.rig_geometry import case_angles, rotated_bounds, _overlaps
        boxes=atomcore_room_layout()
        angles=case_angles(boxes)
        self.assertEqual(angles,case_angles(boxes))
        self.assertTrue(min(angles.values()) < -3 < 3 < max(angles.values()))
        footprints=[rotated_bounds(box,angles[k]) for k,box in boxes.items()]
        for i,(x,y,w,h) in enumerate(footprints):
            self.assertTrue(5<=x and x+w<=1275 and 5<=y and y+h<=715)
            self.assertFalse(any(_overlaps(footprints[i],b,5.99) for b in footprints[i+1:]))

    def test_rotated_plugs_meet_the_cable_along_socket_axis(self):
        from submediant.rig_geometry import rotate_port
        from submediant.physical import _unit, _heading, cable_path
        a,b=(30,50,180,110),(340,100,180,110)
        left=rotate_port(_unit(a,"right"),a,7)
        right=rotate_port(_unit(b,"left"),b,-7)
        cable=cable_path(left,right)
        for end,tip,adjacent in ((left,cable[0],cable[1]),(right,cable[-1],cable[-2])):
            point,axis=end
            self.assertAlmostEqual(tip[0],point[0]+23*axis[0])
            self.assertAlmostEqual(tip[1],point[1]+23*axis[1])
            tangent=_heading(tip,adjacent)
            self.assertGreater(sum(a*b for a,b in zip(tangent,axis)),.998)
