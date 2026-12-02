"""Safe descriptive graph snapshots preserve ports/settings but contain no factories."""
import json
import unittest
from pathlib import Path
from submediant import EquipmentStudioDefinition
from submediant.observation_snapshots import component_dict,component_from,ObservationEquipment,graph_document,graph_from
from submediant.component_model import identity


class ObservationSnapshotTests(unittest.TestCase):
    def test_real_components_roundtrip_without_equipment_instantiation(self):
        root=Path(__file__).resolve().parents[1];studio=EquipmentStudioDefinition.load(root/'studios/padded-booth-guitar.equipment.json')
        for d in studio.devices:
            with self.subTest(device=d.id):
                c=d.component;copy=component_from(json.loads(json.dumps(component_dict(c))))
                # Layout-only arrangements deliberately stay outside retained topology.
                self.assertEqual(tuple((p,n.ports,n.connections) for p,n in c.walk()),tuple((p,n.ports,n.connections) for p,n in copy.walk()))
                self.assertEqual(c.panel,copy.panel)
        data=graph_document(tuple(ObservationEquipment(d.component) for d in studio.devices))
        self.assertEqual(len(graph_from(data)),len(studio.devices))
        data['factory']='os.system'
        with self.assertRaises(ValueError):graph_from(data)
