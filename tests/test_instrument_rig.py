"""Definition-driven casing and reporting for the instrument view."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace as Group

from submediant.instrument_rig import KIT_BOX, _display_box, _kit_meter_box, _page, _port_labels, component_section_pages, rig_pages


class InstrumentRigLayoutTests(unittest.TestCase):
    def groups(self, count, kind, defined=True, group_id="test", title="Example chassis"):
        return [Group(key=f"{group_id}/{i}", kind=kind, label=f"custom_{i}",
                      defined=defined, group_id=group_id, group_label=title)
                for i in range(count)]

    def test_drum_meter_and_peak_marks_stay_inside_glass(self):
        rack=KIT_BOX
        gx,gy,gw,gh=_display_box(rack)
        for count in range(1,9):
            width=(rack[2]-37)/count
            for i in range(count):
                for compact in (False,True):
                    x,y,w,h=_kit_meter_box(rack,int(rack[0]+19+i*width),int(width),compact)
                    self.assertGreaterEqual(x,gx+4)
                    self.assertGreater(y,gy)
                    self.assertLessEqual(x+w,gx+gw-4)
                    self.assertLessEqual(y+h,gy+gh-4)
                    if compact:
                        # Clear the authored face and its boundary labels.
                        self.assertGreaterEqual(y,rack[1]+46+rack[3]-74)

    def test_component_face_paging_preserves_authored_sections_and_boundaries(self):
        stages=tuple(Group(id=k,label=k) for k in ("mixer","amp","tone","delay","output"))
        component=Group(sections=stages,ports=(
            {"id":"in","direction":"in","label":"Line in"},
            {"id":"out","direction":"out","label":"Amp out"},
        ))
        self.assertEqual(component_section_pages(component,2),
                         (stages[:2],stages[2:4],stages[4:]))
        self.assertEqual(_port_labels(component,"in"),("Line in",))
        self.assertEqual(_port_labels(component,"out"),("Amp out",))
        self.assertEqual(component_section_pages(None,2),())

    def test_declared_internal_sections_do_not_create_patch_cables(self):
        import numpy as np
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is optional")
        from submediant.instrument_rig import draw_instrument_rig
        from submediant.visual import Board, font, _scope, _meter, _tube, _gain, _slice, _time, _columns
        samples = np.resize(np.array([-2000, 0, 4000], dtype=np.int32), (800,))
        trace=Group(start_frame=0,stop_frame=800,nodes=[],signals={"music":samples,"output":samples})
        board=Board(trace,"vacuum-tube-core","Fixture")
        board._floor=Image.new("RGB",(1280,720))
        channel=Group(key="voices/device",kind="music",defined=True,group_id="voices",group_label="Voices",
                      label="Device",start_frame=0,nodes=(),settings=(),samples=samples)
        board.instruments=[channel]
        args=(font,_scope,_meter,board._spectrum,_tube,_gain,_slice,_time,_columns)
        with patch("submediant.physical._cable") as cable:
            plain=draw_instrument_rig(board,0,800,args)
            before=cable.call_count
            self.assertEqual(before,3)  # Device → Voice mixer → Master → Output monitor.
            first=Group(label="Mixer",nodes=(),settings=({"id":"m","op":"mix","params":{"weights":{"a":1000}}},))
            second=Group(label="Amplifier",nodes=(),settings=({"id":"a","op":"gain","params":{"gainMilli":900}},))
            channel.component=Group(label="Mixer and amp",sections=(first,second),ports=(
                {"id":"out","direction":"out","label":"Main out"},))
            cable.reset_mock()
            grouped=draw_instrument_rig(board,0,800,args)
            self.assertEqual(cable.call_count,before)
        self.assertNotEqual(plain.tobytes(),grouped.tobytes())

    def test_all_channels_get_a_readable_page(self):
        voice=self.groups(15,"music",group_id="voices")
        drum=self.groups(23,"drum",group_id="rack")
        v,d=rig_pages(voice+drum)
        self.assertGreater(len(v),1)
        self.assertGreater(len(d),1)
        self.assertEqual([g for p in v for g in p.channels],voice)
        self.assertEqual([g for p in d for g in p.channels],drum)
        self.assertEqual([p.index for p in d],list(range(1,len(d)+1)))
        self.assertEqual(_page(d,100,100,400).index,1)
        self.assertEqual(_page(d,399,100,400).index,len(d))
        self.assertTrue(all(p.enclosure for p in d))
        self.assertTrue(all(p.label=="Example chassis" for p in d))

    def test_generic_roots_do_not_get_invented_cases(self):
        voice=self.groups(2,"music",False,group_id="raw-voices")
        drums=self.groups(3,"drum",False,group_id="raw-drums")
        v,d=rig_pages(voice+drums)
        self.assertEqual(v[0].label,"MUSIC / SOURCE DEVICES")
        self.assertFalse(d[0].enclosure)
        self.assertEqual(len(d[0].channels),3)
        self.assertEqual([g.label for g in d[0].channels],["custom_0","custom_1","custom_2"])

    def test_distinct_casing_groups_with_same_authored_label_stay_separate(self):
        one=self.groups(2,"drum",True,"left")
        two=self.groups(3,"drum",True,"right")
        _,d=rig_pages(one+two)
        self.assertEqual([list(p.channels) for p in d],[one,two])


if __name__=="__main__":
    unittest.main()
