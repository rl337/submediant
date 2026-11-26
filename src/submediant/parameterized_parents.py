"""Lossless structural extraction: shared family code, complete numerical leaves."""
from .component_model import require
from .instrument_description import canonical_json
from .guitar_candidate import GuitarPhysicsModel
from .ukulele_profile import UkuleleProfile
from .bar_templates import ResolvedBarTemplate
from .physics_templates import PhysicalModelTemplate,TemplateDerivation,resolved_payload,FAMILY,ACOUSTIC_FAMILY,BAR_FAMILY


def extract_parameterized(models,parent_id):
    require(isinstance(models,(list,tuple)) and 1<=len(models)<=64,'Expected bounded nonempty model inventory')
    first=models[0]
    if isinstance(first,GuitarPhysicsModel):kind,family=GuitarPhysicsModel,FAMILY
    elif isinstance(first,UkuleleProfile):kind,family=UkuleleProfile,ACOUSTIC_FAMILY
    elif isinstance(first,ResolvedBarTemplate):kind,family=ResolvedBarTemplate,BAR_FAMILY
    else:raise ValueError('Unsupported parameterized family; explicit adapter required')
    require(all(type(m) is kind for m in models),'Incompatible physics observation families')
    parent=PhysicalModelTemplate(parent_id,family,'{}',
        'Structural family contract, template schema v1. Existing family compiler owns equations; each leaf binds every parameter. No inferred shared numerical default, fitting or promotion. Native gain, coupling and availability outside this model remain separately owned.')
    children=tuple(TemplateDerivation(parent.identity,canonical_json(resolved_payload(m)),
        'Complete preserved leaf configuration; parameterized implementation reuse, not tied coefficients.',family) for m in models)
    for model,child in zip(models,children):
        require(canonical_json(resolved_payload(child.resolve(parent)))==canonical_json(resolved_payload(model)),'Extraction changed complete model')
    return parent,children
