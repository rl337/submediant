# Separating contact from string identity

## Frozen comparisons

These are absolute agreement tests on isolated components. Every row must
pass. None measures improvement, listening quality or a production preset.
Use double precision except for the external Rust host. Treat analytic controls
as exact to roundoff. All indices start at zero.

* **IR30**. On [GuitarPhys](luthier2-sources.md#guitarphys) steel string 6 at
  48 kHz, prescribe a one-semitone slide from MIDI 42 at 1/512 semitone per
  sample. Release at entry with normalized speed 0.2 or 0.9. Predict both
  pre-gain decay caps within 1 µs, both high-frequency loss commands within
  0.00001 and exact first and exclusive last crown samples across 512 ticks.
  Compare directly to the instrumented single-precision Rust string with
  fixed pick, no sympathetic input or vibrato. Expect faster release to
  shorten both caps by over 20 ms without shifting the crown.
* **P09a**. Reproduce [Faust](luthier2-sources.md#faustlibraries) normalized
  pluck forces for unit distance scale, stiffness 2, viscous coefficient
  0.1 per sample. Travel from rest through ±(0.09, 0.10, 0.11, 0.8, 1)
  with either endpoint moving. Check both signed outputs and zero net
  reaction within 1e-12 against hand arithmetic. Separately partition
  120 propagation samples at bow positions 0.2, 0.5 and 0.875. First
  returns from both ends must agree exactly with hand-counted paths,
  and a complete transit and return must stay at 240 samples. Exclude
  chain overhead, interpolation and bow friction.
* **P03c**. Following [PMS](luthier2-review-strings.md), recover eight modal
  weights 1/n from quarter and fifth length plucks, rejecting geometry
  magnitudes below 0.05. Resynthesize at 0.31 length on 110 and 147 Hz
  courses with pedal shifts of 0 and 1 semitone. Compare every weight
  with an independent triangular-string sine projection (normalized
  to 1/n envelope) within 1e-7 and mode frequencies within 1e-8 Hz.
  Landing applies 20/s amplitude damping for 30 ms at midspan,
  proportional to squared modal displacement there. Require odd-mode
  energy ratio exp(-1.2) and even ratio one within 1e-10 across identities.
  Board unloading is assessed independently below.
* **XS04**. For a fixed half-sine pull at 48 kHz (1 N, 96 ticks and held-out
  1.3 N, 144 ticks), apply a negative rectangular unloading impulse
  of 0.1 mN s over 24 ticks and/or positive nail impulse of 0.04 mN s
  over two ticks at separation. A 220 Hz underdamped 0.02 kg bridge
  mode with 25/s amplitude loss starts at rest. Compare signed input
  impulse and power centroid of bridge velocity (960 ticks from pull
  start, rectangular window including DC, sampled just after each
  kick) with independent Green function convolution. Require agreement
  within 1e-10 N s and 0.01 Hz for all four combinations per attack.
  Each isolated addition must move centroid by over 0.1 Hz at both
  speeds. These impulse sizes are hypotheses, not empirical estimates.

## Reference provenance and replay

Protocol `e0e0b61` precedes the [frozen controls](https://github.com/rl337/submediant/tree/90fb7d4204fb7aa07c231e082d1218a875718311/scripts/releases).
Use that revision in a separate checkout to replay the host and convolution.
The ongoing checks use four typed services in
[string_release.py](../../src/submediant/string_release.py) and
[executable stories](../../tests/fixtures/acceptance/releases/).
Each service can be substituted through StringReleaseConfig.

For IR30, unpack [puchinya's MIT workspace](https://github.com/puchinya/guitar-phys/tree/5b77d47ded7709cd9669490c80773e662463b63a)
and run `bash /absolute/path/to/scripts/releases/capture.sh /path/to/unpacked/repo /absolute/path/to/scripts/releases`
in a fresh temporary directory with rustc 1.85.1. The harness exercised
PhysicalString.process_sample after triggering the low E string and setting
a controlled slide trajectory, lift at tick zero and initial rounded pitch.
It logged both T60 and loss commands before conversion to gain. It bypasses
the normal fret allocator and trajectory setup. No audio or upstream code is
distributed. The two traces in reference.txt are run-length encoded in
time order at single precision. SHA-256 identities follow.

| Artifact | SHA-256 |
| --- | --- |
| GitHub source tarball | `c1286c2d5cd2602caf80137834cba3669175519b881e7b3220834c749261e625` |
| string_wg.rs | `596542e63161f7b8f165e14a5a7f712b3d69134c29bb92b24c28945bb15d9e9b` |
| trace | `235d40f704ca5b50c0c862f6ff39cf048a6b2da7e69b94e993581f226da096cf` |
| mi.lib | `88eb738b8bb5c89fd5714bfcb65c4ab10680ee61937e32fc7968cdc6ff7f1c72` |
| physmodels.lib | `17db7138c28f781349301823218204f433ce6d3fbc3046170df27f274d036985` |

P09a uses hand arithmetic based on Leonard and Michon's
[interaction](https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/mi.lib#L537-L554)
(GRAME / GIPSA-Lab copyright, core math described as public domain)
and GRAME's [segment split](https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/physmodels.lib#L2130-L2140)
(LGPL with exception). The second force rises from a minimum at the tip.
At gap 0.1 it equals −0.18 plus 0.001 from relative motion. Swapping
endpoints negates both responses. No Faust runtime comparison is implied.
P03c and XS04 take ideas only from [PMS](luthier2-sources.md#pms).
Their references are local mathematics. Run `PYTHONPATH=src python scripts/releases/control.py`
at the frozen revision for the eight convolution rows. Modal targets use
32-point Gaussian integration on each side of the triangular displacement.
The mask excludes a synthetic 0.01 residual at exact nodes. The transpose
and landing act on ideal modal weights independently of the bridge test.

## Paired results

* **IR30 verified**. CrownRelease reproduces ticks [255, 322) at both
  speeds. The two decay caps fall from 91.52 and 109.20 ms to 57.64 and
  68.775 ms. Maximum errors against the Rust printout were 10 ns and
  3 × 10⁻⁸ in loss. This leaves smoother response and audible decay open.
* **P09a verified**. StringJunction matched all ten reaction pairs within
  2.8 × 10⁻¹⁷, with zero imbalance. Return pairs (48, 192), (120, 120)
  and (210, 30) had zero sample error.
* **P03c verified**. CourseTransfer matched all four tunings with zero
  frequency error. Largest normalized amplitude and energy ratio errors
  were 3.75 × 10⁻¹⁵ and 5.56 × 10⁻¹⁷. A landing left 30.12% of odd
  mode energy and all even mode energy. No pedal mechanics were simulated.
* **XS04 refuted**. BridgeAttack agreed with convolution within
  1.1 × 10⁻¹² Hz and zero signed impulse error across all eight rows.
  Both isolated effects missed the discrimination threshold on one pull.
  The held-out case even reversed the sign of the unloading shift.
  A measured multi-mode bridge and independently timed separation would
  be needed before generalizing these findings to a real instrument.

| Pull | Initial impulse (mN s) | Initial centroid (Hz) | Unload ΔHz | Nail ΔHz | Both ΔHz |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 ticks | 1.273126 | 220.458942 | −0.016906 | +0.159164 | +0.011687 |
| 144 ticks | 2.482719 | 229.639225 | +0.119672 | +0.040882 | +0.171179 |

On each pull, the three signed impulse changes were −0.10, +0.04 and
−0.06 mN s. The stories retain the counterexamples. Unit checks replace
the providers with fixed lift, centered bow, absent touch and absent pulses
to ensure those substitutions fail.
