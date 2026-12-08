# Music workspaces

## MUSIC-01: Local work by default

New local musical projects MUST live under `local-music/`, including compositions,
imported scores, arrangements, recordings, artwork, notes, and rendered exports.
The shared `.gitignore` MUST ignore every nested file except the workspace README.
The Docker build context MUST exclude the entire workspace. Agents MUST NOT
force-add local musical work. Credentials remain under `.env/`.

## MUSIC-02: Deliberately distributed music

Reviewed original examples MUST use `examples/`; minimal test and evaluation
fixtures MUST use `tests/fixtures/`. Adding music there MUST be a deliberate
selection with provenance and only the assets needed for the example or test.
Tests MUST run without local musical projects. Disposable proof renders SHOULD
use the already ignored `build/` directory.

## Acceptance anchors

In a fresh Git checkout, `git check-ignore` identifies nested JSON scores, MIDI,
audio, images, and PDFs under `local-music/` as ignored. The workspace README and
original examples/fixtures remain addable. `git add .` does not stage local music.
Existing tracked files are not removed or relocated by these ignore rules.

Workflow: [single packaging](../production/song-packaging.md) and
[packaging skill](../../.cursor/skills/submediant-single-packaging/SKILL.md).
