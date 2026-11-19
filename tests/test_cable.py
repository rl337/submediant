"""Physical cable geometry: keep rigid connector directions and rounded slack."""
import math
import unittest

from submediant.physical import _extended, cable_path


def turns(path):
    vectors=[]
    for a,b in zip(path,path[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if math.hypot(dx,dy)>1e-7:
            vectors.append(math.atan2(dy,dx))
    return [abs(math.atan2(math.sin(b-a),math.cos(b-a))) for a,b in zip(vectors,vectors[1:])]


class PhysicalCableTests(unittest.TestCase):
    def test_departures_and_arrivals_respect_plug(self):
        a=((50,40),'right')
        b=((320,240),'right')
        path=cable_path(a,b,((430,105),(430,240)))
        self.assertEqual(path[0],_extended(a))
        self.assertEqual(path[-1],_extended(b))
        self.assertEqual(path[0][1],path[1][1])
        self.assertGreater(path[1][0],path[0][0])
        self.assertEqual(path[-1][1],path[-2][1])
        self.assertGreater(path[-2][0],path[-1][0])
        self.assertLess(max(turns(path)),math.radians(22))

    def test_slack_preserves_smooth_tangents_and_adds_length(self):
        a=((31,50),'right')
        b=((262,180),'left')
        via=((128,96),(172,165))
        open_path=cable_path(a,b,via)
        coil=cable_path(a,b,via,coil=True)
        measures=lambda p:sum(math.dist(s,t) for s,t in zip(p,p[1:]))
        self.assertGreater(measures(coil)-measures(open_path),145)
        self.assertLess(max(turns(coil)),math.radians(22))


if __name__=='__main__':
    unittest.main()
