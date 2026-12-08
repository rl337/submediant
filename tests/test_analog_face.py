import importlib.util
import unittest

from submediant.analog_face import analog_controls_for, paint_face_analog
from submediant.legacy_chart_artwork import Drawing
from submediant.equipment_pack_artwork import EquipmentPackArtwork
from submediant.skin_model import ATOMCORE

def drawing(image):return Drawing(image,EquipmentPackArtwork(),ATOMCORE)


class AtomcoreParameters(unittest.TestCase):
    def test_waveform_switch_positions_and_non_control_exclusion(self):
        species = ('sine', 'triangle', 'square', 'sawtooth', 'noise')
        controls = [analog_controls_for({'op': op})[0] for op in species]
        self.assertEqual([x.position for x in controls], [0, .25, .5, .75, 1])
        self.assertEqual({x.key for x in controls}, {'op'})
        self.assertEqual([x.key for x in analog_controls_for({
            'op': 'transport', 'params': {'durationMs': 800, 'points': [{}, {}]}
        })], ['durationMs'])

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'requires optional Pillow')
    def test_compact_dial_moves_when_its_actual_value_changes(self):
        from PIL import Image

        def render(alpha):
            im = Image.new('RGB', (74, 23))
            panel = {'op': 'lowpass', 'params': {'alphaMilli': alpha}}
            result = paint_face_analog(drawing(im), (0, 0, 74, 23), panel, 0)
            self.assertEqual(result, ('alphaMilli',))
            return im.tobytes()
        self.assertNotEqual(render(1), render(1000))

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'requires optional Pillow')
    def test_number_is_segments_not_a_font(self):
        from PIL import Image

        from unittest.mock import patch
        image=Image.new('RGB',(166,43));canvas=drawing(image)
        panel = {'op': 'envelope', 'params': {'attackMs': 250, 'releaseMs': 1900}}
        with patch.object(canvas,'digits',wraps=canvas.digits) as digits:
            self.assertEqual(paint_face_analog(canvas,(0,0,166,43),panel,.4),('attackMs','releaseMs'))
        self.assertEqual([c.args[1] for c in digits.call_args_list],['250','1.9'])
        self.assertIsNotNone(image.getbbox())

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'requires optional Pillow')
    def test_compact_shared_widgets_fit_without_changing_samples(self):
        from PIL import Image
        import numpy as np
        from submediant.crt import paint_crt_monitor
        from submediant.legacy_chart_artwork import scope, spectrum
        samples=np.array([-32768,0,32767]*180,dtype=np.int32)
        original=samples.copy()
        for kind in ('digits','scope','spectrum','crt'):
            with self.subTest(kind=kind):
                image=Image.new('RGB',(160,80));canvas=drawing(image)
                if kind=='digits':canvas.digits((10,10,24,9),'-1.9','#efad4b')
                elif kind=='scope':scope(canvas,(10,10,24,6),samples,'#55dc70')
                elif kind=='spectrum':spectrum(canvas,(10,10,24,6),(.2,.8),(1.,1.),'#55dc70')
                else:paint_crt_monitor(canvas,(10,10,126,38),samples)
                bounds=image.getbbox()
                self.assertIsNotNone(bounds)
                self.assertGreaterEqual(bounds[0],10)
                self.assertGreaterEqual(bounds[1],10)
                self.assertLessEqual(bounds[2],136 if kind=='crt' else 34)
                self.assertLessEqual(bounds[3],48 if kind=='crt' else 19)
                np.testing.assert_array_equal(samples,original)


if __name__ == '__main__':
    unittest.main()
