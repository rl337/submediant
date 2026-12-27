# NF14 · OpenWInD impedance extrema

## Frozen comparison

[OpenWInD](luthier2-sources.md#openwind) 0.12.4 supplies an independent
numerical reference. At base `d70351d` BoreSolver handles ideal shunts and
a finite foot load. Hypothesis: including chimney radiation and junction
inertance will reduce worst peak and dip frequency error versus those
ideal shunts. No fitting. Gate each fingering separately on the first
three strict maxima and minima of |pressure / volume flow|. Require each
frequency within one .5 Hz bin, complex pressure/flow within 1% relative
at the reference bin and strictly smaller worst frequency error per row.
Keep failed rows even when another fingering passes.

Use a 540 mm cylindrical bore of radius 7.5 mm with holes at 280 and
395 mm from the input, radii 3 and 4 mm, chimney heights 6 and 7 mm.
Use 20 °C, uniform air, unflanged radiation, no wall losses, no matching
volume, transfer matrices. Sweep 60.125 to 2200.125 Hz by .5 Hz.
Use both shut, distal open, and both open for development. Reserve
proximal open with distal shut until after implementation. The same
terminal load and air constants apply to both native paths. No reed,
player, loss calibration or measured instrument is implied.
