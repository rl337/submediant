"""Source-project commands; no Git, producer execution or deployment automation."""
import argparse
import json
from pathlib import Path
import sys
from pyiv import get_injector
from .production_handoff import ArtifactClock,CoordinateFrame
from .production_project_model import ProjectWorkspace
from .production_project import ProductionProjectConfig,ProductionProjectService,read_json
from .production_project_cards import ProductionProjectCards


def main(argv=None,config_type=ProductionProjectConfig):
    parser=argparse.ArgumentParser(prog='submediant projects',description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd(),help='Explicit Submediant checkout root')
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('list',help='List registered public/private projects, including malformed records')
    p=sub.add_parser('init',help='Create a private source scaffold by default')
    p.add_argument('id');p.add_argument('--title',required=True);p.add_argument('--author',required=True);p.add_argument('--kind',choices=('song','album','foley','study'),default='song');p.add_argument('--visibility',choices=('private','public'),default='private')
    p=sub.add_parser('adopt',help='Register selected existing sources in place; do not move files')
    p.add_argument('project',type=Path);p.add_argument('--id',required=True);p.add_argument('--title',required=True);p.add_argument('--author',required=True);p.add_argument('--kind',choices=('song','album','foley','study'),required=True);p.add_argument('--edition',required=True);p.add_argument('--file',action='append',required=True);p.add_argument('--role-path',action='append',default=[],help='Explicit role=relative-path mapping');p.add_argument('--license',default='unknown')
    for name,help in [('show','Show the typed project declaration'),('validate','Verify sources, artifact editions and receipts'),('plan','Preview a non-destructive public/private snapshot'),('transfer','Apply a reviewed snapshot plan; source stays intact'),('recover','Discard an unchanged incomplete owned snapshot'),('track','Pin a working source file; invalidate publication review'),('artifact','Record an immutable output edition and its inputs'),('card','Prepare a private/public card without executing producers')]:
        p=sub.add_parser(name,help=help);p.add_argument('project',type=Path)
        if name=='validate':p.add_argument('--for-public',action='store_true')
        if name in ('plan','transfer'):
            p.add_argument('--to',choices=('public','private'),required=True)
            if name=='transfer':p.add_argument('--expect-digest',required=True)
        if name=='recover':p.add_argument('--discard',action='store_true',required=True)
        if name=='track':p.add_argument('file');p.add_argument('--role',required=True);p.add_argument('--license',required=True)
        if name=='artifact':
            p.add_argument('id');p.add_argument('file');p.add_argument('--edition',required=True);p.add_argument('--role',required=True);p.add_argument('--format',required=True);p.add_argument('--parent',action='append',default=[],help='Pinned producer/project/edition/artifact identity from known receipts');p.add_argument('--clock',type=Path);p.add_argument('--space',type=Path);p.add_argument('--storage',choices=('project','build'),default='project');p.add_argument('--coverage-policy',choices=('full','overlap'),default='full')
        if name=='card':
            p.add_argument('--output',type=Path,required=True);p.add_argument('--assets-root',type=Path);p.add_argument('--strict',action='store_true');p.add_argument('--for-public',action='store_true')
    h=sub.add_parser('handoff',help='Export, verify, consume, or adapt immutable artifact handoffs').add_subparsers(dest='action',required=True)
    p=h.add_parser('export');p.add_argument('project',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--artifact',action='append')
    for action in ('verify','consume'):
        p=h.add_parser(action)
        if action=='consume':p.add_argument('project',type=Path);p.add_argument('--expect-digest',required=True)
        p.add_argument('--handoff',type=Path,required=True);p.add_argument('--producer-root',type=Path,required=True);p.add_argument('--producer-build-root',type=Path)
    p=h.add_parser('adapt-waxworks',help='Describe accepted scene exports explicitly as adapter-produced records')
    p.add_argument('--producer-root',type=Path,required=True);p.add_argument('--project-id',required=True);p.add_argument('--edition',required=True)
    for name in ('camera','layout','contacts'):p.add_argument('--'+name,required=True)
    p.add_argument('--score-handoff',type=Path,required=True);p.add_argument('--score-root',type=Path,required=True);p.add_argument('--score-build-root',type=Path);p.add_argument('--picture-rate',type=int,nargs=2,default=(24,1),metavar=('NUM','DEN'));p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    class CLIConfig(config_type):
        def get_workspace(self):return ProjectWorkspace(args.root)
    try:
        injector=get_injector(CLIConfig())
        manager=injector.inject(ProductionProjectService)
        if args.command=='list':result=manager.discover()
        elif args.command=='init':result=manager.initialize(args.id,args.title,args.author,args.kind,args.visibility)
        elif args.command=='adopt':
            paths=[]
            for item in args.role_path:
                if '=' not in item:raise ValueError('Role paths need role=relative-path')
                paths.append(tuple(item.split('=',1)))
            result=manager.adopt(args.project,args.id,args.title,args.author,args.kind,args.edition,args.file,paths,args.license)
        elif args.command=='show':result=manager.load(args.project)[2].to_dict()
        elif args.command=='validate':
            result=manager.validate(args.project,args.for_public);print(json.dumps(result,indent=2));return 0 if result['valid'] else 1
        elif args.command=='track':result=manager.track(args.project,args.file,args.role,args.license)
        elif args.command=='artifact':
            root,_,project=manager.load(args.project);nodes,_=manager._graphs(root,project);parents=[]
            for key in args.parent:
                matches=[a.key for a in nodes.values() if '/'.join(a.key.identity)==key]
                if len(matches)!=1:raise ValueError('Unknown/ambiguous pinned input: '+key)
                parents.append(matches[0])
            result=manager.record_artifact(args.project,args.file,args.id,args.edition,args.role,args.format,tuple(parents),ArtifactClock.from_dict(read_json(args.clock)) if args.clock else None,CoordinateFrame.from_dict(read_json(args.space)) if args.space else None,args.storage,args.coverage_policy)
        elif args.command=='plan':
            result=manager.plan_transfer(args.project,args.to);print(json.dumps(result,indent=2));return 0 if result['can_transfer'] else 1
        elif args.command=='transfer':result=manager.apply_transfer(args.project,args.to,args.expect_digest)
        elif args.command=='recover':result=manager.recover(args.project)
        elif args.command=='card':result=injector.inject(ProductionProjectCards).prepare(args.project,args.output,args.assets_root,args.strict,args.for_public)
        elif args.action=='export':result=manager.export_handoff(args.project,args.output,args.artifact)
        elif args.action=='verify':result=manager.verify_handoff(args.handoff,args.producer_root,args.producer_build_root)
        elif args.action=='consume':result=manager.consume_handoff(args.project,args.handoff,args.producer_root,args.expect_digest,args.producer_build_root)
        else:
            from .production_waxworks_adapter import adapt_waxworks
            result=adapt_waxworks(manager,args.producer_root,args.project_id,args.edition,args.camera,args.layout,args.contacts,args.score_handoff,args.score_root,args.output,args.score_build_root,args.picture_rate)
        print(json.dumps(result,indent=2,allow_nan=False));return 0
    except (ValueError,OSError,KeyError,TypeError) as error:
        print('submediant projects: '+str(error),file=sys.stderr);return 2
