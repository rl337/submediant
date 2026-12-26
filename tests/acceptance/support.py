"""Independent observations for piano stop and support studies."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.piano_support import (ControlStops, HousingRadiation, PanelCell, ShearLayer,
                                        ShearPanel)


def reference_board():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/support/mobility.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            'bf70606c55b61c0ee7b8c458fbbf7dfb02049ba26862f302884fdcd53f69f7e0',
            'Changed panel reference')
    data = json.loads(raw)
    ar, ai, br, bi = np.array(data['fields'])
    return np.array(data['correct']), np.array(data['rejected']), np.stack([ar+1j*ai, br+1j*bi])


def expected_stops(travel, mass, press, release):
    bottom = travel/press
    lift = bottom+.04
    times = np.array([bottom, lift+travel/release])
    switches = np.array([.65*bottom, lift+.65*travel/release])
    return times, switches, np.array([press, -release])*mass


def expected_pressure(t, stops, impulses):
    # Differentiate the exact underdamped impulse displacement twice.
    omega = 2*np.pi*220
    wd = np.sqrt(omega**2-20**2)
    delay = t[:, None]-stops
    acceleration = np.exp(-20*delay)*(-40*np.cos(wd*delay)+(800-omega**2)/wd*np.sin(wd*delay))
    return 1.2*.01/(2*np.pi*.6)*(acceleration @ impulses)


OBSERVATIONS = {
    'drive_board': ('probes', 'reference_error', 'symmetry', 'passive', 'wrong_port',
                    'mass_difference', 'changed', 'misplaced', 'mass_error', 'grain'),
    'operate_stops': ('cases', 'impulse_error', 'timing_error', 'radiation_error', 'distance_error',
                      'latches', 'chatter', 'signs'),
}


class SupportActions:
    def __init__(self, panel: ShearPanel, stops: ControlStops, housing: HousingRadiation):
        self.panel, self.stops, self.housing = panel, stops, housing

    def drive_board(self, *, angles_deg: list, hz: list):
        delta, rejected, reference = reference_board()
        board = ShearLayer(.009, 390, .72e9*.83, .039e9*.83, 2.44346095)
        bridge = ShearLayer(.04, 750, 1.06e9*.83, .46e9*.83, 1.91986621)

        def assemble(angle, density):
            rib = ShearLayer(.025, density, .99e9*.83, .077e9*.83, np.radians(angle))
            row = (PanelCell(), PanelCell(rib=rib), PanelCell(bridge=bridge))
            return self.panel.assemble(board, (row,)*3, .3, .2, 16.)

        panels = [assemble(angle, 460.) for angle in angles_deg]
        masses = [np.asarray(panel.cell_masses_kg).reshape(3, 3).sum(axis=0)
                  for panel in [panels[0], assemble(angles_deg[0], 560.)]]
        added = masses[1]-masses[0]
        fields = np.array([[panel.system.mobility(f) for f in hz] for panel in panels])
        require(fields.shape == reference.shape, 'Incomplete field sweep')
        norm = lambda x: np.linalg.norm(x, axis=-2)
        errors = norm(fields-reference)/norm(reference)
        wrong = norm(np.roll(fields, 1, axis=-1)-reference)/norm(reference)
        driving = fields.diagonal(axis1=-2, axis2=-1)
        return dict(probes=errors.size, reference_error=float(errors.max()),
                    symmetry=float(abs(fields-fields.swapaxes(-1, -2)).max()),
                    passive=bool((driving.real >= 0).all()), wrong_port=float(wrong.min()),
                    mass_difference=float(abs(panels[0].system.mass-panels[1].system.mass).max()),
                    changed=float(added[1]), misplaced=float(rejected[2]),
                    mass_error=float(abs(added-delta).max()),
                    grain=float(np.linalg.norm(driving[1]-driving[0])/np.linalg.norm(driving[0])))

    def operate_stops(self, *, speeds_m_s: list, press: float, release: float):
        impulses, clocks, signs, pressure, distance, latches, chatter = [], [], [], [], [], [], []
        for travel, mass in ((.01, .05), (.02, .25)):
            path = np.array([0., .55, .45, 1., .45, .55, 0.])*travel
            for speed, lift in product(speeds_m_s, repeat=2):
                times, switches, loads = expected_stops(travel, mass, speed, lift)
                t = [0., travel/speed, travel/speed+.04, travel/speed+.04+travel/lift]
                trace = self.stops.trace(t, [0., travel, travel, 0.], travel, mass, press, release)
                observed = [a.impulse_ns for a in trace.arrivals]
                require(len(observed) == len(trace.switches_s) == 2, 'Missing or repeated arrival')
                signs.append(observed[0] > 0 > observed[1])
                impulses.append(max(abs(loads-observed)))
                clocks.extend([max(abs(times-[a.time_s for a in trace.arrivals])),
                               max(abs(switches-trace.switches_s))])
                sample = times[-1]+np.arange(960)/48000
                expected = expected_pressure(sample, times, loads)

                def read(metres):
                    return self.housing.pressure(trace.arrivals, sample, mode_hz=220, loss_per_s=20,
                                                 mass_kg=.6, area_m2=.01, distance_m=metres,
                                                 density_kg_m3=1.2)

                near, far = read(1.), read(2.)
                pressure.append(np.linalg.norm(near-expected)/np.linalg.norm(expected))
                distance.append(max(abs(near*.5-far)))
            latches.append(len(self.stops.trace(np.arange(7), path, travel, mass, press,
                                                release).switches_s))
            chatter.append(len(self.stops.trace(np.arange(7), path, travel, mass, .5, .5).switches_s))
        return dict(cases=len(impulses), impulse_error=float(max(impulses)),
                    timing_error=float(max(clocks)), radiation_error=float(max(pressure)),
                    distance_error=float(max(distance)), latches=sum(latches),
                    chatter=sum(chatter), signs=all(signs))
