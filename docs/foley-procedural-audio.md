# Foley / Procedural Audio Capabilities for Submediant

## Motivation

Recent discussions highlight the advantages of **procedural audio** for Foley and sound effects over traditional sample libraries, especially for AI-driven or parametric media tools like Submediant.

Key problems with fixed SFX libraries:
- Repetition (same WAV played dozens of times becomes fatiguing)
- Poor controllability (hard to adjust intensity, material, speed, or duration to match exact visuals/physics)
- Large memory footprint for high variation
- Difficult perfect sync with generated animation or video frames

Procedural approaches treat sound as a *process* (physics-based or modular synthesis models) rather than data. They enable infinite non-repeating variations, live parameter control, tiny storage, and better alignment with signal-flow / graph-based composition (which Submediant already focuses on).

This is particularly relevant for Submediant's goal of building virtual instruments, composing with reusable audio graphs, and rendering music + video that shows the signal flow — extending that philosophy to realistic everyday / impact / environmental sounds (Foley).

## Key Sources & References

### Primary Thread (Dec 10, 2026)
- **@BeyondTheBoxCN** (quoted post): Detailed breakdown of **GameSynth** (Tsugi Studio) demonstrating modular node synthesis + particle audio models.
  - Video demo: tornado wind (modular) + wall collapse (particles driving debris impacts).
  - Emphasis on controllability vs. generative AI audio (e.g., adjust wind pitch by 20%, stretch impact timing to match animation frames, batch-generate consistent variants via seed).
  - Link: https://x.com/BeyondTheBoxCN/status/2130927998660468983
  - Official site: https://tsugi-studio.com/web/en/products-gamesynth.html

- **@tmutoo** (main post quoting the above):
  - Recommends *Designing Sound* by Andy Farnell (MIT Press, 2010). Book covers physical modeling of everyday sounds (wind, water, impacts, rolling cans, etc.) using **Pure Data** (node-based visual programming).
  - Notes that the classic game *Spore* shipped with a Pure Data runtime as its acoustic engine.
  - Link: https://x.com/tmutoo/status/2131143536284406220
  - Book: https://mitpress.ublish.com/book/designing-sound (or search Andy Farnell Designing Sound)

### Related Recent Posts & Tools
- **Tsugi / GameSynth** posts emphasizing Foley and unlimited variations without field recording:
  - Multiple demos and sale announcements from @tsugistudio (e.g., catapult, spaceship, steampunk mechanisms, general SFX generation).
  - Has API for control from other tools (Unity, Reaper, Blender, etc.), specialized models (Impact, Whoosh, Particles, Footsteps, Weather), modular patcher (~130 modules).

- **FoleyKit** (Rust CLI + MCP server for AI agents):
  - Offline procedural synthesis from JSON specs + seeds (presets for footsteps, impacts, whooshes, rain, door creaks, UI, etc.).
  - Deterministic (same seed = same output), fast, low-token, designed for agent workflows. Outputs 16-bit WAV.
  - Mentioned in: https://x.com/cutetoxicguy/status/2129425605263269889 and related lists.
  - GitHub: search "FoleyKit CreatorOps" or related links from posts.

- **Comprehensive game audio resource list** (including procedural options):
  - Post by @vizca75: https://x.com/vizca75/status/2130382176906785043
  - Includes FoleyKit, plinkfx (CC0 procedural SFX as code, JSON layers, WAV/OGG export, agent skill), other GitHub repos, libraries, and notes on combining recorded + procedural + spatial audio.

- Other relevant open tools:
  - plinkfx: https://github.com/maximilianfeix/plinkfx (sounds as small JSON, procedural render)
  - Pure Data itself (open-source, embeddable, large community of physical models)
  - Various smaller procedural SFX libraries (usfx, pfxr/bfxr descendants, etc.)

## Potential Integration Directions for Submediant

1. **Native procedural models** inspired by Designing Sound / Pure Data physical modeling (noise + filters + envelopes + particle/granular for debris, etc.) as reusable graph nodes.
2. **Parameter-driven Foley** — extract or accept parameters from visual/animation analysis (intensity, material, speed, density) to drive models, aligning with Submediant's signal-flow visualization.
3. **Hybrid approach**: procedural for high-frequency interactive/repetitive sounds (footsteps, impacts, weather, whooshes); sample or generative for unique emotional moments.
4. **Agent/MCP-friendly** interfaces (similar to FoleyKit) so AI agents can specify and render Foley within the composition pipeline.
5. **Export / runtime** options for the generated audio graphs.

## Next Steps
- Review GameSynth models and Designing Sound examples for which categories map best to Submediant's current graph system.
- Prototype a simple modular Foley node (e.g., impact or wind) using existing Python audio graph capabilities.
- Evaluate embedding or interfacing with Pure Data / open procedural libraries vs. pure Python implementation.

Related discussions welcome — especially any existing Submediant graph patterns that could be extended for this.
