"""Run the verified archived renderer in a separate Python interpreter.

Called by fitted_bridge_study after archive verification. No reference audio,
optimizer, held-out evaluator or network access is involved.
"""
import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    archive = (args.run / 'frozen-source/src').resolve()
    sys.path.insert(0, str(archive))
    import numpy as np
    from submediant.mallet_response_graph import MalletResponseRenderer, ResponseParameters
    import submediant.mallet_response_graph as module
    if not Path(module.__file__).resolve().is_relative_to(archive):
        raise RuntimeError('Oracle did not import the archived renderer')
    frozen = json.loads((args.run / 'fit.freeze.json').read_text())
    renderer = MalletResponseRenderer()
    arrays = {}
    for kind, candidate in frozen['fit']['candidates'].items():
        parameters = ResponseParameters(**candidate['parameters'])
        for pitch in (*range(65,84),96,108):
            for mallet in ('hardrubber','rosewood'):
                arrays[f'{kind}_{pitch}_{mallet}'] = renderer.render(parameters,pitch,mallet).samples
    np.savez(args.output, **arrays)


if __name__ == '__main__': main()
