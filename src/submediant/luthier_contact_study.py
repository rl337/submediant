"""L2-C01. Equal-delay rejection in the high-rate mechanical observation path."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.signal import firwin, freqz

from .component_model import RATE, require
from .luthier_contact import HammerContact, ContactResolution
from .piano_hammer import PianoHammer


PROTOCOL = dict(
    id='L2-C01-v1', factors=[2,4,8,16], output_rate_hz=RATE, grid_hz=10,
    hypothesis='Reduce worst combined stopband leakage by at least 6 dB at every rate',
    passband_end_hz=8000, stopband_start_hz=14000,
    max_fir_deviation_db=.30, minimum_reduction_db=6.,
    delay_frames=8, extra_bins=16, max_relative_impulse_error=1e-12,
    contact_hz=[110.,440.,1760.], velocity=.8,
    scope='Synthetic filter response including bin average. No perceptual or corpus inference.')


def measure(contact, taps):
    """Compare FIR and combined bin response on the identical physical frequency grid."""
    factor = contact.resolution.factor
    rate = RATE*factor
    hz = np.arange(0,rate//2+1,PROTOCOL['grid_hz'])
    taps = np.asarray(taps)
    require(taps.shape == (16*factor+1,) and np.allclose(taps,taps[::-1],rtol=0,atol=1e-13)
            and np.isfinite(taps).all(), 'Invalid linear phase filter')
    _, response = freqz(taps,worN=hz,fs=rate)
    _, averaging = freqz(np.ones(factor)/factor,worN=hz,fs=rate)
    stop = hz >= PROTOCOL['stopband_start_hz']
    combined = abs(response*averaging)
    peak = np.max(combined[stop])
    ripple = abs(20*np.log10(abs(response[hz<=PROTOCOL['passband_end_hz']])))
    hammer = PianoHammer()
    raw = HammerContact(ContactResolution(factor,False))
    impulses = []
    for f in PROTOCOL['contact_hz']:
        reference = raw.force(hammer,f,PROTOCOL['velocity'])
        filtered = contact.force(hammer,f,PROTOCOL['velocity'])
        impulses.append(dict(hz=f, extra_bins=len(filtered)-len(reference),
                             relative_error=abs(float(filtered.sum()/reference.sum()-1)),
                             force_sha256=sha256(filtered.astype('<f8').tobytes()).hexdigest()))
    return dict(factor=factor, delay_frames=(len(taps)-1)/(2*factor),
                coefficients_sha256=sha256(taps.astype('<f8').tobytes()).hexdigest(),
                worst_stop_db=float(20*np.log10(peak)),
                worst_stop_hz=int(hz[stop][np.argmax(combined[stop])]),
                worst_pass_deviation_db=float(ripple.max()), impulses=impulses)


class ContactMeasurement:
    """Measure the unchanged v1 lowpass with the original bin averaging and hammer."""
    def baseline(self):
        rows = []
        for factor in PROTOCOL['factors']:
            native = HammerContact(ContactResolution(factor,True))
            rows.append(measure(native,firwin(16*factor+1,.9/factor)))
        return dict(protocol=PROTOCOL, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
