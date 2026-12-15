"""Deterministic broad inventories and pitch-balanced, training-only selection."""
from dataclasses import dataclass, replace
from itertools import product
import numpy as np
from scipy.stats import qmc
from .component_model import require
from .luthier_source_inference import BodyInferenceConfig


@dataclass(frozen=True)
class BroadSearchOptions:
    sobol_power: int = 6
    seed: int = 337
    diverse_count: int = 8

    def __post_init__(self):
        require(type(self.sobol_power) is int and 4 <= self.sobol_power <= 9, 'Bounded Sobol inventory')
        require(type(self.seed) is int and self.seed >= 0, 'Nonnegative deterministic seed')
        require(type(self.diverse_count) is int and 2 <= self.diverse_count <= 16, 'Bounded shortlist')


class BroadSearch:
    def __init__(self, options: BroadSearchOptions):
        self.options = options

    @staticmethod
    def regional_sums(values):
        values=np.asarray(values)
        require(values.ndim==2 and len(values)>=4 and (len(values)-2)%2==0, 'Top/back patch arrays and two apertures required')
        n=(len(values)-2)//2
        return np.array([values[:n].sum(axis=0),values[n:2*n].sum(axis=0),values[-2:].sum(axis=0)])

    def excitation(self, baseline):
        points = qmc.Sobol(4, scramble=True, seed=self.options.seed).random_base2(self.options.sobol_power)
        bounds = np.array([[.04, .16], [.002, .018], [.5, 2.], [0., .008]])
        values = qmc.scale(points, bounds[:, 0], bounds[:, 1])
        rows = [baseline]
        for position, width in product((False, True), repeat=2):
            for fraction, contact, rolloff, damping in values:
                rows.append(replace(baseline, bow_fraction=float(fraction), contact_width=float(contact),
                    rolloff=float(rolloff), damping=float(damping), scale_position=position, scale_width=width))
        return rows

    @staticmethod
    def geometries():
        rows = [dict(length=.355, width=.16, top=.0028)]
        rows += [dict(zip(('length', 'width', 'top'), values)) for values in
                 product((.34, .37), (.15, .18), (.0024, .004))]
        return rows

    @staticmethod
    def bodies():
        return [dict(id=i, back=back, depth=depth, post=post, damping=damping)
                for i, (back, depth, post, damping) in enumerate(product(
                    (.0025, .0035, .005), (.025, .030, .035),
                    (0., 15000., 60000., 150000., 300000.), (.01, .025, .04, .08, .15)))]

    @staticmethod
    def score(losses, pitches):
        values = np.asarray(losses, dtype=float)
        require(values.ndim == 3 and values.shape[1] == len(pitches) and values.shape[2] == 2,
                'Candidate × pair × source losses required')
        require(len(pitches) > 0 and np.isfinite(values).all() and np.all(values >= 0), 'Finite nonnegative losses')
        # Same-pitch strings never receive extra aggregate weight.
        return np.mean([values[:, np.asarray(pitches) == p].mean(axis=1) for p in sorted(set(pitches))], axis=0)

    def select(self, scores, features):
        scores = np.asarray(scores); features = np.asarray(features)
        require(scores.ndim == 1 and features.ndim == 2 and len(scores) == len(features) and len(scores) > 0,
                'Matching scores and candidate coordinates required')
        require(np.isfinite(scores).all() and np.isfinite(features).all(), 'Finite selection data')
        order = np.argsort(scores, kind='stable'); chosen = [int(order[0])]
        # Preserve four best candidates, then parameter-space diversity within
        # a declared 0.05 squared-Hellinger loss allowance. No held-out inputs.
        chosen += [int(i) for i in order[1:min(4, self.options.diverse_count)]]
        scale = np.ptp(features, axis=0); scale[scale == 0] = 1
        normalized = (features-features.min(axis=0))/scale
        eligible = [int(i) for i in order if scores[i] <= scores[order[0]]+.05 and int(i) not in chosen]
        while eligible and len(chosen) < self.options.diverse_count:
            best = max(eligible, key=lambda i: (float(np.min(np.sum((normalized[i]-normalized[chosen])**2, axis=1))), -float(scores[i]), -i))
            chosen.append(best); eligible.remove(best)
        return dict(winner=int(order[0]), shortlist=chosen, bestLoss=float(scores[order[0]]))


class BroadSearchConfig(BodyInferenceConfig):
    """Compose deterministic broad inventories and pitch-balanced, training-only selection.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_broad_search_options()``: ``BroadSearchOptions()``.
        * ``get_broad_search_class()``: ``BroadSearch``.

    Examples:
        >>> config = BroadSearchConfig()
        >>> type(config.get_broad_search_options()).__name__
        'BroadSearchOptions'"""
    def get_broad_search_options(self): return BroadSearchOptions()
    def get_broad_search_class(self): return BroadSearch
    def configure(self):
        super().configure()
        self.register_instance(BroadSearchOptions, self.get_broad_search_options())
        self.register(BroadSearch, self.get_broad_search_class(), singleton=True)
