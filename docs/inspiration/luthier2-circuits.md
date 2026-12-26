# Circuit controls for simultaneous changes and repeated gestures

## Frozen comparison on f0ed8de

These are absolute agreement studies. There is no equivalent wave port,
capacitor state or scanner table in the existing model. Use external
numerical baselines in place of old samples. Pin inputs and outputs at
the same frame, without alignment or normalization. Require two identical
process captures, finite complete rows and the negative controls below.
Invalid evidence is inconclusive. Exceeding any error bound refutes
the corresponding agreement claim. No playback claim.

* **NF18 and P18a.** Recomputing a series impedance after a batch of
  edits should preserve the capacitor's incident wave and match immediate
  propagation independently of edit order. At 48 kHz start with 1 kΩ,
  2 kΩ and 10 nF. Change all three at frame 3, in all six orders, to
  2 kΩ, 500 Ω and 22 nF or the held 330 Ω, 820 Ω and 4.7 nF.
  Drive 1 V, 0.5 V, 0 V, −0.375 V, then four zeros. Use the source
  sign giving positive charge. Compare both nested parent impedances
  (1e−9 Ω), capacitor incident and reflected waves (1e−12 V) and
  instantaneous stored energy (1e−19 J). Require the external deferred
  and refreshed run to agree with immediate propagation. Leaving
  deferred leaves disconnected from parent refresh must cause over
  1 Ω and 1e−4 V peak error in each case. Check the initial charge
  from Kirchhoff's law. Parameter work is outside this test.
* **NF23.** A reversible linear sweep over nine taps, one slot after
  the phase origin, should reproduce both channel weights of BYOD
  at table nodes. Test all nine taps at indices 0, 16, 63, 64, 95,
  191, 255, 384, 512, 640, 767, 895, 959 and 1023 of 1024.
  Hold the odd indices out. Require unit sums and maximum absolute
  coefficient error within 3e−6. Using identical channel phases
  must miss by over 0.5 on both partitions. No rotor, audio filtering,
  modulation smoothing or interpolation between table nodes.
* **NF24 and P24a.** A linear capacitor state transition measured with
  one unit excitation per column should reproduce a circuit's second
  hit better than clearing all charge. Drive the hat resonator at 48 kHz,
  82 kΩ feedback, 680 Ω ground and 27 nF for both tuned capacitors.
  Apply one frame at 1 V then one at −0.375 V or held 0.625 V, separated
  by 3, 11 or held 23 frames. Measure all three capacitor incident
  waves and output for every frame through 15 frames after the second hit.
  Compare continued, first-only and fresh second-only runs. Require
  all voltages and the superposition residual within 5e−5 V (single
  precision accumulated through 39 frames). In each pair require
  over 1e−4 V second-window peak difference in capacitor state and
  in output versus a fresh circuit. No mechanical contact or hat sample.

## Results and limits

**NF18 and P18a verified.** All 12 runs agreed at both nested
impedances exactly. The maximum capacitor wave discrepancy was
2.23e−16 V or less and the stored energy difference at most 1.25e−24 J.
The first incident wave of 0.515464 V matches the initial voltage
divider multiplied by two. The external deferred scope refreshes
its listed elements on exit. Deferring just the leaves without then
refreshing their ancestors left at least 675.35 Ω peak total error
and 0.12231 V peak wave error in every run. Explicit propagation
from the inner pair restored agreement. SeriesCircuit calculates the
series sum after applying all edits to an immutable load. It retains
the prior incident wave when capacitance changes. This says nothing
about charge conservation in a moving physical capacitor.

**NF23 verified.** The largest weight discrepancy was 2.39e−7 on
even nodes and 4.64e−7 on held odd nodes, rounded up. All sums
were unity. Copying the left sweep to the right missed by 0.99902
on each partition. TapScanner uses distance along a reflected sweep.
The probe evaluates the pinned float constructors on their table
grid and executes the original phase inversion with scalar vector
operations. It never runs the full plugin. P23a still needs an
independent rotating speaker comparison.

