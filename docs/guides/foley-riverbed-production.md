# Foley production: an open riverbed learns a song

*Cave of Small Hours* is a 3:36 original production by Richard Lee that turns
scattered drips, wind and rain into a song. Waxworks supplies the film; Submediant
supplies the resolved composition, procedural audio and a camera-following mix.
The finished location is an open field along a riverbed. The title and earlier
cave-named study files preserve the project's history.

The [shared example](../../examples/foley/riverbed/README.md) reproduces the audio
from a clean checkout. It includes the authored composition and accepted film's
resolved camera, placement and contact data; it needs neither a private Waxworks
project nor previous audio exports. The [published Foley feature](https://rl337.org/submediant/foley.html#riverbed-production)
provides a stable documentation address.

## From resonance studies to a production

The [bottle-and-can study](../inspiration/bottles-and-cans-at-the-cave.md)
established separate air and structural responses for glass bottles, aluminum
beverage cans and an open tinplate food container. Early can responses sounded
wooden; contact-bandwidth and inharmonic-shell comparisons separated sharper
excitation from the body's resonances. A structural follow-up varied upper-mode
weights and selected decay times while retaining frequencies.

The [liquid matrix](luthier-bottle-liquids.md) introduced liquid density,
viscosity, surface tension, temperature and actual fill volume. Current acoustic
previews use displaced air volume only. These are extensible study parameters,
not evidence that viscosity-dependent loss or liquid-loaded glass tuning has
been implemented.

The production then assembled 30 independent containers: 18 struck-glass voices,
four percussion tins and eight wind bottles. A D-minor song at 90 BPM in 3/4
emerges around twelve seconds, becomes angry at 1:24, returns to sadness at 2:28,
and dissolves during the final twenty seconds. Rain density follows the same
arc. Listening feedback changed its surface from bright, papery splatter to
muffled wet sand, beneath the musical foreground.

## Let the camera become the listener

Waxworks arranged the vessels into struck-glass, percussion and wind clusters.
The spatial edition uses the accepted film's actual object/contact positions and
5,185 camera samples, rather than the composition's earlier staging positions.
Equal-power panning changes with the camera's right vector. A softened distance
curve brings nearer clusters forward while an artistic level floor keeps distant
music present. Wind and ringing impacts receive continuous gain changes over
their entire duration. Focal length and focus blur do not affect loudness.

The initial cave reverberation was removed when the finished setting became an
open riverbed. A separate, quiet outdoor reflection effect uses short authored
support/ground taps; it is not a ray-traced terrain or river acoustic model.

Exact 48 kHz contact frames remain fixed. No Doppler or propagation delay is
introduced. In the local film edition, the original pictures and their packet
timestamps were retained, and decoded AAC audio aligned with the PCM master at
the tested beginning, middle and ending windows. Those historical checks and
source hashes are recorded in the shared provenance; the movie itself is not
required or redistributed with the example.

## Reproduce and extend

Run the commands in the example README. The complete source performance renders
before an optional excerpt is cut, so winds, filter state and tails stay aligned.
The renderer checks its mono source plan against the promoted production before
export. Intentional sound-design revisions need an explicitly reviewed new
source-plan identity; silently changing the frozen example is rejected.

Keep generated WAVs, video, reports and exports under `build/`. Keep personal
variants under `local-music/`. The example's original score and resolved creative
data were deliberately selected for distribution; the remaining Waxworks asset
project and unrelated musical sessions remain outside this example.

This production is an ongoing Foley research example, not a validated physical
reconstruction. Authored glass pitches and wind harmonics must remain distinct
from air-cavity calculations. Next mechanisms can be studied independently:
liquid-loaded structural modes, viscosity-dependent losses, liquid-surface
impacts, flow excitation and measured surface-contact references.
