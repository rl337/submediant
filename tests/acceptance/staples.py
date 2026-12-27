"""Observations of the isolated oboe bell on an identical attack clock."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from submediant.staple_motion import BellPipe, Blade, StapleMotion
from submediant.wind_acoustics import Cylinder


def observe(signal):
    blocks = np.reshape(signal, (6, 1024))
    t = np.arange(1024)/48000
    harmonics = 440*2**(-11/12)*np.array([1, 2, 5])
    z = blocks@np.exp(-2j*np.pi*np.outer(t, harmonics))/1024
    return np.column_stack((np.sqrt(np.mean(blocks**2, axis=1)), z.real, z.imag))


def closed_pipe():
    f = 440*2**(-11/12)
    cone = 343/(2*f)-3*.032-.6133*.019
    tip = cone*(.0012/.0075)
    seam = cone-2.5*343/48000
    edges = [tip]
    while edges[-1]*1.15 < seam-.01:
        edges.append(edges[-1]*1.15)
    # The first 2.11-frame section falls below the 2.5-frame spacing rule.
    del edges[1]
    edges.extend((seam, cone))
    segments = [Cylinder(b-a, .0075*(a+b)/(2*cone)) for a, b in zip(edges, edges[1:])]
    segments.extend(Cylinder(.032, .0075+.0115*t) for t in (.2, .5, 1.))
    return BellPipe(tuple(segments), 343., 1., f), tip


def attack(engine, loss):
    pipe, tip = closed_pipe()
    t = np.arange(6144)/48000
    rise = np.minimum(t/.015, 1.)
    pressure = .51*.6
    source = (pressure+.5*(.9-pressure)*np.exp(-t/.03))*rise**2*(3-2*rise)
    return engine.radiated(pipe, Blade(3000., 1.85, .5, .0012, tip, loss), 48000,
                           source, np.full_like(t, 1.2*2.2), 1.5*2.2)


OBSERVATIONS = {'staple_attack': ('base', 'loss', 'reserve', 'unchanged')}


class StaplesActions:
    def __init__(self, engine: StapleMotion):
        self.engine = engine

    def staple_attack(self):
        raw = (Path(__file__).parents[1]/'fixtures/staples/bell.json').read_bytes()
        if sha256(raw).hexdigest() != '2fdc47b712a0c90cf7cdcfaaa9097ef3dc93cc1e8201b2201b06cb39751bc607':
            raise ValueError('Changed staple reference')
        expected = np.array(json.loads(raw))
        actual = np.array([observe(attack(self.engine, loss)) for loss in (0., .5, 2.)])
        scale = np.linalg.norm(expected, axis=2)
        errors = np.linalg.norm(actual-expected, axis=2)/scale
        unchanged = np.linalg.norm(actual[0]-expected[-1], axis=1)/scale[-1]
        return dict(base=max(errors[0]), loss=max(errors[1]), reserve=max(errors[2]),
                    unchanged=max(unchanged))
