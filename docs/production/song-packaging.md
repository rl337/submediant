# Finishing a Submediant single

An imported score is an input, not a finished single. A finished single pairs a
verified Submediant sequence with a square cover and a square PDF liner-note
booklet. Use the Git-ignored [local music workspace](../../local-music/README.md).
Keep all three with the arrangement, under its original composition:

```text
local-music/songs/<original-author>/<song>/arrangements/<single>/
  sequence.json    # playable Submediant sequence
  cover.png        # square single cover artwork
  booklet.pdf      # square illustrated liner notes
  liner-notes.md   # editable booklet text and source citations
  CREDITS.md       # source, transcription, arrangement, and art credits
```

Use `local-music/songs/unknown/` when the original composer is uncredited or unresolved.
Credit a named lyricist, collector, editor, or later arranger without presenting
them as the original composer. Co-composers share one folder, preserving both names.

For a track included on an album, keep its single cover and booklet in its own
folder. Store a distinct album cover at `local-music/albums/<album>/cover.png`, beside the
album’s editorial notes and tracklist. An album booklet can add a sequencing or
production essay and track excerpts without duplicating the individual project
files. Do not copy sequence, score, or source bytes into the album’s folder; its
playable index points back to the arrangements.

## What the booklet says

1. **Where it came from.** Preserve the full original title and composer credit,
   the date and venue or edition where known, and whether it first stood alone
   or belonged to a set, suite, concerto, staged work, collection, or tradition.
   Identify the movement or set number and what the music originally did, if
   supported. Distinguish first known publication from the date of composition.
2. **How it traveled.** A few sourced, useful details are enough: customary use,
   performance tradition, an adaptation, a recording or media appearance, or a
   notable cultural association. Say when an association came later. Leave gaps
   honest; not every tune has a documented premiere or familiar cultural reference.
3. **What we did to it.** Give the arrangement title and explain choices the
   listener can hear: what we kept from the original; what we changed in meter,
   form, tempo, harmony, voices, or instrumentation; and why. Point to a passage
   or track time when it helps. Write about the interpretation actually rendered,
   not a proposed arrangement.
4. **Sources and credits.** Identify the exact edition, scan, MIDI, or transcription
   used. Cite sources next to substantive historical claims and credit the
   original author, later editors or arrangers, transcription, our rendition,
   and the visuals separately. The copyright status of a historical composition
   does not settle the rights for a particular edition, recording, or picture.

Start with the [editable liner-note template](liner-notes-template.md). Render a
square PDF with an illustrated front panel and compact readable interior pages.
Use 120 × 120 mm pages as the project’s jewel-case-style layout target; keep
type out of the trim area. Keep the separate cover image square and readable at
thumbnail size. Include selectable text and clickable citations in the PDF.

Before calling a single finished, render its exact sequence, check its credits
and artwork inputs, inspect every booklet page at actual size, and open the
published asset paths. Imported arrangements without cover art or booklets stay
marked **packaging pending**; that does not mean playback is unverified.

Agents carrying out this workflow should use the
[`submediant-single-packaging` skill](../../.agents/skills/submediant-single-packaging/SKILL.md).
