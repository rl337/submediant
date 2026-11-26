"""Analytic initial conditions and explicit limits of the ukulele string probe."""
from dataclasses import replace
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.plucked_string_model import (UkuleleStringRequest,PluckedStringCompiler,
    PluckedStringModel,PluckedStringRenderer,PluckedStringConfig,PluckedStringOptions,PluckedMode,modal_motion)

SOURCE=Path(__file__).resolve().parents[1]/'examples/instruments/ukulele-string-probe.json'


class PluckedStringModelTests(unittest.TestCase):
    def setUp(self):
        self.request=UkuleleStringRequest.parse(SOURCE.read_text())
        self.compiler=get_injector(PluckedStringConfig()).inject(PluckedStringCompiler)

    def test_initial_shape_release_from_rest_and_modal_ratios(self):
        model=self.compiler.compile(self.request);string=model.strings[0]
        for mode in string.modes:
            self.assertAlmostEqual(mode.frequency_hz/string.modes[0].frequency_hz,mode.harmonic)
            self.assertAlmostEqual(modal_motion(mode,np.array([0.]))[0],mode.amplitude)
            h=1e-9
            derivative=(modal_motion(mode,np.array([h]))-modal_motion(mode,np.array([-h])))/(2*h)
            self.assertLess(abs(derivative[0]),1e-7)
        p=self.request.pluck_fraction;q=self.request.observation_fraction
        # Independent quadrature of the initial triangular string displacement.
        x=np.linspace(0,1,10001);shape=np.where(x<=p,x/p,(1-x)/(1-p))
        for mode in string.modes:
            integrand=shape*np.sin(mode.harmonic*np.pi*x)
            expected=np.sum((integrand[:-1]+integrand[1:])*np.diff(x))*np.sin(mode.harmonic*np.pi*q)
            self.assertAlmostEqual(mode.amplitude,expected,places=7)

    def test_nodes_symmetry_and_nyquist_are_explicit(self):
        renderer=get_injector(PluckedStringConfig()).inject(PluckedStringRenderer)
        for q in (0.,1.):
            boundary=self.compiler.compile(replace(self.request,observation_fraction=q))
            self.assertTrue(all(m.amplitude==0 for s in boundary.strings for m in s.modes))
            np.testing.assert_array_equal(renderer.render(boundary,'string-1').samples,np.zeros(boundary.strings[0].frames))
        center=self.compiler.compile(replace(self.request,pluck_fraction=.5,observation_fraction=.5))
        self.assertTrue(all(abs(m.amplitude)<1e-14 for m in center.strings[0].modes if m.harmonic%2==0))
        a=self.compiler.compile(self.request)
        b=self.compiler.compile(replace(self.request,pluck_fraction=1-self.request.pluck_fraction,
            observation_fraction=1-self.request.observation_fraction))
        np.testing.assert_allclose([m.amplitude for m in a.strings[0].modes],[m.amplitude for m in b.strings[0].modes],atol=1e-15)
        for string in a.strings:
            self.assertTrue(all(m.frequency_hz<.98*12000 for m in string.modes))
            self.assertEqual(len(string.modes)+len(string.pruned_harmonics),self.request.mode_count)

    def test_damping_envelope_and_strongly_damped_release(self):
        mode=PluckedMode(24,10000.,.2,.001)
        # At complete cycles both trigonometric factors return to the initial
        # phase, isolating the exponential decay before any renderer taper.
        values=modal_motion(mode,np.array([0.,.0001,.0002]))
        np.testing.assert_allclose(values/values[0],np.exp(-np.log(1000)*np.array([0.,.1,.2])),atol=1e-15)
        h=1e-10
        derivative=(modal_motion(mode,np.array([h]))-modal_motion(mode,np.array([-h])))/(2*h)
        self.assertLess(abs(derivative[0]),1e-5)
        slow=self.compiler.compile(replace(self.request,damping_slope=0,mode_count=16))
        fast=self.compiler.compile(replace(self.request,damping_slope=.2,mode_count=16))
        self.assertEqual(slow.strings[0].modes[0].t60_seconds,fast.strings[0].modes[0].t60_seconds)
        self.assertLess(fast.strings[0].modes[-1].t60_seconds,slow.strings[0].modes[-1].t60_seconds)

    def test_graph_matches_signed_modal_sum_and_reload(self):
        model=self.compiler.compile(self.request)
        renderer=get_injector(PluckedStringConfig()).inject(PluckedStringRenderer)
        rendered=renderer.render(model,'string-1')
        expected=np.zeros(len(rendered.samples))
        for mode in model.strings[0].modes:
            count=int(np.ceil(mode.t60_seconds*24000));t=np.arange(count)/24000
            values=modal_motion(mode,t);fade=max(2,int(np.ceil(count*.05)))
            values[-fade:]*=np.linspace(1,0,fade)
            expected[:count]+=values*model.output_scale
        np.testing.assert_allclose(rendered.samples,expected,atol=2e-12,rtol=0)
        restored=PluckedStringModel.parse(model.to_json())
        np.testing.assert_array_equal(renderer.render(restored,'string-1').samples,rendered.samples)
        self.assertFalse(rendered.samples.flags.writeable)
        self.assertLess(abs(rendered.samples[-1]),2e-12) # FFT roundoff at the zero-taper endpoint
        with self.assertRaises(ValueError):renderer.render(model,'string-5')

    def test_strict_json_and_preflight_before_graph_execution(self):
        data=json.loads(SOURCE.read_text());data['body']={}
        with self.assertRaises(ValueError):UkuleleStringRequest.parse(json.dumps(data))
        with self.assertRaises(ValueError):UkuleleStringRequest.parse('{"version":1,"version":1}')
        with self.assertRaises(ValueError):replace(self.request,pluck_fraction=0)
        with self.assertRaises(ValueError):PluckedMode(1,11760.,.1,1.)
        class Tiny(PluckedStringConfig):
            def get_plucked_string_options(self):return PluckedStringOptions(max_kernel_frames=1)
        with patch('submediant.plucked_string_model.modal_motion',side_effect=AssertionError('DSP ran')):
            with self.assertRaisesRegex(ValueError,'budget'):
                get_injector(Tiny()).inject(PluckedStringCompiler).compile(self.request)
        model=self.compiler.compile(self.request);data=json.loads(model.to_json())
        data['strings'][0]['modes'][0]['amplitude']+=.01
        with self.assertRaisesRegex(ValueError,'identity'):PluckedStringModel.parse(json.dumps(data))

    def test_actual_injected_renderer_changes_identity_and_audio(self):
        class Quiet(PluckedStringRenderer):
            implementation_id='test.quiet-plucked-string'
            def scale(self,model):return model.output_scale*.5
        class Custom(PluckedStringConfig):
            def get_plucked_string_renderer_class(self):return Quiet
        model=self.compiler.compile(self.request)
        a=get_injector(PluckedStringConfig()).inject(PluckedStringRenderer).render(model,'string-1')
        b=get_injector(Custom()).inject(PluckedStringRenderer).render(model,'string-1')
        self.assertNotEqual(a.identity,b.identity)
        np.testing.assert_array_equal(b.samples,a.samples*.5)
        class Invalid(PluckedStringRenderer):
            def scale(self,model):return float('nan')
        with patch('submediant.plucked_string_model.modal_motion',side_effect=AssertionError('DSP ran')):
            with self.assertRaises(ValueError):Invalid(PluckedStringOptions()).render(model,'string-1')


if __name__=='__main__':unittest.main()
