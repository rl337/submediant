# Accepted physical Cedar

The current `cedar-electric-guitar` uses the accepted tonal model, deterministic
handling observations and weak open-string receivers. Its only synthesis knob is
level; the six LEDs observe actual pre-electrical string drives. The guitar skin
is retained. Old custom recipe strings and pickup controls fail explicitly rather
than being silently ignored. The generic guitar still plays archived candidate
voicings byte-for-byte; there is no selectable legacy Cedar.

The fixed native level is 0.5 for chord headroom. The accepted 30.5-second audition
uses explicit level 1 and training-calibrated gain 5.660118155050434, exactly once.
A six-string full-velocity chord at level 1 clips and is rejected. There is no
hidden limiter or normalization. The source/electrical/receiver tails are complete.

Bends and 40 ms maximum slides use a phase-following approximation, not a solved
variable-tension string. Slides preserve excitation, age and original modal
inventory; two-frame targets are supported and one-frame slides were already
forbidden by the shared score contract. Both fingerLift values use the accepted
cosine release; there is no separate legacy lift residual. Open receivers follow
an explicitly authored anticipatory policy, not inferred finger contact.

Reproduce checks with `python3 scripts/instrument_study.py cedar-release audition
build/cedar-proof-new` and `cedar-release video build/cedar-video-new --ffmpeg
/path/to/ffmpeg`. Output directories are exclusive. The audition proof records
resolved availability controls and exact accepted PCM parity. The video checks
ALAC audio and frame counts and saves a preview image. Runtime profiles live in
`src/submediant/data/cedar/effective-v1.json`; research data is not required.

Validation: full 606-test suite passed with four skips, historical Cedar and scratch
phrase PCM pins held, native 257/1024-frame rendering matched, analytic discrete
phase agreed with independently summed frequencies, and the installed wheel
rendered Cedar, uke and both mallet instruments with research/Pillow imports blocked.
The expressive native video contained 43 frames with exact decoded ALAC audio.
Dimensions, bridge impedance and measured sympathetic interaction remain unknown;
handling and receiver strengths are authored priors.

## Solid-body study started

`solid-guitar register`, `prepare`, `fit inherited`, `fit scratch`, and `audition`
use the same command entry point. Protocol and evidence live in
`build/solid-guitar-v1`; source samples remain ignored under `.env/data`.
The pinned Emily corpus is CC0, with creator-documented direct recording, both
pickups and all knobs at ten, and dAddario Chromes flatwound 11-gauge strings.
The named Epiphone Emily instrument supports the SG-family hypothesis, but
specimen dimensions and exact pickup transfer remain unmeasured.

Fourteen training recordings (seven pitch groups, two takes each) passed both
pitch gates. Inherited tonal fitting reduced mean training loss from 0.0142913
to 0.00632834; independent fitting reduced 0.0138015 to 0.00794211. Both completed
the fixed coordinate schedule, not a convergence proof. Some bass-note losses
increased despite the aggregate improvement, and both aperture widths reached
the lower bound. Both-pickup recordings represented by one effective aperture
are a known model limitation. No handling/coupling values were fitted from these
isolated notes, and roundwound roughness was not carried into a flatwound claim.

Both candidates and training-only RMS gains are frozen in the audition manifest.
Evaluation/reserved pitch groups and third takes remain unopened. The next step
is a locked evaluation of both starts, including per-register timbre/decay error,
before changing the solid-body instrument or expanding the observation model.
