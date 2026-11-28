"""Typed geometry declarations; containers never become audio components.

Rows stack top-to-bottom; columns sit left-to-right. This naming describes
collections of rows/columns, and does not change legacy ChildLayout.COLUMN.
"""
from dataclasses import dataclass


def check(condition,message):
    if not condition:raise ValueError(message)


class ArrangementNode:pass


@dataclass(frozen=True)
class DisplayItem(ArrangementNode):
    """Place one existing display element ID in a recursive equipment-panel arrangement."""
    element: str
    def __post_init__(self):
        from .component_model import identifier
        identifier(self.element)


@dataclass(frozen=True)
class ChildPanelItem(ArrangementNode):
    """Place one direct child component panel by ID without flattening its descendants."""
    child: str
    def __post_init__(self):
        from .component_model import identifier
        identifier(self.child)


@dataclass(frozen=True)
class PanelContainer(ArrangementNode):
    items: tuple[ArrangementNode,...]
    def __post_init__(self):
        check(isinstance(self.items,(tuple,list)) and 0<len(self.items)<=256,'Invalid layout container items')
        object.__setattr__(self,'items',tuple(self.items))
        check(all(type(i) in (RowContainer,ColumnContainer,DisplayItem,ChildPanelItem,ChildPanels) for i in self.items),'Expected typed layout items')
        nodes=tuple(walk_arrangement(self))
        check(len(nodes)<=512,'Layout container node limit exceeded')


@dataclass(frozen=True)
class RowContainer(PanelContainer):
    """Stack rows vertically, without wrapping or shrinking their contents."""


@dataclass(frozen=True)
class ColumnContainer(PanelContainer):
    """Place columns horizontally, without wrapping or shrinking contents."""


@dataclass(frozen=True)
class ChildPanels(ArrangementNode):
    """The single rounded enclosure for this component's direct children."""
    content: PanelContainer
    def __post_init__(self):
        check(type(self.content) in (RowContainer,ColumnContainer),'Expected a child-panel container')
        check(all(type(n) in (RowContainer,ColumnContainer,ChildPanelItem) for n in walk_arrangement(self.content)),
              'Child panel region can contain only child panels')


def walk_arrangement(node,depth=0):
    check(depth<16,'Layout container depth limit exceeded')
    yield node
    for child in node.items if isinstance(node,PanelContainer) else (node.content,) if isinstance(node,ChildPanels) else ():
        yield from walk_arrangement(child,depth+1)


def validate_arrangement(arrangement,elements,children):
    check(type(arrangement) in (RowContainer,ColumnContainer),'Expected typed panel arrangement')
    nodes=tuple(walk_arrangement(arrangement))
    displays=[n.element for n in nodes if isinstance(n,DisplayItem)]
    panels=[n.child for n in nodes if isinstance(n,ChildPanelItem)]
    regions=[n for n in nodes if isinstance(n,ChildPanels)]
    check(len(displays)==len(set(displays)) and set(displays)==set(elements),'Arrangement must cover every display exactly once')
    check(len(panels)==len(set(panels)) and set(panels)==set(children),'Arrangement must cover every child panel exactly once')
    check(len(regions)==bool(panels),'Arrangement needs one child-panel region')
    check(not panels or set(panels)=={n.child for n in walk_arrangement(regions[0]) if isinstance(n,ChildPanelItem)},
          'Child panels must belong to their enclosure')


@dataclass(frozen=True)
class ArrangementGeometry:
    width: int
    height: int
    leaves: tuple  # (typed item, x, y, width, height), local coordinates
    enclosure: tuple | None=None
    dividers: tuple=()


