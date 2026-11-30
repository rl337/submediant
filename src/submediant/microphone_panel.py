"""Shared compact receiver surface; direct and geometric acoustics stay separate."""
from dataclasses import replace
from .component_model import ComponentPanel,DisplayElement,DisplayKind,Presentation
from .panel_arrangement import RowContainer,ColumnContainer,DisplayItem,ChildPanels,ChildPanelItem


def compact_microphone_component(component,arrivals,response):
    """Expose one mono scope and plain arrival/settings text, retaining DSP detail.

    Arrival strings are supplied by the owning resolved model. Internal panels,
    ports, paths and connections remain in the complete component/visibility tree.
    This uses the existing checked interface projection, not audio suppression.
    """
    elements=component.panel.elements
    elements+=tuple(DisplayElement('arrival-'+str(i),source,DisplayKind.SETTING,value=value) for i,(source,value) in enumerate(arrivals))
    elements+=(DisplayElement('response','Capsule response',DisplayKind.SETTING,value=response),)
    # Metadata reads as plain text. Fixed-width readable columns wrap naturally;
    # keep at most four per row for even the maximum 24-arrival declaration.
    settings=tuple(DisplayItem(e.id) for e in elements if e.signal is None)
    signals=tuple(DisplayItem(e.id) for e in elements if e.signal is not None)
    rows=tuple(ColumnContainer(settings[i:i+4]) for i in range(0,len(settings),4))
    content=RowContainer(rows)
    # Include every authored child in the declaration. VisibilityPlan accounts
    # for their complete hidden implementation; the arrangement then projects it.
    children=ChildPanels(ColumnContainer(tuple(ChildPanelItem(c.id) for c in component.children)))
    arrangement=RowContainer((ColumnContainer((content,*signals)),children))
    return replace(component,panel=ComponentPanel(component.panel.title,elements),children_presentation=Presentation.COMPACT,
        exposed_interface_only=True,arrangement=arrangement)
