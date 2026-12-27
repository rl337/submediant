# IR74 · Oboe staple losses

## Registration

At `c033115` compare native radiated output to the [Oscilla physical
oboe](luthier2-sources.md#oscilla-physical-oboe) at revision
`10a1536a099b9601a8738211aa1c56ee79a46e5b`. A dynamic reed connected
to a conical bore should reproduce the starter transient when staple
head loss reduces the effective opening. Hold reed stiffness and apex
volume fixed. Apply the factor 1/√(1 + ψA²) to opening A, not to
radiated sound. Oscilla's default ψ is zero. Use ψ = 0 and .5 in
development and reserve ψ = 2. No fitting, retiming or peak matching.

Use a single synthetic lowest key, MIDI 58, 48 kHz, dynamic .5, nominal
200 ms, ordinary attack, fixed pitch, no tuning correction or turbulence.
No open holes. Inspect the first six consecutive 1024-frame windows,
before release. Require maximum relative Euclidean error under 1e−4
per window. Include RMS and complex mean projections at one, two and
five times the nominal frequency, resetting projection phase per window.
Reusing the lossless response must miss the reserved target by over 5%
in at least one window. Two independent host runs must be byte identical
and all samples finite. These test engine agreement, not a measured
staple coefficient or real instrument fidelity.
