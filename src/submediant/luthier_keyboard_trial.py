"""Propagate key and pedal travel with per-key energy and one-way board transfer."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_keyboard_study import Feet, Hand, KeyboardMeasurement, PROTOCOL, gates


def first(mask):
    indices = np.flatnonzero(mask)
    require(len(indices)>0, 'Inconclusive. Missing action crossing')
    return int(indices[0])


def propagate(opened, start):
    # Integrate each key and its contribution to a common linear board.
    energy = PROTOCOL['key_energy_j']
    board = PROTOCOL['board_energy_j']/len(opened)
    key = np.full(len(opened),energy)
    panel = np.full(len(opened),board)
    work = np.zeros(len(opened))
    for frame in range(start,PROTOCOL['stop_frame']):
        pad = PROTOCOL['pad_loss_per_s']*(~opened[:,frame])
        decay = (pad+PROTOCOL['transfer_per_s'])/RATE
        # Midpoint balance for dE/dt = -decay*E and dB/dt = transfer*E - loss*B.
        middle = key/(1+.5*decay)
        board_decay = PROTOCOL['board_loss_per_s']/RATE
        panel = ((1-.5*board_decay)*panel+PROTOCOL['transfer_per_s']*middle/RATE)/(1+.5*board_decay)
        work += pad*middle/RATE
        key -= decay*middle
    return dict(keys_j=key.tolist(), board_j=float(panel.sum()), pad_work_j=work.tolist())


class KeyboardMotion:
    def hand(self, case: Hand):
        t = np.arange(PROTOCOL['release_frame'])/RATE
        velocity = np.minimum(10*t,.4) if case.pressed else np.full_like(t,.4)
        depth = np.cumsum(np.r_[0.,(velocity[1:]+velocity[:-1])/2])*1000/RATE
        escape = first(depth>=8-1e-10)
        bottom = first(depth>=PROTOCOL['key_depth_mm']-1e-10)
        reset = first(200*t>=PROTOCOL['reset_mm'])+PROTOCOL['release_frame']
        return dict(bottom=bottom, hammer_m_s=float(5*velocity[escape]), reset=reset,
                    span_ok=case.white_steps*PROTOCOL['pitch_mm']<=PROTOCOL['span_mm'],
                    continuous=case.transfer<=1120, repeat=PROTOCOL['release_frame']+case.gap>=reset)

    def pedal(self, case: Feet):
        ticks = np.arange(PROTOCOL['stop_frame'])
        controls = {}
        occupied = {}
        for pedal in ('sustain','sostenuto','una-corda'):
            down, up = [c.frame for c in case.commands() if c.pedal==pedal]
            travel, limit = (case.full_travel,case.depth) if pedal=='sustain' else (120,1.)
            depth = np.clip((ticks-down)/travel,0.,limit)-np.clip((ticks-up)/travel,0.,limit)
            threshold = PROTOCOL['pedal_threshold']
            controls[pedal] = (depth>threshold) | ((depth==threshold) & (ticks<up))
            occupied[pedal] = (ticks>=down) & (ticks<up+round(limit*travel))
        latch = first(controls['sostenuto'])
        sustain = controls['sustain']
        active = np.flatnonzero(sustain)
        held, opened = [], []
        for note in gates():
            free = (ticks>=note.start_frame) & (ticks<note.end_frame)
            if note.pitch>=91:
                free[:] = True
            elif free[latch-1]:
                free |= controls['sostenuto']
                held.append(note.pitch)
            opened.append(free | sustain)
        return dict(captured=held, sustain=[[int(active[0]),int(active[-1]+1)]] if len(active) else [],
                    soft_at_strike=bool(controls['una-corda'][600]),
                    left_conflict=bool(np.any(occupied['una-corda'] & occupied['sostenuto'])),
                    **propagate(np.stack(opened),PROTOCOL['release_frame']))


def feasible(result):
    return all(result[k] for k in ('span_ok','continuous','repeat'))


def errors(row, reference):
    return dict(keys_j=sum(abs(x-y) for x,y in zip(row['keys_j'],reference['keys_j'],strict=True)),
                board_j=abs(row['board_j']-reference['board_j']),
                pad_work_j=sum(abs(x-y) for x,y in zip(row['pad_work_j'],reference['pad_work_j'],strict=True)))


class KeyboardTrial:
    def __init__(self, measurement: KeyboardMeasurement, motion: KeyboardMotion):
        self.measurement, self.motion = measurement, motion

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'Keyboard baseline mismatch')
        for row in before['hand']:
            actual = self.motion.hand(Hand(**row['inputs']))
            target = row['reference']
            match = (abs(actual['hammer_m_s']-target['hammer_m_s'])<=1e-9 and
                     all(actual[k]==target[k] for k in target if k!='hammer_m_s'))
            row.update(after=actual,passed=match,feasible=feasible(actual),
                       reduction=int(row['before_feasible']!=feasible(target))-int(feasible(actual)!=feasible(target)))
        for row in before['pedals']:
            actual = self.motion.pedal(Feet(**row['inputs']))
            target = row['reference']
            old, new = errors(row['before'],target), errors(actual,target)
            def mismatches(values):
                return sum(values[k]!=target[k] for k in ('captured','sustain','soft_at_strike','left_conflict'))
            row.update(after=actual, absolute_error=new,
                       energy_reduction={k:old[k]-new[k] for k in old},
                       timing_reduction=mismatches(row['before'])-mismatches(actual),
                       timing_pass=mismatches(actual)==0, energy_pass=max(new.values())<=1e-10)
        hand, pedals = before['hand'], before['pedals']
        success = dict(
            MOVE20=all(r['passed'] for r in hand) and sum(r['reduction'] for r in hand)>0,
            MOVE21=all(r['timing_pass'] and r['absolute_error']['pad_work_j']<=1e-10 for r in pedals)
                   and sum(r['timing_reduction'] for r in pedals)>0,
            XK06=all(r['energy_pass'] and r['timing_pass'] for r in pedals)
                 and all(sum(r['energy_reduction'][k] for r in pedals)>0 for k in ('keys_j','board_j')))
        return dict(before, verdicts={k:'verified' if v else 'refuted' for k,v in success.items()},
                    verdict='verified' if all(success.values()) else 'refuted',
                    baseline_sha256=sha256(raw).hexdigest(), candidate=type(self.motion).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
