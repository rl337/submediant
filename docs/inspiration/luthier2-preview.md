# CORE01 — Preserving overlapping bridge motion

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for six transfers in one synthetic assembly.** Selecting six modes once for both registers reduced median relative velocity error from 1.0000 to 0.000116. Median relative complex error in the quieter drive's band fell from 0.81576 to 0.00525. This tests the basis selection on an existing solver. Runtime and equipment behavior remain separate studies.

## Frozen comparison

[Resonant Grand](luthier2-sources.md#resonant-grand) motivated the reduced preview. Use the existing [BridgeSolver](../../src/submediant/luthier_bridge.py) and a default soundboard with 110 and 440 Hz strings at stations 0.25 and 0.75. Keep both transverse directions. All fixtures are local. The full reference retains all eleven coordinates. The [control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_preview_study.py) selects six modes near the first register and then six near the second, projecting displacement and velocity in the mass metric at the switch. This local comparison policy deliberately tests the cost of changing basis.

Apply 1 N for one 24 kHz step through the first transverse port. After 601, 1201 or 1801 steps, apply 0.02 N for one step to the other string. Repeat in reverse order. Measure the first port's velocity during the next 200 ms. Score relative L2 error over the trace and separately on the Hann-windowed complex Fourier coefficients within 20 Hz of the second center. The quieter drive's band includes residual motion from the first drive. No normalization of the individual responses.

## Change and result

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_preview_trial.py) uses a single round-robin selection across both registers, with the same six coordinates and projection boundary. Require both median errors to drop. At each switch require a smaller mass-norm velocity jump than the local control and less than 1e−12. The largest jump was 7.02e−19 or less. All six quieter-band errors were below 0.009. The injected local policy failed. This does not guarantee an adequate budget on other boards or under nonlinear contact.

## Replay

```sh
python scripts/instrument_study.py luthier preview-study --output build/luthier2/CORE01/before.json
python scripts/instrument_study.py luthier preview-study --baseline build/luthier2/CORE01/before.json --output build/luthier2/CORE01/after.json
```

Baseline SHA-256 `8400bb46eb6f45ee618b01ac0b603cee94d6dc92923dad96eb13914a615a26e6`. Paired SHA-256 `d2a2132a4702adb7bcd13899332d7c2555e64911088ed088ba709aa591c652b2`.
