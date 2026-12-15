# Extend Luthier through pyiv

Start with `luthier list --json` and `luthier COMMAND --help`. From a source
checkout, `python3 scripts/instrument_study.py luthier ...` is the compatible
bootstrap; with the project environment active, `python -m
submediant.luthier_cli ...` uses the same entry point. Installation exposes
`luthier` through the project's console scripts.

`compare` and `list` are packaged commands. Existing modeling and study commands
are discoverable checkout-only adapters, including `family-body`, `model`,
`trio-dynamics` and `family-body-report`. They still require their documented
research dependencies and inputs. Availability in the inventory means the
command's code is available, not that recordings or fitted kernels are present.
The JSON inventory includes `availabilityReason` and explicitly leaves
`prerequisiteReadiness` unchecked. Legacy in-process calls reject cached research
modules from another checkout; use a fresh process when switching checkouts.

## Implement one bounded extension

1. Read LUT-01–09 and the relevant family requirements. Identify the owning
   physical/performance type and service. Record supported controls, observation
   assumptions, missing mechanisms and the evidence needed for acceptance.
2. Extend the owning Config via replacement hooks, calling `super().configure()`.
   Put options on the owning injectable and pass typed per-run requests separately.
   Use qualified pyiv bindings if two implementations of one role are required.
3. Implement numerical work in the injected service. Keep parsing, output paths
   and presentation at the command boundary. Reject unsupported inputs before
   opening corpus contents or running expensive work.
4. Add a lightweight CLICommand object under `submediant/luthier_commands`.
   Implement `get_name`, `get_description`, `add_args` and `run`; let execute own
   cleanup. Its module must not initialize solvers or read files on import.
   Do not add a new case to a central family dispatcher or generate service
   bindings from user-provided strings. Historical wrappers are migration aids,
   not the template for new scientific implementations.
5. Prove an injected replacement affects real execution and default behavior is
   unchanged. Test invalid inputs, distinct configurations and deterministic
   replay. Add scope-appropriate numerical, lifecycle and package tests before
   declaring a family capability supported.

For a concrete existing seam:

```python
from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig, LuthierComparison
from submediant.reference_energy_bands import ReferenceBandOptions

class StudyConfig(LuthierConfig):
    def get_reference_band_options(self):
        return ReferenceBandOptions(target_bands=16)

comparison = get_injector(StudyConfig()).inject(LuthierComparison)
# comparison.run(ComparisonRequest(...)) returns a report without publishing it.
```

`get_comparison_class`, `get_comparison_options`, and inherited analyzer hooks
are exercised by `tests/test_luthier_commands.py`. This is a report-only
comparison seam; changing its band count does not change a fitting objective.
Concrete implementation-file hashes are recorded, but they do not establish a
complete dependency closure for arbitrary external injected extensions.
The public CLI can be exercised programmatically with
`submediant.luthier_cli.main(arguments, config=StudyConfig())`.

Run `python3 scripts/instrument_study.py check`. For packaging changes, build a
wheel and exercise advertised installed commands outside the source checkout.
Do not use a successful help screen as proof that the underlying model works.

## Migration order

Migrate existing family adapters behind owning injected services before adding
new family logic to PhysicalModeler.run. Establish a portable detailed-bowed
candidate and general score renderer with frozen-trio parity. Extract shared
manifest validation separately; preserve historical artifact semantics. Keep
full-repository source archives distinct from dependency checks for resuming a
run. These are outstanding tasks, not guarantees supplied by command discovery.

See [the architectural boundaries](../architecture/luthier-extension-boundaries.md)
for the mandolin/piano/voice design checks. No new instrument is implemented here.
