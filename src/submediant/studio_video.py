"""Injectable video boundaries; importing a studio never imports Pillow."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
import subprocess

from .skin_model import SkinDefinition, resolve_skin
from .song_model import SongData
from .sequence_execution import SequenceRenderer


@dataclass(frozen=True)
class VideoOptions:
    """Per-export visualization options, independent of the audio sample clock.

    ``fps`` is an integer in [1, 120], default 24. ``skin`` accepts a typed
    SkinDefinition or a supported built-in name; None uses the studio default.
    ``sequence_path``, ``config_path``, and ``cover`` retain input origins for
    alias protection and adjacent-artwork discovery. ``title`` overrides the
    displayed title. Equipment export rejects config_path because its panels
    come from the equipment model. Constructing options requires no video tools.
    """
    skin: SkinDefinition | str | None = None
    fps: int = 24
    sequence_path: Path | None = None
    config_path: Path | None = None
    cover: Path | None = None
    title: str | None = None

    def __post_init__(self):
        from .wire_format import require
        if self.skin is not None: object.__setattr__(self,'skin',resolve_skin(self.skin))
        require(type(self.fps) is int and 1<=self.fps<=120,'Invalid video FPS')
        for name in ('sequence_path','config_path','cover'):
            if getattr(self,name) is not None: object.__setattr__(self,name,Path(getattr(self,name)))


class SongBoardFactory:
    def create(self,cover,definition,pcm,fps,skin):
        from .full_song_board import Atomcore
        return Atomcore(cover,definition,pcm,fps,skin=skin)


class VideoEncoder:
    def preflight(self):
        from .full_song_video import _preflight_encoder
        _preflight_encoder()

    def start(self,command,*,stdin,stderr):
        return subprocess.Popen(command,stdin=stdin,stderr=stderr)


class VideoRenderer(ABC):
    @abstractmethod
    def render(self,song: SongData,audio_renderer: SequenceRenderer,audio: Path,video: Path,options: VideoOptions):
        raise NotImplementedError


class PillowVideoRenderer(VideoRenderer):
    def __init__(self,boards: SongBoardFactory,encoder: VideoEncoder):
        self.boards,self.encoder=boards,encoder

    def render(self,song: SongData,audio_renderer: SequenceRenderer,audio: Path,video: Path,options: VideoOptions):
        from .full_song_video import _render_song
        return _render_song(song,audio,video,renderer=audio_renderer,boards=self.boards,encoder=self.encoder,
            sequence_path=options.sequence_path,config_path=options.config_path,cover=options.cover,
            title=options.title,fps=options.fps,skin=options.skin)
