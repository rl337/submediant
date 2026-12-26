"""Score paired flute attacks against pinned Pajupilli scalar measurements."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json
from math import isfinite, log2
from pathlib import Path
from statistics import median

from submediant.component_model import require
from submediant.wind_acoustics import JetAperture, JetTransit
from submediant.wind_envelope import PressureRise, WindEnvelope


FILES = {
    "re04-pajupilli.json": "51ea3fe6883dbe9f76b08a260bf005202c9c9068489f3f7787cd84197a7646ed",
    "re05-pajupilli.json": "731c945b6f0a865bb641ef2cd1e455c0eef872606c6018bf3616652d7701bf42",
}
OBSERVATIONS = {
    "pressure_timing": (
        "pairs", "ties", "register_misses", "pooled_us", "near_us", "far_us", "wrong_sign",
        "pooled_gain_us", "near_gain_us", "far_gain_us", "linear_near_us", "linear_far_us",
        "output_near_us", "output_far_us", "lead_us", "output_lead_us", "linear_lead_us",
        "output_wrong_sign", "near_residuals_us", "far_residuals_us",
    ),
}


@dataclass(frozen=True)
class Attack:
    pressure: PressureRise
    onset_ms: int
    peak_hz: int
    speed_m_s: float


def attacks(filename, hiss, aim_um):
    digest = FILES[filename]
    raw = (Path(__file__).resolve().parents[1]/"fixtures"/"wind"/filename).read_bytes()
    require(sha256(raw).hexdigest() == digest, "Unverified attack fixture")
    records = {}
    for noise, aim, seed, ramp, edge, speed, onset, peak, early, late, plus, minus in json.loads(raw):
        if (noise, aim) != (hiss, aim_um):
            continue
        key = seed, ramp, edge
        require(key not in records and speed > 0 and onset >= 0 and peak > 0, "Invalid attack")
        offset = JetAperture(1.).offset_from_pair(.5, plus, minus)
        require(abs(offset+aim/(320+100*edge)) <= .0001, "Unmatched jet aim")
        records[key] = Attack(PressureRise(ramp, early, late-early), onset, peak, speed)
    return records


def errors(measured, predicted):
    def lead(pair):
        return pair[0]-pair[1]

    require(all(isfinite(t) for pair in predicted for t in pair), "Nonfinite onset forecast")
    signed = [(c-a, d-b) for (a, b), (c, d) in zip(measured, predicted, strict=True)]
    residuals = [(abs(a), abs(b)) for a, b in signed]

    def sequence(index):
        return ",".join(str(round(1000*pair[index])) for pair in signed)

    near, far = zip(*residuals)
    return dict(near_us=round(1000*median(near)), far_us=round(1000*median(far)),
                near_residuals_us=sequence(0), far_residuals_us=sequence(1),
                pooled_us=round(1000*median(near+far)),
                lead_us=round(1000*median(abs(lead(a)-lead(p)) for a, p in zip(measured, predicted))),
                wrong_sign=sum(lead(a) != 0 and lead(a)*lead(p) <= 0 for a, p in zip(measured, predicted)))


class EnvelopeActions:
    def __init__(self, envelope: WindEnvelope, transit: JetTransit):
        self.transit = transit
        self.envelope = envelope

    def pressure_timing(self, *, hiss: int, aim_um: int, edges_mm: list, calibration: str,
                        training_seed: int, training_ms: list, validation: str, seeds: list,
                        ramps_ms: list, register_hz: int, reference: list):
        require(len(edges_mm) == 2 and edges_mm[0] < edges_mm[1], "Expected near and far edges")
        require(set(training_ms).isdisjoint(ramps_ms), "Held ramps leaked into calibration")
        train = attacks(calibration, hiss, aim_um)
        held = attacks(validation, hiss, aim_um)
        cases = list(product(seeds, ramps_ms))
        require(len(set(cases)) == len(cases) > 0, "Expected distinct validation cases")
        near, far = edges_mm
        targets = [(held[s, r, near], held[s, r, far]) for s, r in cases]
        measured = [(a.onset_ms, b.onset_ms) for a, b in targets]
        result = dict(pairs=len(cases), ties=sum(a == b for a, b in measured),
                      register_misses=sum(abs(log2(register_hz/a.peak_hz)) > .5
                                          for pair in targets for a in pair))
        points = {mm: tuple(train[training_seed, ramp, mm] for ramp in training_ms)
                  for mm in edges_mm}

        def predict(mm, ramp, method):
            rises = tuple(a.pressure for a in points[mm])
            if method == "linear":
                return self.envelope.linear(rises[0], rises[-1], ramp)
            outputs = tuple(a.onset_ms for a in points[mm])
            if method == "output":
                return self.envelope.curve(tuple(training_ms), outputs, ramp)
            return self.envelope.curved(rises, outputs, ramp)

        def score(method):
            predictions = [(predict(near, ramp, method), predict(far, ramp, method)) for _, ramp in cases]
            return errors(measured, predictions)

        linear = score("linear")
        if len(training_ms) == 2:
            ramp0, edge0, speed0, onset0 = reference
            growth0 = onset0-self.transit.delay_ms(edge0, speed0)

            def proxy(seed, ramp, edge):
                speed = held[seed, ramp, edge].speed_m_s
                return (self.transit.delay_ms(edge, speed)
                        + self.envelope.integrated(ramp, edge, ramp0, edge0, growth0))

            baseline = errors(measured, [(proxy(s, r, near), proxy(s, r, far)) for s, r in cases])
            for label in ("pooled", "near", "far"):
                result[label+"_gain_us"] = baseline[label+"_us"]-linear[label+"_us"]
            return dict(result, **linear)
        output = score("output")
        for key in ("near_us", "far_us", "lead_us"):
            result["linear_"+key] = linear[key]
            result["output_"+key] = output[key]
        return dict(result, output_wrong_sign=output["wrong_sign"], **score("curved"))
