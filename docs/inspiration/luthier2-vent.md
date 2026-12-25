# WIND04, P14a and P66a/b — vent position, opening and bore load

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in two passive numerical fixtures** on base `6c6f2e8`. [OpenWInD 0.12.4](luthier2-sources.md#openwind) motivated tracking antiresonances alongside maxima. [Brochec’s notebook](luthier2-sources.md#flute-physical-modelling) motivated the pass-through control. Both are concept references. All data and implementations here are local. No external solver, performance recording or breath calibration was used.

## Frozen measurement

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_vent_study.py) predicts that allowing partial openings, section area changes and compliance will recover the extrema missed by [AIR01](luthier2-holes.md) with binary holes. Freeze AIR01 on a cylinder with vent fractions rounded to closed or open. Use a separate nodal admittance solve as the target. The [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_vent_trial.py) transfers pressure and flow upstream from the foot, splitting the chimney into open and capped parallel areas. This is a reduced partial opening law.

Use 1.2 kg/m³ and 344 m/s, with no temperature model. Drive inward at the inlet with unit volume flow, positive imaginary time convention, foot resistance one ninth of local characteristic impedance. The 430 mm tube starts at 8 mm radius. Split at 75, 220, 280 and 340 mm. Each chimney is 15 mm long with 4 mm radius. Cross these controls independently.

* The first vent opens to 0, 25 or 100 percent. The other holes are open except for the optional closed middle finger.
* Five sections use equal radii or a stepped approximation to a flare with radii increasing in four equal increments to 12 mm.
* A passive inlet compliance of 0 or 5e−11 m³/Pa represents reed loading. This cannot identify oscillation register or active reed motion.

Score the complex impedance in Pa s/m³ from 50.125 to 2399.625 Hz every 0.5 Hz. Take the first two strict maxima and minima in frequency order. Require each frequency within one bin, each complex value within 1e−7 relative and the full relative L2 error within 1e−8. Require smaller worst error than AIR01 and at least one peak change above 0.1 dB per factor.

## Results

Across 24 cells the worst relative error fell from 2.669 to 6.63e−13 or less. The largest absolute peak changes for opening, taper and compliance were 9.83, 13.44 and 9.70 dB. For the cross fingering on a cylinder without inlet compliance, the first peak moved from 319.125 to 413.125 to 570.125 Hz. The first dip moved from 607.625 to 636.125 to 681.125 Hz. Opening the vent fully suppressed the first peak by 8.39 dB and strengthened the second by 7.12 dB. The second peak also shifted from 789.625 to 816.625 Hz. This rules out claiming fixed upper tuning from suppression alone. P65a stays open.

P66 uses a separate matched junction. Launch a 1 Pa impulse at 48 kHz and 343 m/s. For side-to-main area ratio a, expect reflected pressure −a/(2+a) and normalized side flow 2a/(2+a) within 1e−12. Disconnect the other branches. With zero area there was no return. At ratios 0.125 and 0.25, moving the port from 100 to 200 mm moved the first reflection from frame 28 to 56, meeting the 28 ±1 frame criterion. Doubling area changed normalized flow from 0.11765 to 0.22222 with no timing change. Injecting coincident taps failed timing alone.

## Replay

Use a fresh directory for each pair. The Linux digests are provenance for this run. Replay both measurements together on other systems.

```sh
python scripts/instrument_study.py luthier vent-study --output build/luthier2/WIND04/before.json
python scripts/instrument_study.py luthier vent-study --baseline build/luthier2/WIND04/before.json --output build/luthier2/WIND04/after.json
```

* Before `ebbbf581ac571178f70491fc60d119ae52ae3b1404ac0c6445665cf44b93f824`
* After `b5f994b3788a567bc20c4cbc881949c13086924786fb753c984099bde55a71c5`
