"""Check how a remote change propagates back to the player."""
from math import prod, tau

import numpy as np

from submediant.component_model import RATE, require
from submediant.wind_acoustics import Cylinder
from submediant.wind_excitation import WindRegister
from submediant.wind_locking import MouthResponse, TravelingBore


OBSERVATIONS = {
    "imposed_pitch": ("arrival", "pitch_hz", "register", "drive_error_pa", "incoming_error_pa", "outgoing_peak_pa"),
    "pressure_echo": ("arrival", "response", "incoming_error_pa", "outgoing_error_pa", "serial_error_pa"),
}


def onset(signal):
    active = np.flatnonzero(abs(signal) > 1e-10)
    return int(active[0]) if len(active) else -1


class LockingActions:
    def __init__(self, bore: TravelingBore, register: WindRegister):
        self.register = register
        self.bore = bore

    def _trace(self, length_m, radii_mm, bell, drive, mouth):
        tubes = tuple(Cylinder(length_m/len(radii_mm), r/1000) for r in radii_mm)
        incoming, outgoing = self.bore.trace(tubes, bell, drive.copy(), mouth)
        for wave in (incoming, outgoing):
            require(wave.shape == drive.shape and np.isfinite(wave).all(), "Invalid pressure trace")
        return incoming.copy(), outgoing.copy()

    def imposed_pitch(self, *, length_m: float, radii_mm: list, bells: list,
                      pitch_hz: float, amplitude_pa: float, frames: int):
        drive = amplitude_pa*np.sin(tau*pitch_hz*np.arange(frames)/RATE)
        (x, a), (y, b) = [self._trace(length_m, radii_mm, bell, drive, MouthResponse()) for bell in bells]
        delay = round(2*length_m*RATE/344)
        # The second bell echo has not yet returned. This control uses a uniform tube.
        require(len(set(radii_mm)) == 1 and 0 < 2*delay <= frames, "Expected a full first echo")
        expected = (bells[1]-bells[0])*drive[:delay]
        label = self.register.classify(a, round(RATE/pitch_hz), .001, .96)
        return dict(register=label, arrival=onset(y-x), pitch_hz=np.argmax(abs(np.fft.rfft(a)))*RATE/frames,
                    drive_error_pa=max(np.max(abs(a-drive)), np.max(abs(b-drive))),
                    incoming_error_pa=np.max(abs((y-x)[delay:2*delay]-expected)),
                    outgoing_peak_pa=np.max(abs(b-a)))

    def pressure_echo(self, *, length_m: float, radii_mm: list, bells: list, launch_pa: float,
                      gain: float, resonance_hz: float, decay: float, samples: int):
        delay = round(2*length_m*RATE/344)
        require(0 < samples <= delay/len(radii_mm), "First echo must end before internal returns")
        drive = np.zeros(delay+samples)
        drive[0] = launch_pa

        def difference(player):
            (x, a), (y, b) = [self._trace(length_m, radii_mm, bell, drive, player) for bell in bells]
            return y-x, b-a

        incoming, outgoing = difference(MouthResponse(gain, resonance_hz, decay))
        serial_in, serial_out = difference(MouthResponse())
        # Closed-form first round trip, independent of the delay-line recursion.
        areas = np.square(radii_mm)
        transmission = prod(4*a*b/(a+b)**2 for a, b in zip(areas, areas[1:]))
        incident = np.zeros(samples)
        incident[0] = launch_pa*(bells[1]-bells[0])*transmission
        expected = gain*incident
        if resonance_hz:
            angle = tau*resonance_hz/RATE
            n = np.arange(samples)
            expected = gain*incident[0]*np.exp(-decay*angle*n)*np.sin((n+1)*angle)/np.sin(angle)
        require(onset(serial_in) == delay and onset(serial_out) == -1, "Invalid prescribed source")
        return dict(arrival=onset(incoming), response=onset(outgoing),
                    incoming_error_pa=max(np.max(abs(v[delay:]-incident)) for v in (incoming, serial_in)),
                    outgoing_error_pa=np.max(abs(outgoing[delay:]-expected)),
                    serial_error_pa=np.max(abs(serial_out[delay:]-expected)))
