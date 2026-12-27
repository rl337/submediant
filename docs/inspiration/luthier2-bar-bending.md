# Thick bars and held-out plate modes

## Frozen gates on a4ece8c

* **XK11**. Does shear plus rotary inertia improve higher-mode prediction
  over the thin beam? Use free bars, 10 and 25 mm thick, plain and with
  a 40% cosine-squared cut over the middle 60%. Use 12 GPa, 750 kg/m³,
  Poisson ratio 0.3 and shear factor 5/6. Adjust length independently to
  440 Hz for each model. Compare modes 2–4 with a global Legendre
  displacement and rotation calculation. Require its orders 40 and 56
  to agree within 0.2%, native 80 and 160 elements within 1%, fundamental
  within 0.01 Hz and all fine-grid upper frequencies within 1%. Require
  at least 75% RMS relative error reduction per bar versus FreeBarSolver.
  Record individual corrections with shear or rotary inertia suppressed.
* **NF20 and P20a**. On a synthetic 0.30 by 0.22 by 0.002 m plate,
  2700 kg/m³ and Poisson ratio 0.3, excite no audio. Run MAGPIE on
  a 10 mm grid at 200 GPa and 72 GPa. Use translational support
  stiffness 1e16 and rotational stiffness zero, then hold out an
  additional rotational restraint of 1e16. Fit only the first three
  supported frequencies. NF20 requires relative modulus agreement
  with youngcalc and 72 GPa within 0.1% and prediction of modes
  four through six within 0.1%. P20a requires all six restrained
  modes within 0.1% with that same inferred modulus and corresponding
  unit-scale spectrum. Reusing the first support must miss by over
  5% on at least one mode. This tests transfer between prescribed
  supports, not simultaneous recovery of unknown restraints.
* **NF19**. Give VKPlate eigenMAC three rectangular sine modes (1,1),
  (2,1), (1,2) on 8 by 6 and 16 by 12 intervals. Exchange the first
  two on the fine grid, reverse the signs of the original first and
  third. Require the same ordering as the upstream host and the known
  permutation, normalized shape errors below 1e-10 up to sign and
  positive overlap above 0.99 with the interpolated reference after
  native orientation. Unsorted comparison must lose one mode below
  0.1 absolute overlap. Repeated eigenvalues are excluded.

## Results and replay

