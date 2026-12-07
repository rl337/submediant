# Shared skin release qualification

Unchartable owns the [normative host contract](https://github.com/rl337/unchartable/blob/a5075cf3bdbfb964f7e375be703bdd21d5d2b613/docs/requirements/skin-host-contract.md).
This branch consumes one immutable candidate; the final PyPI version must replace
its Git requirements only after the tested distribution is published.

Complete packs: studio-digital and studio-analogue, desktop-instruments-v1.
Use Config.get_skin_pack() with load_skin_pack() for directories/ZIPs. Browser
runtime assets come from browser_loader_root() in the same installed wheel.
Invalid configured packs fail with their original cause. Applications own data,
commands, clocks, DSP, persistence and topology. Programmatic state updates are
silent; user proposals include stable IDs and semantic values.

The complete-pack test renders an external archive with both appearances and
checks that values/text remain unchanged. Retain the project's existing integration
checks and legacy painters until actual scene/equipment migration passes. The
full widget coverage table and remaining acceptance live upstream; neither a
catalogue nor this test certifies the full application migration.

Before merge: install the exact published wheel, rerun this test and the existing
project checks, replace all temporary pins with one exact PyPI version, and
refresh any vendored browser resources from that wheel.

Qualified candidate: `a5075cf3bdbfb964f7e375be703bdd21d5d2b613` (package version `0.4.0`, built from source for qualification).
See [the adoption results](architecture/unchartable-adoption.md#qualification-results)
for verified fixes, test results and remaining migration limitations.

## Project-owned skin sources

Use `SkinRegistry(search_urls=[Path('skins').resolve().as_uri(), 'https://assets.example.org/skins/'])` from a Config provider. Inject the selected pack with `get_skin_pack()` and use `skin_pack_palette(pack)` from `get_widget_skin()` for matching chart colours. Local sources and published catalogues may own arbitrary independent skin IDs. Bundled IDs remain available; `builtin:ID` bypasses overrides. Never hard-code a private list of Unchartable pack IDs. See upstream `docs/guides/skin-discovery.md` for the catalogue and precedence contract.
