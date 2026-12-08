"""Bake Submediant appearances as portable complete Unchartable 0.4.0 packs.

Run with the skins extra, giving a NEW output directory. Baking is an authoring
operation; consumers load only SVG/JSON/PNG and never execute these painters.
"""
from pathlib import Path
import argparse
import json
import math
import xml.etree.ElementTree as ET
from unchartable import SkinPackConfig, load_skin_pack
from unchartable.skin_pack.full_bake import bake_desktop_skin_pack
from submediant.skin_model import resolve_skin
from submediant.skin_packs import equipment_skin_source
import shutil

SKINS=('atomcore','led-city','guitar','amp','mixer','drum-machine','bass','navy','diagnostic')
NS = 'http://www.w3.org/2000/svg'


def artwork(skin):
    """Authored instrument geometry; values are supplied by the host; Unchartable positions pointers."""
    p = skin.excerpt
    digital = skin.id in ('led-city', 'drum-machine', 'diagnostic')
    face = '#e8d8af' if skin.id in ('atomcore', 'guitar') else p.panel
    gauge_ink = '#514226' if skin.id in ('atomcore','guitar') else p.ink
    knob = f'<circle cx="50" cy="50" r="43" fill="{p.panel}" stroke="{p.edge}" stroke-width="3"/>'
    if skin.id != 'diagnostic':
        for i in range(28 if not digital else 12):
            a = math.tau*i/(28 if not digital else 12)
            x,y = 50+37*math.cos(a),50+37*math.sin(a)
            knob += f'<circle cx="{x:.3f}" cy="{y:.3f}" r="1.5" fill="{p.ink}"/>'
    knob += f'<circle cx="50" cy="50" r="29" fill="{p.background}" stroke="{p.edge}"/>'
    gauge = f'<rect x="2" y="2" width="96" height="96" rx="{2 if digital else 10}" fill="{face}" stroke="{p.edge}" stroke-width="3"/>'
    # Match NumericWidget defaults (start_angle=-135, sweep=270): north-based
    # ticks so mid-scale aligns with the authored up-pointing gauge_pointer.
    for i in range(11):
        a=math.radians(-135+i*27)
        x,y=50+40*math.sin(a),50-40*math.cos(a)
        gauge += f'<circle cx="{x:.3f}" cy="{y:.3f}" r="1.5" fill="{gauge_ink}"/>'
    pointer = f'<path d="M48 53 L50 15 L52 53 Z" fill="{p.source_colors[0]}" stroke="{p.ink}"/>'
    lamp = f'<rect x="15" y="15" width="70" height="70" rx="{7 if digital else 32}" fill="{p.source_colors[0]}" stroke="{p.edge}" stroke-width="3"/>'
    return dict(knob=(knob,100,100), gauge=(gauge,100,100), dial_pointer=(pointer,100,100),
        gauge_pointer=(f'<path d="M48 53 L50 15 L52 53 Z" fill="{gauge_ink}" stroke="{gauge_ink}"/>' if skin.id in ('atomcore','guitar') else pointer,100,100), lamp=(lamp,100,100),
        segment=(f'<rect x="0" y="0" width="120" height="32" rx="{0 if digital else 3}" fill="{p.source_colors[0]}"/>',120,32),
        slider_thumb=(f'<rect x="1" y="1" width="118" height="30" rx="3" fill="{p.edge}" stroke="{p.background}"/><path d="M8 16 H112" stroke="{p.ink}"/>',120,32),
        readout=(f'<rect x="1" y="1" width="118" height="30" rx="3" fill="{p.background}" stroke="{p.edge}"/>',120,32),
        trigger_pad=(f'<rect x="2" y="2" width="116" height="28" rx="7" fill="{p.source_colors[0]}" stroke="{p.edge}" stroke-width="2"/>',120,32))


def bake(destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError('Bake destination must not exist')
    destination.mkdir(parents=True)
    catalogue = dict(schema='svg-skin-catalog/v1', skins=[])
    for name in SKINS:
        skin=resolve_skin(name);p=skin.excerpt;root=destination/name
        bake_desktop_skin_pack(SkinPackConfig(name,p.panel,p.ink,p.source_colors[0],
            selected=p.source_colors[1],edge_idle=p.edge,edge_live=p.source_colors[0],
            title_fill=p.background,baker='submediant-equipment-v1'),root,
            style='digital' if name in ('led-city','diagnostic','drum-machine') else 'analogue')
        m=json.loads((root/'manifest.json').read_text())
        m['palette']=dict(canvas=p.background,text=p.ink,grid=p.edge,
            series=list(skin.full_song.source_colors)+[skin.full_song.output])
        # Canonical raster artwork survives retirement of the procedural painters.
        shutil.copyfile(equipment_skin_source()/name/'panel.png',root/'panel.png')
        m['resources']={'panel':dict(href='panel.png',type='image/png',width=640,height=400)}
        # Explicit states shared by meters and pads; missingness never looks idle.
        m['states']['instrument'].update({
            'low':dict(fill='#55dc70',stroke='#55dc70'),
            'mid':dict(fill='#f5c94b',stroke='#f5c94b'),
            'high':dict(fill='#f45d42',stroke='#f45d42'),
            'unavailable':dict(fill='#b66de0',stroke=p.ink),
            'inactive':dict(fill=p.background,stroke=p.edge)})
        tree=ET.parse(root/'skin-defs.svg')
        index={node.get('id'):node for node in tree.iter() if node.get('id')}
        for key,(markup,w,h) in artwork(skin).items():
            entry=m['families']['instrument'][key]
            symbol=index[entry['symbol']]
            for child in list(symbol):symbol.remove(child)
            symbol.set('viewBox',f'0 0 {w} {h}')
            for child in ET.fromstring(f'<svg xmlns="{NS}">{markup}</svg>'):symbol.append(child)
            entry['intrinsic']=dict(width=w,height=h)
        ET.register_namespace('',NS)
        tree.write(root/'skin-defs.svg',encoding='unicode')
        (root/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        (root/'README.md').write_text(f'# {skin.name}\n\n{skin.subtitle}\n\nComplete desktop-instruments-v1 resource pack. The panel PNG is authored\nfrom the original Submediant material painter; use PackImage("panel", "stretch").\nControls are declarative SVG; values, measurement thresholds and commands\nremain host-owned. This pack does not certify legacy whole-board pixel parity.\n')
        load_skin_pack(root)
        catalogue['skins'].append(dict(id=name,href=name,profile='desktop-instruments-v1'))
    (destination/'skins.json').write_text(json.dumps(catalogue,indent=2)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    bake(parser.parse_args().destination)
