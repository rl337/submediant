"""Test composition root. Each story owns fresh product and observation services."""
from pyiv import get_injector

from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.player_reach import PlayerReachConfig
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_panel import FiniteWidthBridge
from submediant.luthier_sparse_bridge import MomentBridge
from .bow import BowActions, BowSessions
from .guitar import GuitarActions
from .mechanical import MechanicalActions
from .playback import PlaybackActions, PlaybackSessions
from .player import PlayerActions
from .runner import Runner
from .wind import WindActions


class AcceptanceConfig(AcousticModelConfig, PlayerReachConfig, FamilyCandidateConfig):
    def get_bow_actions_class(self): return BowActions
    def get_bow_sessions_class(self): return BowSessions
    def get_guitar_actions_class(self): return GuitarActions
    def get_mechanical_actions_class(self): return MechanicalActions
    def get_finite_width_bridge_class(self): return FiniteWidthBridge
    def get_moment_bridge_class(self): return MomentBridge
    def get_playback_sessions_class(self): return PlaybackSessions
    def get_playback_actions_class(self): return PlaybackActions
    def get_player_actions_class(self): return PlayerActions
    def get_wind_actions_class(self): return WindActions
    def get_runner_class(self): return Runner

    def configure(self):
        super().configure()
        self.register(BowActions, self.get_bow_actions_class(), singleton=True)
        self.register(BowSessions, self.get_bow_sessions_class(), singleton=True)
        self.register(GuitarActions, self.get_guitar_actions_class(), singleton=True)
        self.register(MechanicalActions, self.get_mechanical_actions_class(), singleton=True)
        self.register(FiniteWidthBridge, self.get_finite_width_bridge_class(), singleton=True)
        self.register(MomentBridge, self.get_moment_bridge_class(), singleton=True)
        self.register(PlaybackSessions, self.get_playback_sessions_class(), singleton=True)
        self.register(PlaybackActions, self.get_playback_actions_class(), singleton=True)
        self.register(PlayerActions, self.get_player_actions_class(), singleton=True)
        self.register(WindActions, self.get_wind_actions_class(), singleton=True)
        self.register(Runner, self.get_runner_class(), singleton=True)


def new_runner(config=AcceptanceConfig):
    return get_injector(config()).inject(Runner)
