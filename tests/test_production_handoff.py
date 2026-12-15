"""The real ownership round trip is an artifact DAG, never a project cycle."""
from dataclasses import replace
from fractions import Fraction
import unittest
from submediant.production_handoff import Artifact, ArtifactKey, ArtifactClock, CoordinateFrame, Handoff


class ProductionHandoffTests(unittest.TestCase):
    def artifact(self,producer,edition,name,parents=(),rate=(48000,1),frames=10368000):
        key=ArtifactKey(producer,'riverbed',edition,name,'1'*64)
        return Artifact(key,name+'.json','timeline','example/1',tuple(parents),ArtifactClock('riverbed',rate,0,frames,(0,1)),None)

    def test_score_scene_spatial_roundtrip_and_old_editions(self):
        score=self.artifact('submediant','score-v1','score')
        scene=self.artifact('waxworks','film-v1','camera',(score.key,),rate=(24,1),frames=5184)
        mix=self.artifact('submediant','audio-v2','mix',(score.key,scene.key))
        graph=Handoff((mix.key,),(score,scene,mix));graph.validate()
        self.assertEqual(Handoff.from_dict(graph.to_dict()),graph)
        # A newer edition does not change or invalidate this intact old receipt.
        newer=replace(score,key=replace(score.key,edition='score-v2',sha256='2'*64))
        Handoff((newer.key,),(newer,)).validate();graph.validate()

    def test_cycles_missing_parents_and_identity_collisions_fail(self):
        score=self.artifact('submediant','v1','score')
        for nodes in [(replace(score,parents=(score.key,)),),(replace(score,parents=(replace(score.key,id='missing'),)),),(score,replace(score,key=replace(score.key,sha256='2'*64)))]:
            with self.subTest(nodes=nodes),self.assertRaises(ValueError):
                Handoff((score.key,),nodes).validate()

    def test_rational_clocks_offsets_and_frame_origins(self):
        audio=ArtifactClock('riverbed',(48000,1),0,10368000,(0,1))
        picture=ArtifactClock('riverbed',(24,1),1,5184,(0,1))
        self.assertEqual(audio.seconds(480000),picture.seconds(241))
        self.assertEqual(audio.frame_at(picture.seconds(241)),480000)
        ntsc=ArtifactClock('ntsc',(30000,1001),0,30000,(-1,2))
        self.assertEqual(ntsc.seconds(30000),Fraction(2001,2))
        for rate in [(0,1),(24,0),(True,1)]:
            with self.subTest(rate=rate),self.assertRaises(ValueError):replace(audio,rate=rate)

    def test_partial_coverage_needs_an_explicit_policy(self):
        score=self.artifact('submediant','score-v1','score')
        camera=self.artifact('waxworks','film-v1','camera',(score.key,),rate=(24,1),frames=24*8)
        camera=replace(camera,clock=replace(camera.clock,offset=(12,1)))
        mix=self.artifact('submediant','audio-v2','mix',(camera.key,))
        with self.assertRaisesRegex(ValueError,'cover'):Handoff((mix.key,),(score,camera,mix)).validate()
        report=Handoff((mix.key,),(score,camera,replace(mix,coverage_policy='overlap'))).validate()
        self.assertTrue(any(row['coverage']=='partial' for row in report))

    def test_coordinate_transform_is_explicit_and_invertible(self):
        frame=CoordinateFrame('centimetres','right-handed-z-up',(.01,0,0,0,0,.01,0,0,0,0,.01,0,0,0,0,1))
        self.assertEqual(frame.canonical_point((100,200,300)),(1.,2.,3.))
        with self.assertRaises(ValueError):replace(frame,to_canonical=(0.,)*16)
        with self.assertRaises(ValueError):replace(frame,to_canonical=(float('nan'),)+frame.to_canonical[1:])
