"""Explicit visual suppression, derived from the complete execution tree."""
from dataclasses import dataclass
from .component_model import ComponentDefinition,InternalConnection,Presentation,child_presentation,require,typed_tuple,identifier


def checked_path(path):
    require(isinstance(path,tuple) and 0<len(path)<=8,'Invalid visibility path')
    for part in path: identifier(part)


@dataclass(frozen=True)
class HiddenSubtree:
    path: tuple[str,...]
    controller: tuple[str,...]
    component: ComponentDefinition
    interface_only: bool=False

    def __post_init__(self):
        checked_path(self.path);checked_path(self.controller)
        require(type(self.interface_only) is bool,'Invalid interface projection flag')
        require(isinstance(self.component,ComponentDefinition) and self.path[-1]==self.component.id,'Invalid hidden subtree')

    @property
    def components(self): return tuple(self.component.walk(self.path[:-1]))
    @property
    def fields(self):
        return tuple((path,e.id) for path,c in self.components if c.panel for e in c.panel.elements)


@dataclass(frozen=True)
class HiddenConnection:
    scope: tuple[str,...]
    connection: InternalConnection
    controller: tuple[str,...]

    def __post_init__(self):
        checked_path(self.scope);checked_path(self.controller)
        require(isinstance(self.connection,InternalConnection),'Expected typed hidden connection')
        require(self.scope[:len(self.controller)]==self.controller,'Hidden connection escaped its controlling parent')


@dataclass(frozen=True)
class HiddenSummary:
    path: tuple[str,...]
    components: int
    fields: int
    roots: tuple[HiddenSubtree,...]

    def __post_init__(self):
        checked_path(self.path);typed_tuple(self,'roots',HiddenSubtree)
        require(type(self.components) is int and type(self.fields) is int,'Invalid hidden summary counts')
        require(self.roots and all(r.path[:-1]==self.path for r in self.roots),'Hidden summary changed owner')
        require(self.components==sum(len(r.components) for r in self.roots) and self.fields==sum(len(r.fields) for r in self.roots),'Hidden summary changed counts')

    @property
    def label(self): return f'[{self.components} tiny components, {self.fields} fields hidden]'


@dataclass(frozen=True)
class VisibilityPlan:
    hidden: tuple[HiddenSubtree,...]=()
    connections: tuple[HiddenConnection,...]=()

    def __post_init__(self):
        typed_tuple(self,'hidden',HiddenSubtree);typed_tuple(self,'connections',HiddenConnection)
        for index,root in enumerate(self.hidden):
            require(isinstance(root.component,ComponentDefinition) and root.path[-1]==root.component.id,'Invalid hidden component identity')
            require(root.path[:len(root.controller)]==root.controller and len(root.path)>=len(root.controller)+(1 if root.interface_only else 2),'Invalid visibility scope')
            require(not any(root.path[:len(other.path)]==other.path or other.path[:len(root.path)]==root.path for other in self.hidden[:index]),'Hidden subtrees overlap')

    def is_hidden(self,path): return any(path[:len(root.path)]==root.path for root in self.hidden)
    def children(self,component,path): return tuple(c for c in component.children if not self.is_hidden((*path,c.id)))
    def links(self,component,path): return tuple(link for link in component.connections if not any(h.scope==path and h.connection==link for h in self.connections))
    def summary(self,path):
        roots=tuple(root for root in self.hidden if root.path[:-1]==path and not root.interface_only)
        return HiddenSummary(path,sum(len(r.components) for r in roots),sum(len(r.fields) for r in roots),roots) if roots else None
    @property
    def component_paths(self): return frozenset(path for root in self.hidden for path,c in root.components)
    @property
    def field_keys(self): return frozenset(key for root in self.hidden for key in root.fields)

    @classmethod
    def derive(cls,components):
        hidden=[]
        def all_tiny(component,mode):
            return mode is Presentation.TINY and all(all_tiny(c,child_presentation(component,mode)) for c in component.children)
        def visit(component,path=(),mode=Presentation.STANDARD,policies=()):
            path=(*path,component.id)
            # First applicable ancestor owns the entire hidden subtree.
            for owner,depth in policies:
                if len(path)-len(owner)>=depth and all_tiny(component,mode):
                    hidden.append(HiddenSubtree(path,owner,component));return
            if component.exposed_interface_only:
                def label_only(c,inherited):
                    return inherited is not Presentation.STANDARD and all(label_only(ch,child_presentation(c,inherited)) for ch in c.children)
                require(all(label_only(c,child_presentation(component,mode)) for c in component.children),'Exposed interface cannot hide standard child controls')
                hidden.extend(HiddenSubtree((*path,c.id),path,c,True) for c in component.children)
                return
            depth=component.descendant_visibility.mute_tiny_from_depth
            active=policies+((path,depth),) if depth is not None else policies
            for child in component.children: visit(child,path,child_presentation(component,mode),active)
        for component in components: visit(component)
        plan=cls(tuple(hidden));connections=[]
        for component in components:
            for path,node in component.walk():
                for link in node.connections:
                    source=path if link.source.child is None else (*path,link.source.child)
                    target=path if link.target.child is None else (*path,link.target.child)
                    roots=[r for r in hidden if any(p[:len(r.path)]==r.path for p in (path,source,target))]
                    if not roots: continue
                    if not plan.is_hidden(path):
                        # Retained parent interfaces are the boundary projection.
                        # Never erase a dependency on a still-visible sibling.
                        external_children=[p for p in (source,target) if p!=path and not plan.is_hidden(p)]
                        require(not external_children,'Cannot hide a partial implementation without a boundary projection')
                    connections.append(HiddenConnection(path,link,roots[0].controller))
        return cls(tuple(hidden),tuple(connections))
