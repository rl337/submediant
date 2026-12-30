"""Phase-aware radiation for the fitted equivalent piano soundboard."""
from dataclasses import dataclass, fields as dataclass_fields
import math

import numpy as np

from .component_model import RATE, number, require
from .instrument_description import fields
from .piano_physical_observation import PianoPanelObservation

SOUND_SPEED = 343.
AIR_DENSITY = 1.2


@dataclass(frozen=True)
class PianoRadiationProfile:
    bridge_x: float
    bridge_y: float
    frequency_scale: float
    transverse_rigidity_scale: float
    loss_scale: float
    view_x: float
    view_y: float

    def __post_init__(self):
        for field, low, high in (
            ('bridge_x', .30, .48), ('bridge_y', .20, .38),
            ('frequency_scale', .80, 1.20), ('transverse_rigidity_scale', .70, 1.30),
            ('loss_scale', .65, 1.65), ('view_x', -.50, .50), ('view_y', -.50, .50),
        ):
            number(getattr(self, field), low, high, field)

    @classmethod
    def parse(cls, data):
        fields(data, tuple(f.name for f in dataclass_fields(cls)), 'piano radiation profile')
        return cls(**data)

    @property
    def frames(self):
        return RATE * 3 // 5

    def parameters(self):
        return tuple(getattr(self, f.name) for f in dataclass_fields(self))

    def local_mobility(self, frequencies):
        return PanelRadiationTransfer(frequencies,11000.).local_mobility(self.parameters())

    def kernel(self):
        """A finite sampled impulse response with nonnegative patch delays."""
        return PanelRadiationTransfer.kernel(self)


def sine_integral(order, length, wave_number):
    """Integral of sin(n pi x/L) exp(i k x) from 0 to L."""
    phase = length * wave_number[:, None]
    plus = phase + np.pi * order
    minus = phase - np.pi * order
    return length/(2j) * (np.exp(.5j*plus)*np.sinc(plus/(2*np.pi))
                          - np.exp(.5j*minus)*np.sinc(minus/(2*np.pi)))

class PanelRadiationTransfer:
    """Fixed modal inventory to keep gradients continuous across the search."""

    integral = staticmethod(sine_integral)

    @classmethod
    def kernel(cls, profile: PianoRadiationProfile):
        board = PianoPanelObservation()
        params = profile.parameters()
        # Relative far-field phases can advance a patch. Add a common
        # propagation delay so the nearest patch has nonnegative delay.
        span = (abs(profile.view_x)*board.length_m + abs(profile.view_y)*board.width_m)
        advance = max(0.,profile.view_x*board.length_m) + max(0.,profile.view_y*board.width_m)
        delay = 2/RATE + advance/SOUND_SPEED
        nfft = 32768
        freqs = np.fft.rfftfreq(nfft,1/RATE)
        response = np.empty(len(freqs),complex)
        for start in range(0,len(freqs),128):
            block = freqs[start:start+128]
            transfer = cls(block,11000.)
            response[start:start+len(block)] = transfer.pressure(params)*np.exp(-2j*np.pi*block*delay)
        impulse = np.fft.irfft(response,nfft)[:profile.frames]
        fade = RATE//50
        impulse[-fade:] *= .5+.5*np.cos(np.linspace(0,math.pi,fade))
        require(np.isfinite(impulse).all() and span/SOUND_SPEED < profile.frames/RATE,
                'Invalid piano radiation kernel')
        return impulse

    def __init__(self, frequencies, mode_limit):
        panel = PianoPanelObservation()
        length,width = panel.length_m,panel.width_m
        self.length,self.width = length,width
        self.mass = panel.thickness_m*panel.density_kg_m3*length*width/4
        bend_x,bend_y = (e*panel.thickness_m**3/(12*.95)
                         for e in (panel.longitudinal_pa,panel.transverse_pa))
        m,n = (a.ravel() for a in np.meshgrid(np.arange(1,81),np.arange(1,81),indexing='ij'))
        px = np.sqrt(bend_x)*(m/length)**2
        py = np.sqrt(bend_y)*(n/width)**2
        self.w_scale = (panel.ribs_frequency_ratio*np.pi**2/
                        np.sqrt(panel.thickness_m*panel.density_kg_m3))
        keep = (px+py)*self.w_scale/(2*np.pi) <= mode_limit
        self.m,self.n = m[keep],n[keep]
        self.px,self.py = px[keep],py[keep]
        self.omega = 2*np.pi*frequencies
        self.wave = self.omega/SOUND_SPEED
        self.compact = 4*length*width/(np.pi**2*self.m*self.n)*(self.m%2)*(self.n%2)
        self.last_view = None

    def modal_receptance(self, params):
        x,y,scale,transverse,loss,_,_ = params
        natural = scale*self.w_scale*(self.px+self.py*np.sqrt(transverse))
        gamma = loss*np.log(1000)/np.clip(.34*(320*np.pi/natural)**.38,.025,.58)
        source = np.sin(np.pi*self.m*x)*np.sin(np.pi*self.n*y)
        w = self.omega[:,None]
        receptance = source/(natural**2-w**2+2j*gamma*w)
        return source,receptance

    def local_mobility(self, params):
        source,receptance = self.modal_receptance(params)
        return 1j*self.omega/self.mass*np.sum(receptance*source,axis=1)

    def pressure(self, params):
        _,receptance = self.modal_receptance(params)
        vx,vy = params[-2:]
        if (vx,vy) == (0,0):
            area = self.compact
        else:
            if self.last_view != (vx,vy):
                self.last_area = (self.integral(self.m,self.length,self.wave*vx)*
                                  self.integral(self.n,self.width,self.wave*vy))
                self.last_view = (vx,vy)
            area = self.last_area
        pressure = -self.omega**2*AIR_DENSITY/(2*np.pi*self.mass)*np.sum(receptance*area,axis=1)
        return pressure

    def power(self, params):
        return abs(self.pressure(params))**2


class GroupedPanelTransfer(PanelRadiationTransfer):
    """Evaluate each spatial order once per axis, then restore modal order."""
    implementation_id = 'submediant.grouped-panel-transfer-v1'

    @staticmethod
    def integral(order, length, wave_number):
        unique, inverse = np.unique(order, return_inverse=True)
        return sine_integral(unique, length, wave_number).take(inverse, axis=1)
