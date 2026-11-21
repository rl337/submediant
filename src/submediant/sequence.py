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
    return Bundle(assets).render(root_id)


def replay(s,*,trace: RenderTrace | None=None,signals=None,studio=None):
    """Decode old JSON or perform typed SongData in a reusable studio.

    Studio implementations may be overridden, but approved PCM hashes are
    always verified. Each call creates an independent performance session.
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
