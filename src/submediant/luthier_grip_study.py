"""Frozen mallet travel, off-axis strike and nodal controls."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import cos, cosh, exp, pi, sin, sinh
from pathlib import Path

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq

from .component_model import RATE, require
from .mallet_performance import MalletRole, MalletScore, ScoredMalletStrike
from .xylophone_compiler import BEAM_ROOTS, EffectiveBarProfile

PROTOCOL = dict(
    id='MOVE22-v1', rate_hz=RATE, travel_mm_s=2400, span_mm_s=800, recovery_frames=480,
    clearance_mm=16, damp_s=.02, loss_per_s=80, rail_mm=12, rail_kg=.02, impulse_ns=.001,
    mode_hz=[440,1310], samples=96, tolerance=1e-9, weight_tolerance=1e-8,
    hypothesis='Hand travel and span improve feasibility. Twist recovers the odd pickup '
               'velocity. Native shapes reduce nodal error compared with rounded ratios.',
    rule='Reduce acceptance mistakes to zero. Match all timing and collision controls '
         'exactly and energy fractions within tolerance. Require damped, blocked, feasible '
         'and colliding cases. Reduce maximum velocity error to tolerance, preserve bending, '
         'cancel central twist and reverse off-axis twist. Reduce per-mode worst squared '
         'weight error to weight tolerance at nodes and both flanks.',
    scope='Synthetic controls. No external recordings or measured player limits.')


@dataclass(frozen=True)
class Transition:
    first_span_mm: int
    span_mm: int
    alternate: bool
    target_mm: int
    gap_frames: int

    @property
    def first_mm(self):
        return -160+self.first_span_mm//2


def motion(move):
    # Score acceptance has no hand ownership, readiness or free-mallet damping.
    strikes = tuple(ScoredMalletStrike(f'hit{i}','bars',frame/RATE,.01,76+x//40,.8,MalletRole.MELODY)
                    for i,(x,frame) in enumerate(((move.first_mm,0),(move.target_mm,move.gap_frames))))
    score = MalletScore('MOVE22',60,1,strikes)
    before = dict(accepted=bool(score.strikes), collision=False, ready_frames=0, remaining=1.)
    # Count frames by expanding the two reachable intervals independently.
    direction = -1 if move.alternate else 1
    center = move.target_mm-direction*move.span_mm//2
    frames = 0
    while (abs(center+direction*160)*RATE>frames*2400 or
           abs(move.span_mm-move.first_span_mm)*RATE>frames*800):
        frames += 1
    if not move.alternate:
        frames += 480
    # Sample synchronised motion and shaft depth. Bilinear separation extrema
    # occur at corners, which belong to this grid even when the shafts cross.
    t, z = np.mgrid[0:1:17j,0:1:17j]
    active = (1-t)*(-direction*160)+t*center
    active += z*direction*((1-t)*move.first_span_mm+t*move.span_mm)/2
    other = direction*(160-z*move.first_span_mm/2)
    collision = bool(np.min(direction*(other-active))<16)
    accepted = frames<=move.gap_frames and not collision
    damp = accepted and move.span_mm and move.target_mm-direction*move.span_mm==move.first_mm
    target = dict(accepted=accepted,collision=collision,ready_frames=frames,
                  remaining=exp(-80*.02) if damp else 1.)
    return dict(inputs=asdict(move), before=before, target=target)


def sections():
    # Independent left and right rail velocities under a symmetric spring
    # to ground and a cross spring between equal masses.
    k0,k1 = [(2*pi*f)**2 for f in PROTOCOL['mode_hz']]
    spring = np.array([[k0+k1,k0-k1],[k0-k1,k0+k1]])/2
    step = expm(np.block([[np.zeros((2,2)),np.eye(2)],[-spring,np.zeros((2,2))]])/RATE)
    for strike in (-12,12,-6,6):
        loads = np.array([12-strike,12+strike])/24
        state = np.r_[0.,0.,loads*.001/.02]
        rails = []
        for _ in range(PROTOCOL['samples']):
            rails.append(state[2:])
            state = step@state
        for pickup in (-9,0,9):
            target = np.array(rails) @ (np.array([12-pickup,12+pickup])/24)
            before = [.001/.04*cos(2*pi*440*n/RATE) for n in range(len(target))]
            yield dict(strike_mm=strike,pickup_mm=pickup,before=before,target=target.tolist())


def nodes():
    for i,(beta,ratio) in enumerate(zip(BEAM_ROOTS,EffectiveBarProfile().ratios,strict=True)):
        circular, hyperbolic = (sin,sinh) if i%2 else (cos,cosh)

        def shape(x):
            u = beta*(x-.5)
            return .5*(circular(u)/circular(beta/2)+hyperbolic(u)/hyperbolic(beta/2))

        grid = np.linspace(0,1,258)
        roots = [brentq(shape,a,b) for a,b in zip(grid,grid[1:]) if shape(a)*shape(b)<0]
        require(len(roots)==i+2,'Incomplete beam nodes')
        for node,offset in product(roots,(-.01,0,.01)):
            x = node+offset
            yield dict(mode=i+1,beta=beta,ratio=ratio,node=node,offset=offset,position=x,
                       before=cos(pi*x*round(ratio-1))**2,target=shape(x)**2)


class GripMeasurement:
    def baseline(self):
        moves = [motion(Transition(80 if span else 0,span,alt,x,ms*RATE//1000))
                 for span,alt,x,ms in product((0,40,80,120,160),(False,True),
                                              range(-120,121,40),(30,70,140))]
        return dict(protocol=PROTOCOL,moves=moves,sections=list(sections()),nodes=list(nodes()),
                    controls=['MalletScore','symmetric section','synxylo rounded-ratio rule'],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class GripStudyConfig:
    def get_grip_measurement_class(self): return GripMeasurement

    def get_grip_solver_class(self):
        from .luthier_grip_trial import GripSolver
        return GripSolver

    def get_grip_trial_class(self):
        from .luthier_grip_trial import GripTrial
        return GripTrial

    def configure_grip(self):
        from .luthier_grip_trial import GripSolver, GripTrial
        self.register(GripMeasurement,self.get_grip_measurement_class(),singleton=True)
        self.register(GripSolver,self.get_grip_solver_class(),singleton=True)
        self.register(GripTrial,self.get_grip_trial_class(),singleton=True)
