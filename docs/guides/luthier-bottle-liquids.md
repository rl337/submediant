# Bottle, liquid and fill parameter matrix

Use `luthier liquid-matrix` to register reusable liquid/load definitions, generate
a bottle × liquid × fill matrix, and audition the currently implemented
displaced-air response. The first run is
`build/luthier-vessels/liquid-matrix-v1/`; open its `index.html` to filter rows,
inspect properties and play air-only previews.

This parameterization is separate from the cave scene. It does not change the
existing bottle definitions, can refinements or rendered cave packages.
See [the vessel study](../inspiration/bottles-and-cans-at-the-cave.md) for the
inherited bottle geometry, source qualifications and earlier listening work.

## Matrix contents

The three existing glass forms are the 330 mL longneck, 500 mL broad swing-top
and 750 mL Bordeaux. Each gets one empty baseline and fills at **25%, 50% and
75% of nominal labelled capacity**. These are volume fractions, not liquid heights
or fractions of the earlier approximate empty air volume.

| Bottle nominal capacity | Liquid volumes in the default grid |
|---|---|
| 330 mL | 82.5, 165, 247.5 mL |
| 500 mL | 125, 250, 375 mL |
| 750 mL | 187.5, 375, 562.5 mL |

Six reference profiles cross all bottle/fill combinations. All property snapshots
are at 20 °C; there is no temperature interpolation.

| Profile | Density kg/m³ | Dynamic viscosity Pa·s | Liquid–air surface tension N/m |
|---|---:|---:|---:|
| Water | 998.2 | 0.001002 | 0.0728 |
| Glycerol–water, 20% by mass | 1047.9 | 0.00176 | 0.0707 |
| Glycerol–water, 50% by mass | 1126.0 | 0.006 | 0.0686 |
| Glycerol–water, 60% by mass | 1153.8 | 0.0108 | 0.068 |
| Glycerol reference | approximately 1260 | 1.410 | 0.0634 |
| Silicone oil SOM10 | 937.2 | 0.00937 | 0.0201 |

