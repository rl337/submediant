# Bore and aperture controls

## Preregistered protocol against 88c1144

- NF57 and P57a. On a 1 m exponential horn with a pressure release, doubling the entrance radius at fixed logarithmic area slope should quarter absolute impedance while leaving the first three roots unchanged. First test cylinders, then slopes 2 and unseen 1.25 per metre. Check reactance at 0.5 and 1 rad/m against numerical integration within 1e−9 relative and roots within 1e−7 rad/m including refinement from 512 to 1024 steps. The first root should rise by over 0.1 rad/m with flare. Compare with the existing cylindrical bore and an area-blind response.
- NF58. Two coupled aperture modes should predict the pressures under a separate combined velocity drive within 1e−8 Pa and mean power within 1e−10 W. Diagonal loads must miss by over 0.01 Pa. Test 1800 and 2600 Hz, reject over 10% relative matrix change between 16 and 24 radial panels, enforce upstream residual and reciprocity limits and check joint passivity.
- P60a and REF01. With explicit air and entrance area, normalized Cartesian columns should recover direct impedance within 1e−6 relative L2 while a polar reading or reversed phase misses by over 1%. Recalculate the hose with P14. Independently verify stepped lossless cylinders against a transfer solver within 1e−6 relative L2 including 360 and 640 Hz reserved for validation. Removing both steps must miss by over 10%. Keep REF02 geometry and response qualifications separate from calibration.

## Replay and scope

