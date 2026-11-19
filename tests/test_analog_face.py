import importlib.util
import unittest

from submediant.analog_face import analog_controls_for, paint_face_analog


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
        from PIL import Image, ImageDraw

        def render(alpha):
            im = Image.new('RGB', (74, 23))
            panel = {'op': 'lowpass', 'params': {'alphaMilli': alpha}}
            result = paint_face_analog(ImageDraw.Draw(im), (0, 0, 74, 23), panel, 0)
            self.assertEqual(result, ('alphaMilli',))
            return im.tobytes()
        self.assertNotEqual(render(1), render(1000))

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'requires optional Pillow')
    def test_number_is_segments_not_a_font(self):
        from PIL import Image, ImageDraw

        class PanelSpy:
            def __init__(self):
                self.draw = ImageDraw.Draw(Image.new('RGB', (166, 43)))
                self.texts, self.lines = [], []

            def text(self, where, string, **kw):
                self.texts.append(string)
                self.draw.text(where, string, **kw)

            def line(self, points, **kw):
                self.lines.append(kw.get('fill'))
                self.draw.line(points, **kw)

            def __getattr__(self, name):
                return getattr(self.draw, name)

        spy = PanelSpy()
        panel = {'op': 'envelope', 'params': {'attackMs': 250, 'releaseMs': 1900}}
        self.assertEqual(paint_face_analog(spy, (0, 0, 166, 43), panel, .4),
                         ('attackMs', 'releaseMs'))
        self.assertIn('#efad4b', spy.lines)
        self.assertFalse(any(any(ch.isdigit() for ch in text) for text in spy.texts))


if __name__ == '__main__':
    unittest.main()
