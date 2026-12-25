"""Observe named guitar courses before electrical filtering or note release."""
from dataclasses import replace
from functools import cached_property

from submediant.component_model import integer
from submediant.guitar_candidate import GuitarPhysicsCompiler
from submediant.guitar_scale import BridgeLoad
from submediant.physical_modeler import ModelingRequest

from .catalog import ROOT


OBSERVATIONS = {
    "course_partial": ("frequency_millihz", "pickup_magnitude"),
    "pluck_anchor": ("same_modes", "same_tuning_and_decay", "fractional_magnitude",
                     "fixed_magnitude"),
    "bridge_decay": ("zero_shape_matches", "same_tuning", "minimum_extra_per_s",
                     "fundamental_extra_milli_per_s", "second_extra_milli_per_s", "third_extra_milli_per_s",
                     "shorter_fundamental"),
}


class GuitarActions:
    """Use the same six-course request for isolated geometry and load comparisons."""

    def __init__(self, compiler: GuitarPhysicsCompiler):
        self.compiler = compiler

    @cached_property
    def model(self):
        path = ROOT / "examples/instruments/modeler-stiff-guitar.json"
        return ModelingRequest.parse(path.read_text(encoding="utf-8")).hypothesis

    def _modes(self, model, course, fret):
        integer(course, 1, 6, "physical course")
        pitch = model.tuning[course - 1] + fret
        return self.compiler.string_modes(model, pitch, f"string-{course}")

    def course_partial(self, *, course: int, fret: int, harmonic: int) -> dict:
        modes = self._modes(replace(self.model, bridge_load=None), course, fret)
        integer(harmonic, 1, len(modes), "harmonic")
        mode = modes[harmonic - 1]
        return {"frequency_millihz": round(mode.frequency_hz * 1000),
                "pickup_magnitude": abs(mode.velocity_coefficient)}

    def pluck_anchor(self, *, course: int, fret: int, fraction: float, harmonic: int) -> dict:
        free = replace(self.model, bridge_load=None, pluck_fraction=fraction, pluck_anchor=None)
        a = self._modes(free, course, fret)
        b = self._modes(replace(free, pluck_anchor="saddle"), course, fret)
        integer(harmonic, 1, len(a), "harmonic")
        return {
            "same_modes": a == b,
            "same_tuning_and_decay": all((x.frequency_hz, x.gamma) == (y.frequency_hz, y.gamma)
                                         for x, y in zip(a, b, strict=True)),
            "fractional_magnitude": abs(a[harmonic - 1].velocity_coefficient),
            "fixed_magnitude": abs(b[harmonic - 1].velocity_coefficient),
        }

    def bridge_decay(self, *, course: int, fret: int) -> dict:
        muted = BridgeLoad(tuple(replace(mode, shape=(0.,) * 6)
                                 for mode in self.model.bridge_load.modes))
        baseline, silent, loaded = (
            self._modes(replace(self.model, bridge_load=load), course, fret)
            for load in (None, muted, self.model.bridge_load)
        )
        extra = [b.gamma - a.gamma for a, b in zip(baseline, loaded, strict=True)]
        return {
            "zero_shape_matches": baseline == silent,
            "same_tuning": all(a.frequency_hz == b.frequency_hz
                               for a, b in zip(baseline, loaded, strict=True)),
            "minimum_extra_per_s": min(extra),
            "fundamental_extra_milli_per_s": round(1000 * extra[0]),
            "second_extra_milli_per_s": round(1000 * extra[1]),
            "third_extra_milli_per_s": round(1000 * extra[2]),
            "shorter_fundamental": loaded[0].frames < baseline[0].frames,
        }
