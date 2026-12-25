# Requirements

Durable product and technical constraints for agents and humans.

[Named project personas](../personas.md) describe the creative, audience, engineering, and research cast,
their goals, and how they relate to the acceptance stories under `stories/`.

## Project and engineering requirements

| File | Topic |
|------|-------|
| [`equipment-performance.md`](./equipment-performance.md) | Note-driven instruments, equipment routing, acoustic spaces and complete panels |
| [`recording-capture.md`](./recording-capture.md) | Direct microphone arrivals, signed polar patterns, stereo consoles and acoustic diagrams |
| [`performance-interpretation.md`](./performance-interpretation.md) | Instrument-relative Awkward/GOAT, mode ownership and explicit graph variants |
| [`luthier.md`](./luthier.md) | Unified modeling, performance preparation, metric migration and revalidation |
| [User story narratives](story-narratives.md) | Self-contained context, motivation and review for every story |
| [Executable stories](executable-stories.md) | Luthier2 persona tasks, controls, source links and CI enforcement |
| [`spectral-analysis.md`](./spectral-analysis.md) | Reference-percentile energy shares, legacy bands, attack/decay and reproducibility |
| [`studio-execution.md`](./studio-execution.md) | Typed data, reusable studios, capability checks and pyiv session lifetimes |
| [`wiggle-interop.md`](./wiggle-interop.md) | Initial Python audio and video interoperability scope |
| [`wiggle-modal-extension.md`](./wiggle-modal-extension.md) | Opt-in deterministic modal recipe engine and physical coefficient lowering |
| [`mallet-performance.md`](./mallet-performance.md) | Shared passage tags, strike-time interpretation and bounded mallet recipe compilation |
| [`fitted-mallet-bridge.md`](./fitted-mallet-bridge.md) | Frozen effective profiles, explicit approximation and numerical VM transfer |
| [`xylophone-equipment.md`](./xylophone-equipment.md) | Native fitted xylophone, bounded preparation, mixed performance and video |
| [`struck-bar-transfer.md`](./struck-bar-transfer.md) | Shared effective bar graphs and prospective marimba transfer experiments |
| [`physical-modeler.md`](./physical-modeler.md) | Unified candidates, optional corpora, snapshot overrides and auditable modeling |
| [`auto-modeler.md`](./auto-modeler.md) | JSON physical hypotheses, bounded calibration and portable sonic models |
| [`plucked-string-probe.md`](./plucked-string-probe.md) | Experimental ukulele string initial conditions and bounded graph auditions |
| [`ukulele-equipment.md`](./ukulele-equipment.md) | Native fretted ukulele, strums, release tails and authored body response |
| [`procedural-audio.md`](./procedural-audio.md) | Reusable event/chip synthesis and private production ownership |
| [`requirements-style.md`](./requirements-style.md) | How to write normative requirements |
| [`production-projects.md`](./production-projects.md) | Typed source projects, reviewed snapshots, generated cards and inter-project artifact handoffs |
| [`production-cards.md`](./production-cards.md) | Permanent production pages, reproducible audio examples, plots and video-credit QR assets |
| [`documentation-urls.md`](./documentation-urls.md) | Canonical documentation URLs and preserved citation/API anchors |
| [`validation-and-ci.md`](./validation-and-ci.md) | `run_checks`, PR CI, `build/` |
| [`music-workspaces.md`](./music-workspaces.md) | Ignored musical projects and deliberately tracked original fixtures |
| [`local-env.md`](./local-env.md) | `.env/` secrets and local data |
| [`engineering-practice.md`](./engineering-practice.md) | Work → Right → Practice (`ub-mode`) |

## Conventions

- One topic per file when possible.
- Prefer **must** / **should** language; assign stable IDs.
- Link architecture notes in `../architecture/` when a requirement implies structure.
- Follow `.cursor/skills/write-requirements/SKILL.md`.


- [Durable production packages](production-packages.md): capture retention, saved mix revisions, named buses and master-input measurements.

- [Post-mix mastering station](mastering-station.md): EQ, linked dynamics, qualified peak safety, delivery and listening comparisons.
