"""Backward-compatible serialized-song facade over the typed studio runtime."""
import argparse
import json
from pathlib import Path

from .wire_format import (RATE, ENGINES, require, integer, number, canonical,
                          canonical_hash, digest, js_round)
from .song_model import AssetBundle, SongData
from .trace import RenderTrace


class Bundle:
    """Legacy asset adapter. Detached wire views never back execution state."""
    def __init__(self,assets):
        from .studio import default_instrument_rack
        self.definition=AssetBundle.from_list(assets)
        self.index={k:v.to_wire() for k,v in self.definition.assets.items()}
        self.library=tuple(dict(recipeHash=a.recipe_hash,recipe=a.recipe.to_wire()) for a in self.definition.library)
        self._instruments=default_instrument_rack()

    def render(self,root,*,lengths=None):
        return self._instruments.render(self.definition,root,lengths=lengths)

    def trace_placement(self,trace,occurrence,bundle,bus,root,lengths,origin,left,right):
        self._instruments.trace_placement(self.definition,trace,occurrence,bundle,bus,root,lengths,origin,left,right)


def render_asset(root_id,assets):
    """Render an asset dependency tree to a one-dimensional int32 sample array.

    Args:
        root_id: ID of a sound asset in the supplied bundle.
        assets: Serialized asset records, including dependencies and their pins.

    Returns:
        numpy.ndarray: Mono 24 kHz samples in signed 16-bit signal range,
        stored as int32. Convert to ``<i2`` before writing 16-bit raw bytes.

    This renders one asset, without song placements, room processing, or the
    song's approved WAV verification. Asset and dependency validation still
    applies. Invalid or missing definitions raise ValueError or KeyError.
    """
    return Bundle(assets).render(root_id)


def replay(s,*,trace: RenderTrace | None=None,signals=None,studio=None):
    """Replay an authored Wiggle sequence and return a complete verified WAV.

    Args:
        s: Validated SongData or a decoded version-1 sequence dictionary.
            Decode JSON text with SongData.from_json first.
        trace: Optional RenderTrace capturing a bounded frame interval.
        signals: Optional placement/bus observer implementing the renderer's
            observation protocol; normally omitted by application callers.
        studio: Optional reusable Studio; the default uses the Wiggle profile.

    Returns:
        bytes: WAV container with mono 24,000 Hz signed 16-bit little-endian
        samples. Use Python's wave module to obtain raw PCM frames.

    Raises:
        ValueError: Invalid/incompatible data, clipping, or approved WAV hash
            mismatch. Missing required wire fields may raise KeyError.

    Every call creates an independent session. Custom implementations never
    bypass the imported song's approved WAV hash. To compose a new note-driven
    score, use MusicalSong and EquipmentStudio instead of changing this import.
    """
    from .studio import Studio
    song=SongData.from_dict(s)
    return (studio or Studio()).session(song).render_audio(trace=trace,signals=signals)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sequence',type=Path)
    parser.add_argument('output',type=Path,nargs='?')
    args=parser.parse_args()
    wav=replay(json.loads(args.sequence.read_text(encoding='utf-8')))
    if args.output:
        from .output_paths import check_output_paths
        check_output_paths([args.sequence],[args.output])
        args.output.write_bytes(wav)
    print(f'{args.sequence}: {digest(wav)}')


if __name__=='__main__':
    main()
