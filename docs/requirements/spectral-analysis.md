# Spectral energy-share diagnostics

## SPC-01: Shares across a composition

The default diagnostic MUST resolve eleven analysis bands and report each band's
fraction of total analyzed spectral energy over time. Active-frame fractions
MUST sum to one; display percentages represent those same fractions. Averages
across the composition MUST sum band powers first and normalize once, rather
than averaging per-frame fractions. This is a window-energy-weighted estimate.

Silence MUST have an undefined distribution. Quiet-window display gating MUST
NOT remove energy from the composition summary. Changing gain MAY change the
quiet mask but MUST NOT change the composition distribution apart from input
quantization/numeric effects. Playback amplitudes and synthesis MUST NOT change.

## SPC-02: Analysis protocol

Comparisons MUST use a common sample rate/bandwidth, window and hop protocol.
The initial tool accepts signed 16-bit mono/stereo PCM WAV at 24 kHz; conversion
from other rates is an explicit preprocessing step. Stereo analysis MUST average
channel powers, not cancel opposing channels by averaging waveforms.

The FFT bank MUST partition nonnegative one-sided power with weights summing to
one at every bin. The default uses overlapping log-frequency triangular weights
and endpoint shoulders; support/centers MUST be reported. Windowing, per-window
mean removal, channel-power averaging, padding, hop and quiet threshold MUST be
recorded with source digest and implementation identity. Full mean power-spectrum
shares SHOULD remain available for diagnostics. Eleven bands MUST NOT be claimed
to identify instrument timbre independently of register, arrangement or recording.

Offline fitting MAY analyze already decoded normalized floating mono/stereo
arrays with the same protocol. This path MUST require an explicit 24 kHz sample
rate and preserve the WAV path's window centers, padding, demeaning, channel-power
averaging and normalization. Float-source digests MUST declare encoding, shape,
channel order and byte order separately from WAV-file digests. Validation and
hashing MUST use bounded tiles; invalid or oversized arrays MUST fail before
feature-record allocation. A change to an optimization objective MUST carry an
explicit version and temporal/spectral weighting; old scores MUST NOT be treated
as directly comparable to a different band/window protocol.

## SPC-03: Ownership and bounds

Analysis options MUST be validated immutable data owned by a constructor-injected
analyzer. Config MUST expose implementation/options hooks. Analysis hops MUST be no longer than half a window so final source samples
remain covered. Raw waveform reads and FFT scratch MUST be bounded by analysis read/window sizes. Retained time-feature
metadata MUST have a declared bound. Short clips, final partial reads and corrupt
or unsupported input MUST have deterministic handling. Returned arrays MUST be
immutable; changing read chunk size MUST NOT change features or analysis identity.

The analysis is post-render tooling. It MUST NOT alter the cello's harmonic
profile, cymbal synthesis bands or song execution. The existing amplitude
verification command MUST produce the new share diagnostics for original music.
Recording-specific source data and inspection results remain ignored artifacts;
the reusable analyzer and synthetic tests MUST work without a named performance.

## SPC-04: Verification

Tests MUST cover Parseval/band conservation, a spectral change at constant RMS,
shared gain invariance across display-gate changes, stereo phase cancellation,
short/silent input, boundary-localized energy, read partitions, actual Config
injection and a mismatched analysis rate. Quiet gaps MUST not become fabricated
zero-percent distributions in visualizations. Any time aggregation for display
MUST combine powers before normalizing and disclose its additional time scale.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
