# Local musical work

Keep compositions, imported scores, arrangements, recordings, artwork, notes,
and finished renders here. Everything except this README is Git-ignored.

- `songs/<author>/<song>/`: source material and arrangements.
- `albums/<album>/`: tracklists, album artwork, and exports.
- Other project folders are fine; all nested files are ignored regardless of format.

Original examples deliberately distributed with Submediant belong in `examples/`;
minimal regression and evaluation fixtures belong in `tests/fixtures/`. Promotion
is an explicit choice: copy only the reviewed original material and required
assets, with provenance, into those tracked locations. Do not force-add this folder.
Use `build/` for disposable test renders.

Check a project with `git check-ignore -v local-music/songs/my-song/sequence.json`.
These files are local only; Git does not back them up. Ignore rules do not remove
files already tracked by Git. Credentials still belong in `.env/`.
