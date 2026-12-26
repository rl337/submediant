"""Replay wear and contact changes against stationary instrument responses."""
from dataclasses import replace

import numpy as np

from submediant.audio_component import BlockOptions
from submediant.component_model import require
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.luthier_design import FamilyDesigner
from submediant.luthier_fault import FaultChange, SmoothSwitch
from submediant.luthier_strings import InstrumentCondition
from submediant.performance_model import Note
from submediant.sonic_model import SonicModel, SonicNote
from submediant.struck_bar_response import EffectiveMode, StruckBarResponse

from .strings import StringSessions


def endpoints(sessions, domain):
    model = GuitarPhysicsModel()
    notes = (Note('lead', 0, 4800, model.tuning[0], .45, 'string-1'),)
    mint = InstrumentCondition()
    worn = replace(mint, **{domain: 1.})
    a, b = [sessions.bank(model, cond).process(notes, {}, 7400).outputs['out']
            for cond in (mint, worn)]
    return model, notes, mint, worn, a, b


def sustained(trace):
    return np.convolve(trace, np.ones(1200)/48.)[:len(trace)]


def splice(a, b, frame):
    return float(abs(b[frame]-a[frame]))