def measure_arrangement(node,sizes,*,gap=8):
    """One natural-size plan, shared by compound and tabletop placement.

    Missing child sizes are authorized visibility projection, not authored
    omissions (the complete declaration is checked by ComponentDefinition).
    """
    if isinstance(node,(DisplayItem,ChildPanelItem)):
        size=sizes.get(node)
        return ArrangementGeometry(*size,((node,0,0,*size),)) if size else None
    if isinstance(node,ChildPanels):
        content=measure_arrangement(node.content,sizes,gap=32)
        if content is None:return None
        return ArrangementGeometry(content.width+24,content.height+24,
            tuple((n,x+12,y+12,w,h) for n,x,y,w,h in content.leaves),
            (0,0,content.width+24,content.height+24),
            tuple(((a[0]+12,a[1]+12),(b[0]+12,b[1]+12)) for a,b in content.dividers))
    plans=[p for item in node.items if (p:=measure_arrangement(item,sizes,gap=gap)) is not None]
    if not plans:return None
    vertical=isinstance(node,RowContainer)
    width=max(p.width for p in plans) if vertical else sum(p.width for p in plans)+gap*(len(plans)-1)
    height=sum(p.height for p in plans)+gap*(len(plans)-1) if vertical else max(p.height for p in plans)
    check(width<=3840 and height<=3840,'Panel arrangement exceeds canvas bounds')
    leaves=[];enclosure=None;dividers=[];cursor=0
    for index,p in enumerate(plans):
        dx,dy=(0,cursor) if vertical else (cursor,0)
        leaves.extend((n,x+dx,y+dy,w,h) for n,x,y,w,h in p.leaves)
        dividers.extend(((a[0]+dx,a[1]+dy),(b[0]+dx,b[1]+dy)) for a,b in p.dividers)
        if p.enclosure:
            x,y,w,h=p.enclosure;enclosure=(x+dx,y+dy,w,h)
        # White separators belong only to the child region, never controls.
        if gap==32 and index:
            dividers.append(((0,cursor-gap//2),(width,cursor-gap//2)) if vertical else
                            ((cursor-gap//2,0),(cursor-gap//2,height)))
        cursor+=(p.height if vertical else p.width)+gap
    return ArrangementGeometry(width,height,tuple(leaves),enclosure,tuple(dividers))


def component_arrangement(component,renderer,children,child_size,mode,*,hardware=False):
    sizes={DisplayItem(e.id):renderer.measure(e,mode,hardware=hardware) for e in component.panel.elements} if component.panel else {}
    sizes.update((ChildPanelItem(c.id),child_size(c)) for c in children)
    return measure_arrangement(component.arrangement,sizes)


def project_arrangement(arrangement,old_elements,new_elements):
    """Follow an authorized parameter projection; authored refs were validated.

    Keep surviving groups, drop explicitly removed fields, and put newly exposed
    aliases in a control row above the existing arrangement.
    """
    new=set(new_elements)
    def visit(node):
        if isinstance(node,DisplayItem):return node if node.element in new else None
        if isinstance(node,ChildPanelItem):return node
        if isinstance(node,ChildPanels):return node
        items=tuple(result for item in node.items if (result:=visit(item)) is not None)
        return type(node)(items) if items else None
    retained=visit(arrangement)
    added=tuple(DisplayItem(id_) for id_ in new_elements if id_ not in set(old_elements))
    if not added:return retained
    controls=ColumnContainer(added)
    return RowContainer((controls,retained)) if retained else RowContainer((controls,))


def with_readout_bank(component,ids,container,*,beside=False,control_groups=(),output_columns=None):
    """Declare an instrument interface after its parameter/power projection."""
    from dataclasses import replace
    if output_columns is not None:
        check(type(output_columns) is int and 1<=output_columns<=256,
              "Invalid output column count")
    if not ids:return component
    readouts=container(tuple(DisplayItem(id_) for id_ in ids))
    controls=tuple(DisplayItem(e.id) for e in component.panel.elements if e.id not in ids)
    if beside and controls:
        settings=tuple(DisplayItem(e.id) for e in component.panel.elements if e.id not in ids and e.signal is None)
        outputs=tuple(DisplayItem(e.id) for e in component.panel.elements if e.id not in ids and e.signal is not None)
        remaining={item.element for item in settings};columns=[]
        for group in control_groups:
            items=tuple(DisplayItem(id_) for id_ in group if id_ in remaining)
            remaining.difference_update(item.element for item in items)
            if items:columns.append(RowContainer(items))
        columns.extend(item for item in settings if item.element in remaining)
        settings_row=ColumnContainer(tuple(columns)) if columns else None
        if outputs:
            n=len(outputs) if output_columns is None else output_columns
            check(type(n) is int and 1<=n<=256,'Invalid output column count')
            output_row=RowContainer(tuple(ColumnContainer(outputs[i:i+n]) for i in range(0,len(outputs),n)))
        else:output_row=None
        right=RowContainer(tuple(section for section in (settings_row,output_row) if section))
        sections=[ColumnContainer((readouts,right))]
    else:sections=[readouts]
    if controls and not beside:sections.insert(0,ColumnContainer(controls))
    if component.children:
        from .component_model import ChildLayout
        n=1 if component.child_layout is ChildLayout.COLUMN else component.child_columns if component.child_layout is ChildLayout.GRID else len(component.children)
        rows=tuple(ColumnContainer(tuple(ChildPanelItem(c.id) for c in component.children[i:i+n])) for i in range(0,len(component.children),n))
        sections.append(ChildPanels(RowContainer(rows)))
    return replace(component,arrangement=RowContainer(tuple(sections)))
