"""Generate original, sample-free conformance fixtures for Zigzag Fill and Marimba Steps."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from submediant import SongData, Studio, replay
from submediant.wiggle_vm import normalize_recipe
from submediant.wire_format import canonical_hash

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"


def wiggle_fixture():
    seed = json.loads((ROOT / "examples/tabletop.sequence.json").read_text())
    prior = seed["assets"]
    seed.pop("expectedWavSha256")
    seed.update(title="Zigzag Fill (original routing fixture)", frames=96000, outputFrames=96000)
    seed["assets"] = {"music": [], "kit": []}
    seed["events"] = []

    def add(bundle, name, nodes, output, frames, bus):
        recipe = normalize_recipe(dict(version=1, engine="wiggle-vm-v1", kind="sound",
                                       nodes=nodes, output=output))
        asset = dict(id=name, kind="Wiggle", schemaVersion=2, rendererVersion="wiggle-vm-v1",
                     recipe=recipe, recipeHash=canonical_hash(recipe))
        asset["manifestHash"] = canonical_hash(asset)
        seed["assets"][bundle].append(asset)
        for frame in frames:
            seed["events"].append(dict(bus=bus, bundle=bundle, rootId=name, offsetFrames=frame,
                                       trimStartFrames=0, trimEndFrames=None, gain=0.65, gainMode="ratio"))

    # Reuse authored test timbres, not the timing or pitches of any catalog piece.
    kit = ("deep-hull-kick", "parade-snare", "kit-high-tom", "kit-low-tom",
           "kit-hat-closed", "kit-hat-open", "kit-crash")
    for i, name in enumerate(kit):
        patch = deepcopy(prior["rhythm"][i % 3]["recipe"])
        add("kit", name, patch["nodes"], patch["output"], (i * 2900, 48000 + i * 4000), "drums")

    for i, hz in enumerate((293.665, 466.164, 349.228, 415.305, 261.626)):
        def osc(id_, op, ratio, gain):
            return dict(id=id_, op=op, params=dict(durationMs=220, amplitudeMilli=gain,
                        frequencyMilliHz=round(hz * ratio * 1000), phase=0), inputs={})
        nodes = [osc("n1s", "triangle", 1, 220), osc("n1q", "sawtooth", 2, 62),
                 dict(id="n1f", op="lowpass", params=dict(alphaMilli=180), inputs={"in":"n1q"}),
                 dict(id="n1m", op="mix", params=dict(weights={"main":1000,"color":1000}),
                      inputs={"main":"n1s","color":"n1f"}),
                 dict(id="n1e", op="envelope", params=dict(attackMs=32, releaseMs=72), inputs={"in":"n1m"})]
        add("music", f"harmony-phrase-zigzag-{i}", nodes, "n1e", (8750 * i + 3000,), "music")
    seed["events"].sort(key=lambda row: row["offsetFrames"])
    seed["expectedWavSha256"] = "0" * 64
    draft = Studio().session(SongData.from_dict(seed))
    seed["expectedWavSha256"] = sha256(draft.renderer.render_candidate(draft.song)).hexdigest()
    assert sha256(replay(seed)).hexdigest() == seed["expectedWavSha256"]
    return seed


def marimba_fixture():
    # Purpose-written pitch sets; asymmetric movement makes voice collisions detectable.
    bars = ([49,56,61,64,68], [50,57,62,65,70], [46,53,58,61,66], [51,58,63,66,71],
            [47,54,59,62,67], [52,59,64,67,70], [48,55,60,63,68], [53,60,65,68,71],
            [50,56,62,66,69], [47,55,59,64,67], [51,59,63,67,70], [46,54,58,62,65],
            [52,60,64,68,71], [49,57,61,65,69], [53,61,65,69,72], [48,56,60,64,67])
    return {"title": "Marimba Steps (original transfer study)", "bars": bars,
            "provenance": "Authored diagnostic pitch sets; no imported score or recording"}


if __name__ == "__main__":
    for name, fixture in (("zigzag-fill.sequence.json", wiggle_fixture()),
                          ("marimba-authored-bars.json", marimba_fixture())):
        (FIXTURES / name).write_text(json.dumps(fixture, indent=2) + "\n", encoding="utf-8")
