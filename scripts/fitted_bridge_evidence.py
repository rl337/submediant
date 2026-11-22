"""Read-only integrity gate for the archived mallet experiment."""
from hashlib import sha256
import json
from pathlib import Path

from submediant.component_model import require
from submediant.mallet_response_graph import MODEL_KINDS, ResponseParameters
from submediant.mallet_transfer_study import frozen_digest

EXPECTED_FREEZE = 'd351030e0334ad869b45a0f832fee48bcc16e32a5d318d134bcd02191fd3b919'


def verify_archive(run, expected_freeze=EXPECTED_FREEZE):
    run = Path(run).resolve()
    path = run / 'fit.freeze.json'
    require(path.stat().st_size <= 2_000_000, 'Oversized experiment freeze')
    frozen = json.loads(path.read_text())
    require(frozen.get('freeze_sha256') == expected_freeze == frozen_digest(frozen), 'Frozen evidence changed')
    require(frozen['fit']['all_candidates_frozen'] is True, 'Incomplete candidate freeze')
    require(set(frozen['fit']['candidates']) == set(MODEL_KINDS), 'Missing frozen comparator')
    for kind, item in frozen['fit']['candidates'].items():
        require(ResponseParameters(**item['parameters']).kind == kind, 'Candidate/profile mismatch')
    archive = run / 'frozen-source'
    files = dict(frozen['code_sha256'])
    files[f"docs/inspiration/{frozen['protocol']['version']}.protocol.json"] = frozen['protocol_sha256']
    for name, digest in files.items():
        source = (archive / name).resolve()
        require(source.is_relative_to(archive.resolve()), 'Archived source escapes its root')
        require(source.is_file() and sha256(source.read_bytes()).hexdigest() == digest,
                f'Archived source changed: {name}')
    # Reject extra executable Python files: importing a verified module must not
    # pick up an unverified dependency alongside it.
    for source in archive.rglob('*.py'):
        relative = str(source.relative_to(archive))
        require(relative in files or relative == 'scripts/mallet_experiment_artifacts.py',
                f'Unexpected executable source in archive: {relative}')
    return frozen