**NF24 and P24a verified.** Each new instance starts discharged.
A unit input and three initial unit incident waves identify four
one-step responses. CapacitorBank applies the resulting linear map to
new drives. Its largest discrepancies across 510 frames were below
2.78e−7 V for internal waves and 3.14e−7 V for output. External
superposition held to 3.58e−7 V. Clearing the state changed the
second window by at least 0.70147 V internally and 0.66491 V at the
output. The table gives peak absolute differences for each paired run.

| Spacing in frames | Second pulse in V | Native versus paired, all channels in V | Fresh versus continued output in V |
|---:|---:|---:|---:|
| 3 | −0.375 | 1.43e−7 | 1.04328 |
| 3 | 0.625 | 2.82e−7 | 1.04328 |
| 11 | −0.375 | 2.04e−7 | 0.66492 |
| 11 | 0.625 | 1.32e−7 | 0.66492 |
| 23 | −0.375 | 3.13e−7 | 0.71770 |
| 23 | 0.625 | 1.32e−7 | 0.71770 |

The three internal coordinates are C4, C58 and C59 incident wave
voltages. The fourth reading is the scalar output of processSample.
Use new instances for isolated controls since the upstream reset
clears C58 and C59 only. The same WDF library underlies NF18 and
NF24. These measurements do not provide two independent validations
of that library, a physical drum machine or other circuit settings.

## Provenance and replay

The [frozen host and protocol](https://github.com/rl337/submediant/tree/e9bd966fb2ceeac7dbd3810fe146364394befba1/scripts/circuits)
precede the native response models. The host invokes these sources in
a private local build. No upstream code, compiled plugin or audio is
included in the reference file.

| Source | Terms and role | SHA-256 of original input |
|---|---|---|
| [Chowdhury DSP chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/single_include/chowdsp_wdf/chowdsp_wdf.h) | BSD-3-Clause, double series tree and scalar float hat dependency | `f4ed8c854314cc6943cc9c92295ab8f5117e6c7e94b3e250f3d2cf3d3967d4e6` |
| [Jatin Chowdhury, BYOD](https://github.com/Chowdhury-DSP/BYOD/blob/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9/src/processors/modulation/scanner_vibrato/ScannerVibrato.cpp) | GPLv3, isolated tap table and inverted phase | `2e7ccf01234bb26fd6e2c984dc0d5714b708fef37e01b9d55118afafabcf31ee` |
| [Jatin Chowdhury, WaveDigitalFilters](https://github.com/jatinchowdhury18/WaveDigitalFilters/blob/f391774967fa29aa595de6b594077167a9502765/TR_808/HatResonator/src/HatResonatorWDF.h) | GPLv3, electronic hat pulse control | `a1d30d6a4c15e31fb9921c060758bd63cfb5377a0d519e0538b703fc7c3639f8` |

On Linux with GCC 14.2, use the pinned baseline revision. Put the three
Git repositories under one source directory using their original names.
Run `bash scripts/circuits/capture.sh "$sources" build/circuit-replay`.
The probe uses scalar C++17 at O2 with floating-point contraction off.
The hat header exposes internal state for observation and initialization.
Its resulting SHA-256 is `655639d301141e123f8d594e3ce6c363957e2b43a65518f567f179f02638523f`.
The unused SIMD include and GUI declarations are stubbed. The original
sample rate of the input capacitor is already 48 kHz.
Two fresh processes produced identical [numerical traces](../../tests/fixtures/circuits/reference.txt)
with SHA-256 `55d680416cbe029669e4ba36ac7166bf4e6298651c7f3443ad337924d3d52d20`.
The hash identifies this capture. Replaying the native stories uses
the stated tolerances against the saved numbers.

The [three stories](../../tests/fixtures/acceptance/circuits) exercise
[the native services](../../src/submediant/circuit_response.py) through
CircuitConfig. The [provider tests](../../tests/test_circuit_response.py)
reject stale components, identical channels and a memoryless response.
