# Shared skin release qualification

Submediant consumes published `unchartable[pillow]==0.4.0` through all four visual
extras, preserving the Python 3.11+ dependency marker. The published wheel has
passed the [consumer qualification](architecture/unchartable-adoption.md#published-wheel-qualification);
temporary Git pins and the publication hold are removed.

The external-archive test uses studio-digital and studio-analogue
(`desktop-instruments-v1`) and preserves numeric values and exact text.
`Config.get_skin_pack()` selects a pack; browser runtime assets, when used,
must come from `browser_loader_root()` in the same installed distribution.
Invalid packs fail with their original cause.

Applications own data, commands, clocks, DSP, persistence and topology.
Programmatic state updates remain silent; user proposals carry stable IDs and
semantic values. Equipment now uses shared rendering and packaged appearances;
its measurements and layout policy stay local. Keep production integration checks.
DOM checks do not certify real-browser visual fidelity.

## Project-owned skin sources

Use `SkinRegistry(search_urls=[Path('skins').resolve().as_uri(), 'https://assets.example.org/skins/'])`
from a Config provider. Inject the selected pack with `get_skin_pack()` and use
`skin_pack_palette(pack)` from `get_widget_skin()` for matching chart colours.
Local sources and published catalogues can own independent skin IDs; `builtin:ID`
bypasses overrides. Required missing variants and invalid resources fail.
Custom state paint follows each symbol's declared state group.

For subsequent upgrades, qualify one immutable upstream candidate, then install
and test the exact published wheel before changing the pin. Refresh any vendored
browser resources from that wheel. The shared contract and remaining upstream enhancements are
tracked in [Unchartable #17](https://github.com/rl337/unchartable/issues/17).
