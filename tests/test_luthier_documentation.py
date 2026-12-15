"""Static declaration inventory reports limits without executing model source."""
import json
from pathlib import Path
import tempfile
import unittest
from scripts.luthier_documentation import generate


class LuthierDocumentationTests(unittest.TestCase):
    def test_inventory_is_static_deterministic_and_exposes_missing_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'src/submediant';source.mkdir(parents=True)
            (source/'__main__.py').write_text('raise RuntimeError("launcher executed")')
            (source/'model.py').write_text('''raise RuntimeError("module executed")
class Undocumented:
    value: float = expensive_default()
class Explained:
    """An authored explanation, independent of generated dataclass signatures."""
    def get_renderer_class(self):
        raise RuntimeError("hook executed")
''')
            report=generate(root)
            self.assertEqual((report['modules'],report['publicClasses'],report['authoredClassDocstrings']),(1,2,1))
            self.assertEqual(report['classDocstringsWithExamples'],0)
            classes=report['inventory'][0]['classes']
            self.assertEqual(classes[0]['fields'][0]['default'],'expensive_default()')
            self.assertEqual(classes[1]['hooks'],['get_renderer_class'])
            out=root/'build/docs/luthier';before={p.name:p.read_bytes() for p in out.iterdir()}
            self.assertEqual(generate(root),report)
            self.assertEqual(before,{p.name:p.read_bytes() for p in out.iterdir()})
            self.assertEqual(json.loads((out/'coverage.json').read_text()),report)
            self.assertFalse((root/'docs').exists())


if __name__=='__main__':unittest.main()
