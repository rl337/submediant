"""Discoverable equipment appearances; import only with the skins extra installed.

This module never participates in audio model construction. Packs are ordinary
Unchartable resources and remain usable without Submediant after export.
"""
from importlib.resources import files
from pathlib import Path
import json
from unchartable import ChartConfig, SkinRegistry, export_skin_pack, export_skin_library, skin_pack_palette


def equipment_skin_source():
    """Installed catalogue directory (normal unpacked Python wheel install)."""
    return Path(str(files('submediant').joinpath('data', 'skins')))


def equipment_skin_registry(search_urls=()):
    """Host overrides, then Submediant packs, then Unchartable bundled packs."""
    if isinstance(search_urls, (str, Path)):
        raise ValueError('search_urls must be a sequence')
    return SkinRegistry((*search_urls, equipment_skin_source().as_uri()))


class EquipmentPackChartConfig(ChartConfig):
    """Opt-in SVG chart/widget configuration for discovered equipment packs.

    Override get_skin_id() and get_skin_search_urls(); combine with
    PillowChartConfig for PNG or ReportChartConfig for report composition.
    """
    def get_skin_id(self):
        return 'atomcore'

    def get_skin_search_urls(self):
        return ()

    def get_skin_registry(self):
        return equipment_skin_registry(self.get_skin_search_urls())

    def get_skin_pack(self):
        return self.get_skin_registry().load(self.get_skin_id())

    def get_widget_skin(self):
        return skin_pack_palette(self.get_skin_pack())


def export_equipment_skin_library(destination):
    """Export a standalone browser/Python library with both owners' catalogues.

    The upstream exporter refuses existing destinations. This adds project
    resources to its auto-discovered skins/ catalogue, retaining fonts/runtime.
    """
    root = export_skin_library(destination)
    catalogue = root / 'skins' / 'skins.json'
    data = json.loads(catalogue.read_text())
    own = json.loads((equipment_skin_source() / 'skins.json').read_text())
    existing = {entry['id'] for entry in data['skins']}
    registry = equipment_skin_registry()
    for entry in own['skins']:
        if entry['id'] in existing:
            raise ValueError('Equipment skin ID collides with upstream: ' + entry['id'])
        export_skin_pack(registry.load(entry['id']), root / 'skins' / entry['href'])
        data['skins'].append(entry)
    catalogue.write_text(json.dumps(data, indent=2) + '\n')
    return root


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, help='New standalone library directory')
    args = parser.parse_args()
    if args.export:
        print(export_equipment_skin_library(args.export))
    else:
        for skin in equipment_skin_registry().discover():
            print(skin.id, skin.source)


if __name__ == '__main__':
    main()
