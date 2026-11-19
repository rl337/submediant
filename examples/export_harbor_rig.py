"""Opt in to arrangement labels and generate reusable drum face groups."""
import argparse
import json
from pathlib import Path

from submediant.instruments import harbor_visual_rig


def drum_faces(sequence, rig):
    """Give single-asset drum channels a face showing all DSP nodes in sections."""
    assets = {(b,a["id"]):a for b,bundle in sequence["assets"].items() for a in bundle}
    faces = {}
    for group in rig["groups"]:
        if group["kind"] != "drum":
            continue
        for channel in group["channels"]:
            if len(channel["sources"]) != 1:
                continue
            source = channel["sources"][0]
            asset = assets[source["bundle"],source["asset"]]
            recipe = asset["recipe"]
            op_sets = [
                ("source","Exciter",{"sine","square","triangle","sawtooth","noise","input"}),
                ("shape","Shape",{"envelope","transport","tune"}),
                ("tone","Tone / FX",{"filter","lowpass","multiply","delay","gain","split3"}),
                ("output","Mix & other",set()),
            ]
            left = {n["id"]:n["op"] for n in recipe["nodes"]}
            sections = []
            for key,label,ops in op_sets:
                selected = [k for k,op in left.items() if not ops or op in ops]
                if selected:
                    sections.append({"id":key,"label":label,"nodeIds":selected})
                    for n in selected:
                        left.pop(n)
            output = recipe["output"]
            output_section = next(s["id"] for s in sections if output in s["nodeIds"])
            signature = json.dumps([sections,output],sort_keys=True)
            if signature not in faces:
                faces[signature] = {
                    "id":f"drum-engine-{len(faces)+1}","label":"Drum engine","sections":sections,
                    "ports":[{"id":"out","label":"Out","direction":"out","section":output_section,"node":output}],
                }
            channel["component"] = faces[signature]["id"]
    if faces:
        rig["components"] = list(faces.values())
    return rig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sequence", type=Path)
    parser.add_argument("rig", type=Path)
    args = parser.parse_args()
    sequence = json.loads(args.sequence.read_text(encoding="utf-8"))
    rig = drum_faces(sequence, harbor_visual_rig(sequence))
    args.rig.write_text(json.dumps(rig, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