Water values are from Julien's *Essentials of Hydraulics*,
[Table 1.3](https://assets.cambridge.org/97813165/13095/excerpt/9781316513095_excerpt.pdf).
The aqueous mixtures and SOM10 oil are from Planchette, Lorenceau and Brenn,
[ICLASS 2012, Table 1](https://ilasseurope.org/ICLASS/iclass2012_Heidelberg/Contributions/Paper-pdfs/Contribution1140_b.pdf).
Its mixture concentrations are mass percentages, and the paper describes dyed
aqueous solutions. SOM10 viscosity is supplier data reported by the authors;
its density and surface tension have separate provenance. Surface tension is
against air, not the table's separate liquid–liquid interfacial tension.

The [OECD glycerol reference, p5](https://hpvchemicals.oecd.org/ui/handler.axd?id=4b0a2d87-3183-40d4-84f5-0e118c647b19)
retains the source's stated purity range of 95–99.5%. It is not labeled as an
exact pure-glycerol specimen. The approximate density converts its reported
relative density of 1.26; viscosity and surface tension are compiled reference
values. These are literature property profiles, not measurements of our bottles.

A second series varies dynamic viscosity through **0.001, 0.01, 0.1, 1 and
10 Pa·s**, holding density, surface tension and temperature at the water-reference
values. These are explicitly hypothetical Newtonian controls, not mixtures that
we claim can be prepared. Real-liquid comparisons vary several properties at
once; the controls isolate viscosity as a future model input.

The default inventory is 54 reference-liquid conditions, 45 viscosity controls
and three empty baselines: **102 rows**. Shared air-state IDs make the 12 distinct
implemented acoustic states visible, with 24 impulse/wind preview WAVs.

## Parameter ownership and supported behavior

[`vessel_liquids.py`](../../src/submediant/vessel_liquids.py) supplies immutable,
validated types:

- `LiquidProperties`: density, **dynamic** viscosity, liquid–air surface tension,
  temperature, composition basis, Newtonian assumption and per-property evidence.
  Kinematic viscosity is derived as `dynamic viscosity / density` in m²/s.
- `LiquidFill`: liquid definition and actual volume in m³; mass derives from
  volume and density. Zero volume canonicalizes to an empty load without liquid
  identity, retaining the exact original cavity response.
- `FilledGlassBottle`: composes an existing `GlassBottle` with that load. Liquid
  properties do not belong to the glass material or change the unfilled body.
- `FilledAirResolver`: computes approximate remaining air volume by subtracting
  liquid volume from the inherited empty acoustic-volume approximation.
- `LiquidMatrixBuilder`: owns the bounded grid; `LiquidMatrixConfig` exposes
  typed grid, resolver and implementation hooks through the existing DI pattern.

The resolver keeps opening geometry, end correction, sound speed and authored
air-mode loss fixed. Its current response depends on displaced volume alone.
Equal bottle/fill states therefore produce identical audio across liquids and
viscosities. This is an expected model invariance, **not evidence that viscosity
has no acoustic effect**.

The inherited empty volume is an approximation informed by brimful capacity in
some bottles and an authored estimate in another. It is not a measured cavity
excluding the neck. For the 330 mL longneck, a nominal half fill is 165 mL;
subtracting it from the inherited 346 mL approximation leaves 181 mL of modeled
air. The water load is 0.164703 kg. Air frequency scales by `sqrt(346/181)`.

The 75% maximum is a **study fill bound**, not verified neck clearance. Actual
internal volume–height profiles remain unknown. The resolver rejects fills
outside its supported bound or with insufficient remaining modeled air.

The matrix explicitly records these pending mechanisms:

- Added liquid mass and altered coupling of glass wall modes.
- Viscous dissipation and mode-dependent decay changes.
- Free-surface motion and sloshing.
- Liquid impacts, entrained bubbles and their radiation.
- Air-jet feedback and temperature-dependent property interpolation.

There is no universal viscosity-to-T60 conversion. The inherited glass wall modes
are not rendered as predictions for filled bottles. This pass exports only air
responses, with one fixed listening gain and a shared, identified turbulence drive.

## Generate, reuse and audit

From the repository root:

```sh
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier liquid-matrix --help
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier liquid-matrix register build/luthier-vessels/new-liquid-matrix --seed 337
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier liquid-matrix run build/luthier-vessels/new-liquid-matrix
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier liquid-matrix audit build/luthier-vessels/new-liquid-matrix
```

Choose a new directory for each registration. The protocol freezes complete
bottle/liquid/fill snapshots, axes, units, air assumptions, bounds, pending
capabilities, environment and source archive. Execution verifies exact condition
membership against those frozen axes, not merely the row count.

`matrix.csv` is the flat table; `matrix.json` includes resolved quantities and
shared acoustic IDs. `definitions.json` retains complete typed-definition
snapshots, provenance, units and model qualifications for reuse. These files
do not depend on mutable catalog lookup to describe the registered states.

Preview sharing keys the complete cavity parameters, ambient assumptions,
sample rate, renderer identity/options and drive hash. Two liquid labels alone
never establish response equality. `report.json` lists the identical-response
groups; `complete.json` binds the actual output inventory and decoded WAV checks.
Auditing retained evidence does not require current source files to match old pins.

Example using a supported state directly:

```python
from pyiv import get_injector
from submediant.luthier_vessels import GlassBottle, vessel_catalog
from submediant.vessel_liquids import (
    LiquidFill, FilledGlassBottle, FilledAirResolver,
    LiquidMatrixConfig, reference_liquids,
)

bottle = next(b for b in vessel_catalog() if isinstance(b, GlassBottle))
water = reference_liquids()[0]
state = FilledGlassBottle(bottle, LiquidFill(water, 165e-6))
resolver = get_injector(LiquidMatrixConfig()).inject(FilledAirResolver)
cavity = resolver.resolve(state)
print(state.fill.mass_kg, cavity.air_volume_m3, cavity.frequency_hz)
```

The [tests](../../tests/test_vessel_liquids.py) cover SI conversions, strict
property round trips, provenance, invalid states, exact empty PCM parity,
volume/frequency scaling, equal-fill invariance, grid bounds, Config overrides,
standalone exports and corruption detection. The run is a parameter study;
there is no fitting, automatic instrument promotion or acoustic-fidelity claim.
