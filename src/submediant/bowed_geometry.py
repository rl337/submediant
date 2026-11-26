"""Offline geometry hypotheses translated to existing playable bowed snapshots."""
from dataclasses import dataclass, replace
from .bowed_physics import BowedPhysicsModel, TUNINGS
from .component_model import require, number, identity
from .instrument_description import parse_json, fields


@dataclass(frozen=True)
class DimensionEstimate:
    nominal_mm: float
    minimum_mm: float
    maximum_mm: float
    evidence_class: str
    sources: tuple[str, ...]
    rationale: str

    def __post_init__(self):
        for name in ('nominal_mm','minimum_mm','maximum_mm'):
            number(getattr(self,name),1,1500,name)
        require(self.minimum_mm<=self.nominal_mm<=self.maximum_mm,'Nominal outside estimate interval')
        require(self.evidence_class in ('comparable-specimen','manufacturer-reference'),'Unsupported dimension evidence')
        require(isinstance(self.sources,tuple) and self.sources and all(isinstance(s,str) and s.startswith('https://') for s in self.sources),'Expected evidence URLs')
        require(isinstance(self.rationale,str) and bool(self.rationale.strip()),'Missing estimate rationale')

    @classmethod
    def parse(cls,d):
        fields(d,tuple(cls.__dataclass_fields__),'dimension estimate')
        require(isinstance(d['sources'],list),'Expected source list')
        return cls(**dict(d,sources=tuple(d['sources'])))


@dataclass(frozen=True)
class BowedGeometryHypothesis:
    family: str
    specimen: str
    specimen_source: str
    body_length: DimensionEstimate
    speaking_length: DimensionEstimate
    reference_body_length_mm: float
    notes: str

    def __post_init__(self):
        require(self.family in TUNINGS,'Unsupported bowed family')
        require(isinstance(self.body_length,DimensionEstimate) and isinstance(self.speaking_length,DimensionEstimate),'Expected typed dimensions')
        require(isinstance(self.specimen,str) and bool(self.specimen.strip()),'Missing specimen attribution')
        require(isinstance(self.specimen_source,str) and self.specimen_source.startswith('https://'),'Missing specimen source')
        require(isinstance(self.notes,str) and bool(self.notes.strip()),'Missing hypothesis limits')
        number(self.reference_body_length_mm,self.body_length.minimum_mm,self.body_length.maximum_mm,'Authored reference body length')

    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'bowed geometry hypothesis')
        require(d.pop('format')=='submediant.bowed-geometry' and type(d['version']) is int and d.pop('version')==1,'Unsupported geometry version')
        return cls(**dict(d,body_length=DimensionEstimate.parse(d['body_length']),speaking_length=DimensionEstimate.parse(d['speaking_length'])))


@dataclass(frozen=True)
class CompiledBowedGeometry:
    model: BowedPhysicsModel
    hypothesis_identity: str
    baseline_identity: str
    body_length_mm: float
    reference_body_length_mm: float

    def report(self):
        return dict(hypothesis_identity=self.hypothesis_identity,baseline_identity=self.baseline_identity,
            model_identity=self.model.identity,body_length_mm=self.body_length_mm,reference_body_length_mm=self.reference_body_length_mm,
            equation='new_body_scale = baseline.body_scale * reference_body_length_mm / body_length_mm',
            approximation='Uniform geometric similarity, using back length as a proxy; all body modes shift together.',
            active_fields=['body_length'],inactive_fields={'speaking_length':'Current source has no length-dependent string law.'},
            unchanged='All source/contact parameters, profile, gains and modal decay times; unchanged decay does not preserve modal Q.',
            mode_frequencies_hz=[m.frequency for m in self.model.resolved_profile.modes],
            limits=['Reference geometry is an authored calibration convention, not a recovered baseline dimension.',
                'Comparable specimen dimensions and authored ranges are not measured sample dimensions or manufacturer tolerances.',
                'No plate, cavity, wood, string tension or bow friction solve; notes remain tuned to authored pitches.'])


class BowedGeometryCompiler:
    def compile(self,baseline:BowedPhysicsModel,hypothesis:BowedGeometryHypothesis,body_length_mm:float|None=None)->CompiledBowedGeometry:
        require(baseline.family==hypothesis.family,'Geometry/model family mismatch')
        length=hypothesis.body_length.nominal_mm if body_length_mm is None else body_length_mm
        number(length,hypothesis.body_length.minimum_mm,hypothesis.body_length.maximum_mm,'Proposed body length')
        scale=baseline.body_scale if length==hypothesis.reference_body_length_mm else baseline.body_scale*(hypothesis.reference_body_length_mm/length)
        # BowedPhysicsModel validation rejects unsupported scales: never clamp them.
        model=replace(baseline,body_scale=scale)
        return CompiledBowedGeometry(model,identity(hypothesis),baseline.identity,length,hypothesis.reference_body_length_mm)
