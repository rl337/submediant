"""Native family design services. See the Luthier2 guide for upstream credit.

Resolved profiles carry hypotheses. No fitting data is read by these services.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from scipy.linalg import block_diag, eigh

from .component_model import identity, integer, number, require
from .luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, MechanicalSystem, Soundboard
from .luthier_geometry_body import CoupledBodyGeometry
from .luthier_strings import InstrumentCondition
from .piano_string_scale import PianoStringScale
from .sonic_model import SonicModel


@dataclass(frozen=True)
class BridgeDesign:
    """Executable bridge with provenance for playback or measurement."""
    system: MechanicalSystem
    inputs_sha256: str
    implementations: tuple[str,...]
    mode_hz: tuple[float,...]
    omitted_axial: tuple[int,...] = ()


class FamilyDesigner:
    """Apply native typed instrument descriptions to the shared mechanical solver."""
    implementation_id = 'submediant.family-design-v1'

    def __init__(self, assembler: BridgeAssembler, solver: BridgeSolver):
        self.assembler, self.solver = assembler, solver

    def _design(self, system, inputs, centers, count, omitted=()):
        if count is not None:
            system = self.solver.preview(system,centers,count)
        hz = np.sqrt(eigh(system.stiffness,system.mass,eigvals_only=True))/(2*np.pi)
        ids = (self.implementation_id,self.assembler.implementation_id,self.solver.implementation_id)
        return BridgeDesign(system,identity((inputs,count,ids)),ids,tuple(map(float,hz)),omitted)

    def piano(self, scale: PianoStringScale, pitches: tuple[int,...], board: Soundboard,
              *, preview_modes=None, axial_speed_m_s=5050.):
        """Use one effective wire per key. Omit axial waves above the observation band."""
        require(isinstance(scale,PianoStringScale) and type(pitches) is tuple
                and 1 <= len(pitches) <= 24 and len(set(pitches)) == len(pitches),
                'Expected a distinct piano key group')
        number(axial_speed_m_s,2000,6500,'axial wave speed')
        strings, omitted = [], []
        for pitch in pitches:
            integer(pitch,21,108,'piano key')
            hz = 440*2**((pitch-69)/12)
            length,_,_,density = scale.properties(pitch,hz)
            axial = axial_speed_m_s/(2*length)
            if axial > 10000 or axial < hz:
                omitted.append(pitch)
                axial = None
            strings.append(BridgeString(hz,(pitch-21)/87,length*density/2,axial_hz=axial))
        system = self.assembler.assemble(board,tuple(strings))
        return self._design(system,(scale,pitches,board,axial_speed_m_s),
                            [s.hz for s in strings],preview_modes,tuple(omitted))

    def bowed(self, body: CoupledBodyGeometry, strings: tuple[BridgeString,...], *, preview_modes=None):
        """Tie single lateral coordinates to the native two-foot rocking port."""
        require(type(body) is CoupledBodyGeometry and type(strings) is tuple and 1 <= len(strings) <= 12
                and all(type(s) is BridgeString and s.axial_hz is None and s.angle_rad == 0
                        for s in strings), 'Bowed adapter supports lateral coordinates only')
        masses,k,rocking,areas,_ = body.mechanical()
        mass = np.diag(masses)
        values,vectors = eigh(k,mass)
        shapes = mass@vectors
        damping = (shapes*(2*body.damping_ratio*np.sqrt(values)))@shapes.T
        count = len(strings)
        inertia = np.diag([s.mass_kg for s in strings])
        elastic = block_diag(inertia@np.diag([(2*np.pi*s.hz)**2 for s in strings]),k)
        for i,string in enumerate(strings):
            # Interpolate the differential foot loading across the bridge.
            station = (string.position-.5)*body.bridge_foot_spacing_m/body.equivalent_width_m
            attachment = rocking.copy()
            attachment[0] += math.sin(math.pi*body.bridge_length_fraction)*math.cos(math.pi*station)
            extension = np.r_[np.eye(count)[i],-attachment]
            elastic += string.spring_n_m*np.outer(extension,extension)
        ports = block_diag(np.eye(count),areas[:,None])
        system = MechanicalSystem(block_diag(inertia,mass), elastic,
            block_diag(inertia@np.diag([s.loss_per_s for s in strings]),damping),ports)
        return self._design(system,(body,strings),[s.hz for s in strings],preview_modes)

    def bars(self, source: SonicModel, condition: InstrumentCondition, *, preview_modes=None):
        """Resolve stable part wear and retain modes by integrated energy proxy."""
        require(type(source) is SonicModel and type(condition) is InstrumentCondition,
                'Expected a native sonic model and condition')
        require(not condition.noise, 'Bar noise requires a separate observation path')
        if preview_modes is not None:
            integer(preview_modes,1,8,'bar preview modes')
        if preview_modes is None and not any((condition.tuning, condition.loss,
                                              condition.exciter, condition.structure)):
            return source
        notes = []
        for note in source.notes:
            part = f'bar-{note.pitch}'
            rate = 1+condition.loss*(.1+.4*condition.variation(part,'loss'))
            shift = 2**(condition.tuning*(2*condition.variation(part,'tuning')-1)/100)
            shift *= 1-.025*condition.structure*condition.variation(part,'structure')
            response = note.response
            modes = tuple(replace(m,frequency_hz=m.frequency_hz*shift,
                                  t60_seconds=m.t60_seconds/rate) for m in response.modes)
            if preview_modes:
                strongest = sorted(modes,key=lambda m:m.amplitude**2*m.t60_seconds,reverse=True)
                modes = tuple(sorted(strongest[:preview_modes],key=lambda m:m.frequency_hz))
            tau = response.contact_tau_seconds*(1+.4*condition.exciter)
            notes.append(replace(note,response=replace(response,modes=modes,contact_tau_seconds=tau)))
        qualification = (f'{self.implementation_id} parent {source.identity} '
                         f'condition {identity(condition)} retained {preview_modes}. '
                         'Synthetic condition and truncation study.')
        return replace(source,notes=tuple(notes),qualification=qualification)
