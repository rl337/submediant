---
name: submediant-single-packaging
description: Finish a Submediant single or album package with square cover art, sourced liner notes, and a CD-sized PDF booklet. Use for packaging a playable arrangement, not importing raw scores or designing the renderer.
---

# Package a Submediant single

Read the [finishing standard](../../../docs/production/song-packaging.md) for
asset paths and the [liner-note template](../../../docs/production/liner-notes-template.md)
when drafting the booklet. Keep the existing author and composition directory;
an arrangement and its packaging belong together, not in a duplicate song folder.

Create new musical projects under `local-music/`, following the
[music workspace requirements](../../../docs/requirements/music-workspaces.md).
Keep source scores, packaging, and renders there; verify ignore behavior with
`git check-ignore -v <asset-path>` before staging other changes. Do not force-add
local music. Only deliberately selected, reviewed original examples or minimal
test fixtures belong in `examples/` or `tests/fixtures/`.

1. **Confirm what is finished.** Locate the actual `sequence.json` and credits.
   Render it with `python -m submediant audio <sequence.json> <scratch.wav>`; if
   applicable, verify its album index with `python -m submediant album <album.json>`.
   Check any pinned hashes and audition the rendition before describing it.
   A source score or proposed arrangement is not a finished single. Do not
   rewrite a pinned sequence as part of packaging.
2. **Research and write the liner notes.** Start from the song’s provenance
   records, then check the specific historical claims against the exact edition
   and credible sources. Explain where the piece came from (including the
   parent work or collection, if any), how it was used or became culturally
   associated, and how this rendition interprets it. Distinguish documented
   original use from later references and interpretation. Keep the original
   author separate from lyricists, collectors, and transcribers. Flag gaps and
   disputes; do not invent cultural links. Make the arrangement section audible
   by tying it to a choice or a moment the listener can actually hear.
3. **Make the package.** Save the square single artwork as `cover.png`, the
   editable text and citations as `liner-notes.md`, the illustrated 120 × 120 mm
   booklet as `booklet.pdf`, and attribution in `CREDITS.md` next to the sequence.
   If finishing an album, make a distinct cover beside its tracklist; that cover
   does not replace the member singles’ covers. Check the specific rights basis
   of the historical edition, transcription, and visual assets independently.
   Private source intake is not publication clearance. The component overview
   uses adjacent `cover.png` automatically; unpackaged tracks show their name
   on masking tape instead of provisional artwork.
4. **Review the result.** Check the cover at thumbnail size. Inspect every
   exported PDF page at actual size for trim-safe, readable type and usable
   artwork. Verify the page dimensions, selectable text, clickable citations,
   and local asset links. Report any missing item as **packaging pending**.
   Keep test audio and previews out of Git. Packaging does not authorize a
   release, mint, or deployment.
