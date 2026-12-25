"""Test composition root. Each story owns fresh product and observation services."""
from pyiv import get_injector

from submediant.luthier_acoustic_models import AcousticModelConfig
from submediant.player_reach import PlayerReachConfig
from .playback import PlaybackActions, PlaybackSessions
from .player import PlayerActions
from .runner import Runner
from .wind import WindActions


class AcceptanceConfig(AcousticModelConfig, PlayerReachConfig):
    def get_playback_sessions_class(self): return PlaybackSessions
    def get_playback_actions_class(self): return PlaybackActions
    def get_player_actions_class(self): return PlayerActions
    def get_wind_actions_class(self): return WindActions
    def get_runner_class(self): return Runner

    def configure(self):
        super().configure()
        self.register(PlaybackSessions, self.get_playback_sessions_class(), singleton=True)
        self.register(PlaybackActions, self.get_playback_actions_class(), singleton=True)
        self.register(PlayerActions, self.get_player_actions_class(), singleton=True)
        self.register(WindActions, self.get_wind_actions_class(), singleton=True)
        self.register(Runner, self.get_runner_class(), singleton=True)


def new_runner(config=AcceptanceConfig):
    return get_injector(config()).inject(Runner)
