# Transfer of a pluck between settings

## Frozen comparison v1

Three independent agreement studies. No fitting, retries or listening selection.
One double precision native evaluation per row. Score aligned samples without
gain, polarity or time correction. Relative error is L2 difference over target
L2 unless specified. Missing or nonfinite evidence is inconclusive. Verify
each hypothesis only if **all** its gates pass. These are independent target
comparisons and sensitivity controls. They cannot measure production improvement.

* **XS03**. Two measured spectra of the same string should identify its signed
  response even at one hand's nodes. Independently integrate a uniform contact
  over fixed-end sine modes 1–24, with unknown response
  (1 + 0.2 cos n)/sqrt(n), then measure signed sine amplitudes of one second
  at 8192 Hz, fundamental 100 Hz. Positions and full widths in string lengths
  are (1/4, .02), (1/5, .04), held (0.317, .03). Mask absolute contact factors
  below .05 before inversion. Expect six missing modes from hand one,
  only mode 20 unresolved together. Never score that mode as recovered.
  Error across observable held bins and separately the five recovered nodes
  must each be below 1e-8 (quadrature and projection roundoff).
  Coloring hand one's spectrum again must miss by over .2.
* **P04a**. Signed bridge cross motion should persist independently of
  pick stiffness, tension and pickup gap. Use the linear static limit of a
  midpoint pick on a .64 m string. A 1 mm stroke in direction (.8,.6) acts
  through a spring (800 or 3200 N/m). Both ends share support translation
  along (1, ±.5), compliance .0008 m/N, tension 50 or 90 N. Observe vertical
  flux change for gaps .003 or .005 m using a cylindrical pole (radius .002,
  length .01 m, normalized field). Independently minimize elastic energy
  by a coupled three-coordinate linear solve and integrate the axial field
  gradient. Across all 16 combinations require max absolute errors under
  1e-9 N pick force, 1e-12 m string and support vectors, 1e-9 flux change.
  The eight matched sign pairs must reverse lateral support, each stiffness
  and tension pair must change force by over .001 N, each gap pair must
  change flux by over .001 while mechanics remain identical. Tolerances
  allow double roundoff and integration error. No dynamic sustain claim.
* **IR31**. A plucked loop with a slewed fractional delay should reproduce
  the direct string model through an anjok move. Capture 8192 samples at
  44100 Hz, direct tune 220 Hz, triangle blend zero, velocity .5, factory
  loop filter, slope 132 Hz m (test setting), move at frame 1024 to .55 m
  and held .72 m. Compare each complete trace and post-move suffix within
  .01 relative error to allow accumulated float32 loop error. Both suffixes
  must differ from the unmoved host by over .05 and all targets must have
  RMS above .001. No plugin effects, recorded gayageum or T60 claim.

## Credit and inputs

* [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L748-L813),
  MIT or Apache 2.0, inspired removing reference excitation. SHA256
  `99af5ccb34e6aba2a9332ca982240cc4b2d10a9273eb1cfb2c20cee5d97407c0`.
* [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407-L1466),
  Apache 2.0, inspired signed loading, spring and cylindrical pickup.
  SHA256 `50fcf72341173bff437b0932558dcf192ee7d2ff364ac121e57abc7018f7b6ed`.
  Both analytical targets are original simulations, independent of upstream data.
* [David Hilowitz's GayageumSynth](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L50-L236),
  MIT, direct isolated G1GayageumString output. SHA256 for cpp and h
  `e08b57499103f863699e5f824425b52ea7259679373cbd32ba4f11e4944d8505`
  and `475d51749d35525dbdf85533ea350ad20cd3855421aa2f0f9d2ee83344703fc5`.
  Only JUCE min, max and limit helpers are replaced by standard C++.