The [protocol](https://github.com/rl337/submediant/commit/c7317a3a06a135ec41d6b38b5ccc2194f186d62e)
and [independent programs](https://github.com/rl337/submediant/tree/f26d3f5635b120d1cc9405919d1a30024c811a1f/scripts/bar22)
precede the new providers. Run `PYTHONPATH=src:tests python -m acceptance run`
at the [integrated revision](../requirements/stories/luthier2-experiments.md)
with each ID below. BarBendingConfig extends BarGeometryConfig and shares
AlignmentBindings with the family model. The [substitution tests](../../tests/test_bar_bending.py)
reject wrong upper frequencies, nominal material and inverted orientation.

### XK11 verified · taloneth_thick_bar

[Pajupilli's thick-bar discussion](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L38)
motivated separating shear and rotation. All dimensions and materials are
synthetic. The reference integrates a global Legendre expansion separately
on each side of the cut boundaries. Native ThickBar uses linear displacement
and rotation with midpoint shear, consistent mass and free ends. Each
case retunes length. Constraining the shear strain to zero retains rotary
inertia alone. Eliminating massless rotations retains shear alone.

| Cut | Thickness mm | Fitted length m | Thin RMS % | Rotary only % | Shear only % | Both % |
|---|---:|---:|---:|---:|---:|---:|
| Plain | 10 | 0.305103 | 2.1333 | 1.4595 | 0.7081 | 0.0501 |
| Plain | 25 | 0.481005 | 5.1194 | 3.3319 | 1.5031 | 0.0477 |
| Undercut | 10 | 0.245987 | 2.4786 | 1.7041 | 0.7868 | 0.0509 |
| Undercut | 25 | 0.387691 | 5.9159 | 3.8715 | 1.6322 | 0.0481 |

Each RMS is relative to reference modes 2–4. The order change was below
4.51e-8 relative, element refinement below 0.227%, first-mode tuning
error below 0.000002 Hz and maximum fine-grid error below 0.076%.
The worst RMS ratio was 0.02349 or less. This tests discretization of
a shared constitutive model. It does not validate real wood properties.

### NF20 and P20a verified · taloneth_plate_modulus and taloneth_plate_edges

Direct [MAGPIE](https://github.com/Nemus-Project/magpie-python/tree/9779bbd9f461de55c196ca7080c12ea6a6056407/magpie)
spectra supply both controls. PlateScale regresses squared frequencies
at fixed geometry and limiting supports. Its 72.0000000174 GPa
estimate agreed with youngcalc within 1e-12 relative. The host's unused
TestFreq slice skips the first withheld index. The native stage explicitly
scores all three withheld indices, including index four (one-based).
Their worst relative error was below 1.66e-10. The second support
missed by at most 3.50e-10 relative with its nominal spectrum, versus
46.07% maximum error reusing the wrong support. This scaling assumes
effectively fixed boundary conditions. Finite compliant supports need
a new solve as the ratio of material stiffness to support stiffness changes.

### NF19 verified · taloneth_plate_grid

The [VKPlate eigenMAC routine](https://github.com/Nemus-Project/VKPlate/blob/bf842a6dd775d530ba28440f4233bb5225157725/private/eigenMAC.m)
restored labels 1, 2, 3 in Octave 9.4. The native grid service uses
bilinear interpolation and maximum total squared overlap. The host
retains input signs. Unit shapes matched within 3.54e-16 up to sign,
with native orientation giving at least 0.99738 positive overlap.
An unmatched pair had overlap below 1e-15. This one exchange does not
establish equivalence of the assignment algorithms for larger permutations.

### Rebuild the targets

In a separate checkout of f26d3f5, run `PYTHONPATH=src python scripts/bar22/spectral.py`
with one BLAS thread for bar.json. For mag.json place the four pinned
MAGPIE modules together on PYTHONPATH and run `python scripts/bar22/host.py`
with NumPy, SciPy and Matplotlib. For grid.txt run
`octave-cli -qf --path /path/to/VKPlate/private scripts/bar22/grid.m`.
Both upstream tools are GPLv3 and were run separately. Only numerical
observations and independent hosts are retained. Compare numerical values
by the gates above across systems. The [actions](../../tests/acceptance/bending.py)
check SHA-256 of the stored controls.

| Host input | SHA-256 |
|---|---|
| Dxx_coeffs.py | f83eaf703b7240818eec96f5711143de4021a6f064cced17e82e25e8a570f326 |
| bhmat.py | 7cddc7d24a04b65023c6f3f329bb42b0ef8221366b4b22250490e3319fb67a99 |
| magpie.py | a56d8417712aa2c6863fc05a99a1b960249dd0d3413af2e5eace3319567e118f |
| youngcalc.py | 6f190fd77aa925183c7c1374380a714db40e0fa6e83150a5969aacf9c65c1d2d |
| eigenMAC.m | b5ef69b0a09e0df0aa0c272bd21da454d48f23ceb196e0df11a17e0e39eba667 |

## REF11 open · original evidence

The four links below need primary text and reuse checks. The available
bibliographies identify the questions but do not supply calibrated
targets. No article scans or numerical observations from them were used.

* [Pajupilli vibraphone](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/vibraphone.md#L510)
  marks Bork's [1990 mallet study](https://publica.fraunhofer.de/handle/publica/269354)
  as abstract-only and the [1995 tuning paper](https://doi.org/10.1016/0003-682X%2895%2993953-F)
  as secondary. [Forte](https://github.com/jdthaler/forte/blob/10cb25e87a1dc9537f4b1a1dc7d9642314d54e9c/marimba/README.md)
  corroborates the tuning citation. Check shock spectrum definitions,
  impact speed, bar profile and support positions against the originals.
* [Pajupilli choir](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/choir.md#L966-L968)
  cites [Henrich, Smith and Wolfe](https://www.phys.unsw.edu.au/jw/reprints/SATB.pdf)
  for soprano, alto, tenor and **baritone**. Do not silently substitute
  bass observations. Verify the study's tuning criterion and vowels
  independently of implementation thresholds.
* [Pajupilli jet bibliography](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/jet_and_losses.md)
  and [ACMT](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/dwgRadiation.m)
  point to [Silva et al.](https://arxiv.org/abs/0811.3625).
  The [metadata](https://github.com/open-retractions/open-retractions/blob/e1bcb2933029e96b0d01190b6835a3c9e5c649b4/api/doi/10.1016/j.jsv.2008.11.008/data.json)
  records an [erratum](https://doi.org/10.1016/j.jsv.2014.10.001).
  Its effect on the flanged and unflanged approximations is unverified.
  Inspect both texts before adopting coefficients.

The cited primary hosts returned HTTP 403 from this workspace. SHA-256
of the text inputs actually inspected follows.

| Lead | SHA-256 |
|---|---|
| vibraphone.md | 683c4aa6085a3d9b24acd64dec217425f525a9150353f59626404fb63a0ec2fe |
| choir.md | e1a600c04e4d9f7cb5a1bee17d976a7e6b775c575f4f9223e2b122b7ca6af964 |
| jet_and_losses.md | d1c201b13880542c1ef1d8e3cb1d7178f7c519254b32acddd4266a6c2d7f146f |
| correction.json | 7569e6a4d3e35b73d123dfb63bae001e3c229a238f31e056f721414aaa633bf0 |
