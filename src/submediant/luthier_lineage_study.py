"""CORE07. Trace typed ukulele requests through independent candidate reloads."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from .component_model import require
from .instrument_candidate import InstrumentCandidate
from .performance_model import Note
from .physical_modeler import ModelingRequest, PhysicalModeler
from .ukulele_profile import UkuleleProfile


def requests():
    base = ModelingRequest('lineage-probe', 'Local provenance control', UkuleleProfile(),
                           'Effective dimensions only', 'none', 'identity', 40)
    return (base, base.derive({'hypothesis': {'profile': {'pluck_fraction': .32}}}),
            replace(base, description='Same physical assembly, distinct request'))


def replay(component):
    probe = Note('probe', 0, 480, 67, .4, 'string-1')
    result = component.process((probe,), {}, 5000).outputs['out']
    require(result.any(), 'Missing probe response')
    return sha256(result.astype('<f8').tobytes()).hexdigest()


class LineageMeasurement:
    def __init__(self, service: PhysicalModeler):
        self.service = service

    def build(self, request):
        restored = ModelingRequest.parse(request.to_json())
        candidate, _ = self.service.run(restored)
        exported = InstrumentCandidate.parse(candidate.to_json())
        factory = self.service.factory
        equipment = factory.create_equipment_definition(exported, 'same-slot', 'Test')
        require(request == restored and exported == candidate and
                candidate.request_identity == request.identity and
                candidate.model == request.hypothesis == equipment.body_profile,
                'Inconclusive. Native identity lost')
        return exported, equipment

    def baseline(self):
        cases = []
        for request in requests():
            candidate, equipment = self.build(request)
            factory = self.service.factory
            a = replay(factory.create_audio_component(candidate))
            b = replay(factory.ukulele.create(equipment))
            require(a == b, 'Inconclusive. Native replay mismatch')
            cases.append(dict(request=request.identity, assembly=request.hypothesis.identity,
                              candidate=candidate.identity, runtime=list(candidate.runtime_identity),
                              slot=equipment.id, selected=equipment.body_profile.identity, replay=a))
        return dict(study='CORE07-v1', cases=cases, measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    hypothesis='Pin request, candidate and resolved equipment at selection. Reject all '
                    'six wrong same-ID candidate pairs and every wrong profile or body swap. '
                    'Preserve all three valid replay hashes and reject stale request metadata.',
                    control='Selecting only by slot accepts all equal slot IDs.',
                    accepted_by_slot=[[x['slot']==y['slot'] for y in cases] for x in cases])
