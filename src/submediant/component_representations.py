"""Complete rendering-only layout contracts for every component, including leaves."""
from .equipment_representation_model import RepresentationFamily as F,ViewSize,RepresentationLayout,ComponentRepresentations
from .component_model import ComponentDefinition,require


class ComponentRepresentationLayouts:
    """Common truthful layouts; device-specific renderers may override via Config.

    These minima are lower bounds, not permission to clip content. The equipment
    renderer measures actual labels, ports, controls and requested observations
    and raises the footprint as needed. No layout changes the audio definition.
    """
    implementation_id='submediant.complete-component-layouts-v1'
    def describe(self,path,component):
        require(isinstance(component,ComponentDefinition),'Expected actual component declaration')
        return ComponentRepresentations(path,(
            RepresentationLayout(F.SCHEMATIC,ViewSize(250,170),('identity','typed-ports')),
            RepresentationLayout(F.MINIMAL,ViewSize(250,170),('identity','typed-ports')),
            RepresentationLayout(F.NUMERIC,ViewSize(250,248),('declared-numeric-setting-or-explicit-absence',)),
            RepresentationLayout(F.METER,ViewSize(250,320),('selected-retained-signal','native-clock-window')),
            RepresentationLayout(F.PLOT,ViewSize(360,468),('explicit-model-or-retained-signal','plot-meaning')),
            RepresentationLayout(F.FACE,ViewSize(300,226),('declared-panel-controls','typed-ports')),
            RepresentationLayout(F.GRAPH,ViewSize(250,222),('declared-topology-or-atomic-boundary','explicit-graph-layout')),
        ))