The [archived hosts and lock](https://github.com/rl337/submediant/tree/75cdc92b45ef18ed5155850c3354751a5ccb611a/scripts/bores) and [frozen numerical outputs](https://github.com/rl337/submediant/tree/b19ebfa2a29b1ec0cf8f77bb1bb47c59160d9f3e/tests/fixtures/bores) precede the intervention. Each external run was repeated from a fresh process with byte-identical outputs on Linux. SHA-256 checks in the [observations](../../tests/acceptance/bores.py) protect each row. None of the sources below is a playback dependency. The [native services](../../src/submediant/bore_geometry.py) are opt-in analytical tools. The tests concern agreement with simulations, with no claim about the sound of a real instrument.

Use exp(+iωt), positive flow from the inlet toward the outlet, no frequency warping beyond the explicitly indicated wavenumber match, no smoothing and no fitting. The pressure and velocity phasors are peak amplitudes. All relative vector errors use the reference L2 norm, or Frobenius norm for matrices.

## NF57 and P57a — verified for the exponential family

[SlideGuide](https://github.com/dwiddows/slideguide/blob/9bed57cab850e547f79215e1fd3a8e15780355b0/horn-equation.js#L29-L106) (MIT) supplies rigid-inlet pressure u and roots in rad/m. Run the archived slide.js with Node 24.22.3 and the absolute path to horn-equation.js (SHA-256 `50d32ae063bd9589cd0a0b3bd498985de449cb1da798017fa047a5d0fccf5bf9`). Its solver sees only logarithmic area slope s. Our host obtains the missing independent solution by reduction of order. Below the first zero, integrate exp(−sx)/u² by Simpson’s rule and multiply by iωρ/A₀ to obtain the pressure per inlet volume flow in Pa s/m³. Thus the absolute area factor comes from our boundary law. SlideGuide independently checks the spatial solution and roots. ExponentialBore instead solves the constant-coefficient equation analytically, including cutoff.

The unchanged BoreSolver used a single cylinder of the same entrance radius and length. At 1.2 kg/m³ and 344 m/s its two reactances at k of 0.5 and 1 rad/m were 1993978.6092 and 5684465.5599 Pa s/m³ for 6 mm and exactly one quarter for 12 mm. Relative errors in both radii at the two wavenumbers follow.

| Slope per m | Cylinder at 0.5 | Cylinder at 1 | Maximum after |
| --- | ---: | ---: | ---: |
| 0 | 8.33e−15 | 1.28e−12 | 1.28e−12 |
| 2 | 1.446 | 2.115 | ≤1.28e−12 |
| 1.25 reserved | 0.826 | 1.201 | ≤1.28e−12 |

Refining the host changed reactance by at most 1.92e−11 relative and roots by 3.40e−9 rad/m. The [story](../../tests/fixtures/acceptance/bores/flare_response.json) recovered all twelve responses within 1.28e−12, quarter scaling exactly and roots within 2.27e−10 rad/m. The first root rose by at least 0.41999 rad/m under flare. Reusing the narrow tube value misses by 300% on doubling radius.

## NF58 — verified for two modes of one aperture

[Gabriel’s Horn exterior solver](https://github.com/MichaelMcCulloch/Gabriels-Trombone/blob/fba660ed673d1959098d148ce9327e9d3c2f7abf/src/exterior.rs#L219-L358) (MIT) supplied both the modal loads and independent boundary solves. Use the archived manifest and lock, put main.rs and upstream math.rs and exterior.rs under src, and remove only the config::Config import and unused horn constructor from exterior.rs. The original source hashes are `78ec734e39fa51c06ca6e98cd9a5b5d678ca945564a8e9e515b0744c8c26309d` and `c1d4078bd1e9110218fe3b454f78139e5fef4f20cb984853577d1c3bcd484b38` respectively. Run the release binary under Rust 1.85 with nalgebra 0.33.2 for compiler compatibility in place of 0.34.2. This checks the pinned solver functions in isolation.

Use a rigid closed cylinder 100 mm long and 60 mm in radius with one driven end, four interior constraints, 1.2 kg/m³ and 344 m/s. Radial and axial panel counts are 16/24 then 24/36. The two area-normalized modes are uniform and the first nonconstant radial Neumann mode. For the separate mixed solve the host integrates the Bessel function analytically on each annulus and drives 1 and 0.25+0.5i m/s. Compare with the matrix from unit solves using upstream quadrature. The load file stores panel count, Hz, basis residual, relative asymmetry, mixed residual, four column-major complex coefficients in Pa s/m and two mixed pressures in Pa. Complex pairs are real then imaginary.

| Panels | Hz | Diagonal error Pa | Full error Pa |
| ---: | ---: | ---: | ---: |
| 16 | 1800 | 147.30 | 1.61e−13 |
| 16 | 2600 | 199.20 | 2.43e−13 |
| 24 | 1800 | 148.43 | 2.90e−13 |
| 24 | 2600 | 200.38 | 2.28e−13 |

The [story](../../tests/fixtures/acceptance/bores/aperture_pressure.json) found a maximum 1.78e−15 W difference in half-area times the real velocity-pressure inner product. Minimum power was 2.697 W and the minimum eigenvalue of the Hermitian part exceeded 6.31 Pa s/m. Maximum residual was 6.73e−5 or less, relative asymmetry 0.00227 or less and mesh change 0.00485 or less. These discretization errors limit the physical inference. Machine precision describes superposition on a single mesh only. The test does not establish convergence in mode count.

## REF01 and P60a — verified fresh writer, historical data excluded

The [pinned teaching files](luthier2-sources.md#brass-geometry-and-response-data) matched all three registered digests. Their redistribution terms remain unresolved. We used only dimensional facts to specify a fresh calculation. No notebook execution, table extraction or comparison to those outputs. Run archived columns.py with an empty output directory and [OpenWInD 0.12.4](https://pypi.org/project/openwind/0.12.4/) (GPLv3, wheel SHA-256 `a0df790803527eec7664a984f253e949bda7bfe1eab4a04257717cdeca59fe9a`), Python 3.13.18, NumPy 2.5.5, SciPy 1.18.1, h5py 3.16 and one BLAS thread.

Specify millimetres, radii, 25 °C, inlet pressure over downstream volume flow, normalized by inlet ρc/A. For the six-section hose use FEM, losses, unflanged radiation, discontinuity masses and a 20–1999 Hz grid every 1 Hz. The inlet scale is 1843624.3851 Pa s/m³. The whitespace writer uses frequency, real and imaginary components, each with six decimal places in exponential notation. The normalized output digest is `8fbdb49f7c30a58215bae684a5da2b682128af3ed98ff7ac4ad9e1ab10ad4175`. Relative differences from direct complex values were 1.12e−7 Cartesian, 1.384 conjugated and 1.269 magnitude/radians. The first eight strict interior magnitude maxima were 59, 180, 300, 415, 521, 609, 689 and 772 Hz. The historical writer version, normalization and sign remain unproven.

The independent [stepped control](../../tests/fixtures/acceptance/bores/resolve_steps.json) uses only synthetic cylinders with ideal release and no losses or junction mass. Match k using 347.1324091790734 m/s and normalize at the 6 mm entrance with ρ = 1.177296156486458 kg/m³. The unchanged stepped BoreSolver already matched the OpenWInD transfer calculation within 6.05e−8 overall and 9.90e−8 on the held pair. Removing both steps gave 0.500 and 0.617. Restoring the scale explicitly preserved both good errors. Polar and opposite-sign readings missed by 1.00 and 2.00. This checks a new import path and preserves the existing transfer behavior.

## REF02 — independent qualifications

The [registered files](luthier2-sources.md#brass-geometry-and-response-data) matched the cylinder and valve hashes as well.

- The [author’s format](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/README.md#L19) supports the 5,981 Cartesian rows. The 541 raw maxima qualify a detector stress test only. Units, plane, phase sign and measurement history remain unknown.
- The valve markers bracket 150 mm starting 300 mm from the inlet. The separately named 300 mm path of diameter 11.5 mm ends with OPEN_END. Joining it back, replacing the 150 mm path or allowing simultaneous flow would require routing semantics. Do not infer added length. Downstream of another 100 mm cylinder, diameters 11.5, 15, 25, 50 and 120 mm span lengths 50, 100, 150 and 200 mm. Halve these dimensions only when converting diameters to radii.
- The hose instead uses radii. At 88 mm retain both 4.25 and 5.82 mm and at 1380 mm both 5.82 and 4.75 mm. The final two sections widen to 15 and 33.25 mm at 1530 and 1608.5 mm. Preserve the mouthpiece spline separately. These are declared reconstruction coordinates, with no claim of physical calibration.
