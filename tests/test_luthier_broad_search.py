import unittest
import tempfile
from pathlib import Path
import numpy as np
from pyiv import get_injector
from submediant.luthier_broad_search import BroadSearchConfig, BroadSearch, BroadSearchOptions
from submediant.bowed_source_response import SourceResponseModel, SourceResponse
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model


class BroadSearchTests(unittest.TestCase):
    def test_resume_rejects_mutated_result_or_dependency(self):
        from scripts.luthier_broad_study import save, seal, verified
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);save(out/'protocol.json',{'version':1})
            result=out/'cell.json';dependency=out/'drive.bin';dependency.write_bytes(b'original')
            save(result,{'loss':.1});seal(result,out,[dependency]);self.assertTrue(verified(result,out))
            for target,replacement in ((dependency,b'changed'),(result,b'{}'),(out/'protocol.json',b'{}')):
                original=target.read_bytes();target.write_bytes(replacement)
                with self.subTest(target=target.name), self.assertRaises(ValueError):verified(result,out)
                target.write_bytes(original)

    def test_quadrature_regions_preserve_integrated_response(self):
        for count in (4,16,64):
            values=np.vstack((np.ones((count,3))/count, np.ones((count,3))*2/count, np.ones((2,3))*1.5))
            np.testing.assert_allclose(BroadSearch.regional_sums(values), [[1,1,1],[2,2,2],[3,3,3]])
        with self.assertRaises(ValueError): BroadSearch.regional_sums(np.ones((5,3)))

    def test_inventory_and_injection(self):
        class Small(BroadSearchConfig):
            def get_broad_search_options(self): return BroadSearchOptions(sobol_power=4)
        service = get_injector(Small()).inject(BroadSearch)
        baseline = SourceResponseModel.from_contact(ContactState.initial(scratch_model('violin'), False, False).compile(), SourceResponse())
        rows = service.excitation(baseline)
        self.assertEqual(len(rows), 65)
        self.assertIs(rows[0], baseline)
        self.assertEqual([r.payload() for r in rows], [r.payload() for r in service.excitation(baseline)])
        self.assertEqual(len(service.geometries())*len(service.bodies()), 2025)
        for r in rows:
            for note in (0, 12, 24):
                position, width = r.contact(note)
                self.assertGreater(position-width/2, 0)
                self.assertLess(position+width/2, 1)

    def test_pitch_balance_and_selection(self):
        service = get_injector(BroadSearchConfig()).inject(BroadSearch)
        values = np.array([[[.1,.2],[.1,.2],[.5,.6]], [[.3,.4],[.3,.4],[.1,.2]]])
        np.testing.assert_allclose(service.score(values, [60,60,67]), [[.3,.4],[.2,.3]])
        choice = service.select(np.array([.2,.1,.3]), np.array([[0,0],[1,1],[2,0]]))
        self.assertEqual(choice['winner'], 1)
        for losses, pitches in ((values*[float('nan')], [60,60,67]), (values, []), (-values, [60,60,67])):
            with self.subTest(pitches=pitches), self.assertRaises(ValueError): service.score(losses, pitches)

if __name__ == '__main__': unittest.main()
