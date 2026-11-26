# Luthier body-error landscape

Map how inherited and physical body responses combine while keeping the direct pitched source, reference-derived pitch/amplitude movement, component mechanics and calibration fixed. The output includes a complete CSV, interactive HTML slice viewer, scientific plots, per-note and per-band scores, feature interactions, candidate audio and an audit manifest. Accepted instruments remain unchanged.

## Run

From the repository root, using a completed assembly study as the parent:

```sh
python3 scripts/instrument_study.py luthier landscape register build/luthier-assembly-v1 build/luthier-landscape-v1
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier landscape run build/luthier-landscape-v1
python3 scripts/instrument_study.py luthier landscape audit build/luthier-landscape-v1
```

Use a new output directory for each experiment. Registration freezes source, inputs, grid, selection rules and budget. `run` executes `fit`, `evaluate` and `deliver`; these are also individual subcommands. Open `error-landscape.html` alongside its audio and linked files. `matrix.csv` retains every labeled cell; `training.npz` and `development.npz` retain unique-candidate scores.

## Registered matrix

The seven axes produce 11,760 labeled combinations:

- Crossover method: fourth-order IIR or delay-compensated 513-tap FIR.
- Crossover frequency: 450, 700, 900 Hz.
- Inherited-body removal: low band or whole body.
- Inherited-body coefficient: 0, 0.125, 0.25, 0.5, 0.75, 1, 1.25.
- Physical-body coefficient: 0, 0.125, 0.25, 0.5, 0.75, 1, 1.5.
- Back observation weight: 0, 0.5, 1, 2.
- Aperture observation weight: 0, 0.25, 0.5, 1, 2.

The assembly is `direct + legacy + (legacyWeight - 1) A(legacy) + physicalGain L(top + backWeight back + apertureWeight aperture)`. Here `L` is the crossover low-pass and `A` is either `L` or identity. Top, back and aperture remain observations of the same coupled mechanical system. Their weights are experimental observation proxies, not independently identified radiation laws.

Exact structural duplicates reduce this grid to 9,403 candidates. Zero physical gain makes observation weights irrelevant; legacy weight one makes removal scope irrelevant. Every labeled-to-unique mapping is retained. The coefficient bound 1.25 is a parameter bound: the low-band legacy multiplier `1 + (legacyWeight - 1)L` can exceed it because of phase. The complete-transfer cap controls feasibility. At the selected candidate, legacyWeight is one, so that multiplier is exactly one at every frequency; its refined complete-transfer peak is 2.87717.

## Analysis and gates

The primary metric is 100 times the square root of equal-note mean normalized squared spectral-magnitude error. Mean PSD is computed before taking its square root, using the existing analyzer's centered 2048-frame symmetric Hann windows, hop 240, boundary zero padding, per-window demeaning and one-sided Parseval normalization. This objective is versioned separately from earlier contained-window metrics.

Training-reference percentile bands come from the equal-note training reference aggregate and are frozen before development scoring. Development need not distribute equal energy among them. The schema records achieved training shares; detailed selected-candidate band reports retain reference shares. Bands cover DC through Nyquist, including generated excess energy outside strong reference regions. Band squared losses sum to the total squared loss; their displayed percentage errors do not add.

Cached upper-triangle spectral cross-products retain phase reinforcement and cancellation. Independent direct-waveform analyzer checks verify scores. A 4,001-frequency screen covers the grid; selected and fixed audition candidates receive denser pole-aware refinement and local peak optimization against the complete-transfer cap of eight. A screen pass alone is not refined acceptance. Ranking is training-only; rejected selections advance through the frozen training ranking. The entire already-exposed development partition is mapped after selections are frozen, without reselection.

Fixed-slice plots hold other axes fixed. Profiled minima allow other axes to vary and show development error at each training-selected point. Near-optimal regions use preregistered thresholds of 5% relative squared loss and one error percentage point. Structural duplicates do not inflate rank correlations or near-optimal counts.

## First experiment: 2026-11-25

The baseline scored 41.0486% training and 46.3161% development. Training selected IIR 700 Hz, unchanged inherited body, physical gain 0.5, back weight 2 and aperture weight zero: 40.1370% training and 47.5850% development. Three development notes improved and seven regressed. Centered shape error changed from 32.4919% to 32.3289%, while mean development power/reference rose from 1.0183 to 1.0776. Thus the small shape improvement did not yield better overall error.

The best zero-physical-gain training point was almost tied at 40.1842%, with development error 46.4060%. There were 493 candidates within 5% relative squared loss and 508 within one error point. Training/development rank correlation was 0.9181 across 8,734 screen-passing unique candidates. This broad agreement about poor regions does not make the training optimum generalize.

At aligned FIR 700 Hz with unit observation weights, increasing physical output dominates the error rise; changing inherited-body strength has comparatively little effect. Simple duplicate energy is therefore insufficient to explain this response mismatch. The back and aperture optima hit grid boundaries, but the nearly tied zero-physical solution and development regression prevent interpreting these as recovered physical properties. Retain the incumbent. Next investigate component spectral shape, damping and relative phase across additional performances before expanding mixing bounds.

All 858 tests passed (four skipped). Audition candidates reproduced exactly offline, with direct-score discrepancies around floating-point roundoff. Seven native preparatory/control executions stayed within the budget of eight. All matrix assemblies are offline; FIR delay compensation does not claim native zero-latency behavior.

This remains one previously examined URMP violin recording, not fresh validation. Geometry is an authored flat coupon, simplified back and cavity rather than a measured violin. Arching, ribs, bassbar, flexible bridge, directional radiation and source/body feedback remain unresolved. Local corpus provenance and licensing metadata are inherited; the archive has not been byte-authenticated against the published distribution. No instrument is promoted by this study.

See [body assembly](luthier-body-assembly.md) and [Luthier](luthier.md).
