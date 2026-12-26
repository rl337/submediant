"""Convert a hand position in metres to a normalized guitar excitation."""
from math import isfinite

from pyiv import Config

from .component_model import require


class SaddleControl:
    def fraction(self, open_length_m: float, fret: int, distance_m: float) -> float:
        """Keep saddle distance fixed on equal-tempered frets without changing tuning."""
        require(type(fret) is int and 0 <= fret <= 24, 'Invalid guitar fret')
        require(isfinite(open_length_m) and isfinite(distance_m) and open_length_m > 0,
                'Invalid guitar geometry')
        fraction = distance_m / (open_length_m * 2**(-fret/12))
        require(.05 <= fraction <= .45, 'Outside normalized guitar pluck range')
        return float(fraction)


class SaddleConfig(Config):
    def get_saddle_control_class(self): return SaddleControl

    def configure(self):
        super().configure()
        self.register(SaddleControl, self.get_saddle_control_class(), singleton=True)
