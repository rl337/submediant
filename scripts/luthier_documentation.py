"""Inventory API declarations and run the canonical Sphinx documentation gate.

Outputs live under build/docs/luthier. AST inventory never imports scientific
modules or evaluates defaults. Install the docs extra before building the site.
"""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def inventory(root=ROOT):
    """Return explicit classes, bases, annotated fields and owning get_* hooks.

    This is a declaration inventory, not resolved inheritance, constructor
    validation, implementation discovery or proof of physical capabilities.
    """
    records=[]
    for path in sorted((root/'src/submediant').rglob('*.py')):
        if path.name=='__main__.py':continue
        tree=ast.parse(path.read_text())
        name='.'.join(path.relative_to(root/'src').with_suffix('').parts)
        if name.endswith('.__init__'):name=name[:-9]
        classes=[]
        for node in tree.body:
            if not isinstance(node,ast.ClassDef) or node.name.startswith('_'):continue
            doc=ast.get_docstring(node) or ''
            classes.append(dict(name=node.name,bases=[ast.unparse(b) for b in node.bases],documented=bool(doc),examples='>>>' in doc,
                fields=[dict(name=f.target.id,annotation=ast.unparse(f.annotation),default=ast.unparse(f.value) if f.value is not None else None) for f in node.body if isinstance(f,ast.AnnAssign) and isinstance(f.target,ast.Name) and not f.target.id.startswith('_')],
                hooks=[f.name for f in node.body if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)) and f.name.startswith('get_')]))
        records.append(dict(module=name,path=str(path.relative_to(root)),classes=classes))
    return records


def generate(root=ROOT):
    """Write deterministic declared-field/hook coverage without source-tree output."""
    records=inventory(root);out=root/'build/docs/luthier';out.mkdir(parents=True,exist_ok=True)
    classes=[(r['module'],c) for r in records for c in r['classes']]
    report=dict(modules=len(records),excludedModules={'submediant.__main__':'Executable launcher; import starts argument parsing.'},
        publicClasses=len(classes),authoredClassDocstrings=sum(c['documented'] for _,c in classes),classDocstringsWithExamples=sum(c['examples'] for _,c in classes),inventory=records)
    (out/'coverage.json').write_text(json.dumps(report,indent=2)+'\n')
    lines=['This static inventory reads source declarations without importing modules or','constructing models. It lists explicit class bases, local annotated fields and','owning ``get_*`` hooks. Inherited fields, dynamic defaults, resolved DI choices','and dependent validation require the owning API documentation or pydoc. Generated','signatures and field listings do not count as authored explanations.','',
        f"{len(records)} modules; {len(classes)} public classes; {report['authoredClassDocstrings']} authored class docstrings; {report['classDocstringsWithExamples']} class docstrings with executable examples.",'',
        'The :doc:`api` page retains authoritative published targets; see',':doc:`luthier-api` for native comparison objects. For any declaration below,', '``python -m pydoc fully.qualified.Class`` shows its current source documentation.','']
    for record in records:
        if not record['classes']:continue
        name=record['module'];lines += [name,'-'*len(name),'']
        for cls in record['classes']:
            full=name+'.'+cls['name'];lines += [f'.. rubric:: {full}','',f"Bases: ``{', '.join(cls['bases']) or 'object'}``.",'',f"Authored class explanation: {'yes' if cls['documented'] else 'missing'}. Executable class example: {'yes' if cls['examples'] else 'missing'}.",'']
            if cls['hooks']:lines += ['Owning hooks: '+', '.join('``'+h+'()``' for h in cls['hooks'])+'.','']
            for field in cls['fields']:
                lines += [f"* ``{field['name']}``: ``{field['annotation']}``.",'','  Source-declared default::','']
                lines += ['      '+line for line in (field['default'] if field['default'] is not None else 'required; no default declared').splitlines()];lines.append('')
    (out/'inventory.rst').write_text('\n'.join(lines)+'\n')
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('inventory','check','build','doctest'),help='Static coverage inventory, or canonical site build and executable-example verification; build/doctest include the complete check')
    args=parser.parse_args(argv)
    if args.action=='inventory':
        report=generate();print(json.dumps({k:v for k,v in report.items() if k!='inventory'},indent=2));return 0
    subprocess.run([sys.executable,str(ROOT/'scripts/check_documentation.py')],cwd=ROOT,check=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
