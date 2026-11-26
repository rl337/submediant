"""Reference-percentile diagnostics of coherent feature sums and ablations."""
from dataclasses import dataclass
from itertools import combinations
import numpy as np
from .component_model import require, integer
from .reference_energy_bands import ReferenceBandAnalyzer


@dataclass(frozen=True)
class FeatureAnalysisOptions:
    max_features: int=6
    max_frames: int=24000*90

    def __post_init__(self):
        integer(self.max_features,2,8,'Feature inventory limit')
        integer(self.max_frames,24000,24000*300,'Feature observation limit')


class FeatureContributionAnalyzer:
    def __init__(self,options:FeatureAnalysisOptions,bands:ReferenceBandAnalyzer):
        self.options=options;self.bands=bands

    def analyze(self,reference,features,*,schema=None):
        require(isinstance(features,dict) and 1<=len(features)<=self.options.max_features,'Bounded named features required')
        reference=np.asarray(reference,dtype=float)
        require(reference.ndim==1 and 0<len(reference)<=self.options.max_frames and np.isfinite(reference).all(),'Invalid feature reference')
        arrays={}
        for name,value in features.items():
            require(isinstance(name,str) and 0<len(name)<=80,'Named feature required')
            value=np.asarray(value,dtype=float)
            require(value.shape==reference.shape and np.isfinite(value).all(),'Mismatched feature support')
            arrays[name]=value
        energy=self.bands.energy
        ref=energy.analyze_samples(reference,sample_rate=24000)
        schema=self.bands.fit(ref) if schema is None else schema
        weights=schema.weights();r=ref.mean_power_spectrum;total=float(r.sum())
        require(total>1e-30,'Silent feature reference unavailable')
        wave=sum(arrays.values());full=energy.analyze_samples(wave,sample_rate=24000)
        full_report=self.bands.compare_analyses(ref,full,schema)
        def errors(power):
            difference=np.sqrt(power)-np.sqrt(r)
            return dict(squaredOverReference=(weights@(difference**2)/total).tolist(),
                missingOverReference=(weights@(np.minimum(difference,0)**2)/total).tolist(),
                excessOverReference=(weights@(np.maximum(difference,0)**2)/total).tolist())
        full_error=errors(full.mean_power_spectrum)
        full_e=np.array(full_error['squaredOverReference'])
        rows={};powers={};without={}
        for name,x in arrays.items():
            alone=energy.analyze_samples(x,sample_rate=24000);powers[name]=alone.mean_power_spectrum
            removed=energy.analyze_samples(wave-x,sample_rate=24000)
            e=errors(removed.mean_power_spectrum);without[name]=np.array(e['squaredOverReference'])
            rows[name]=dict(branchPowerOverReference=(weights@powers[name]/total).tolist(),
                totalBranchPowerOverReference=float(powers[name].sum()/total),
                standalone=self.bands.compare_analyses(ref,alone,schema),removed= e,
                removalDeltaSquaredOverReference=(without[name]-full_e).tolist(),
                totalRemovalDeltaSquaredOverReference=float(np.sum(without[name]-full_e)),
                removedErrorPercent=100*float(np.sqrt(np.sum(without[name]))),
                qualification='Observation-path removal with internal mechanics fixed; not physical removal or causal error ownership.')
        interactions=[];cross_sum=np.zeros_like(r)
        for left,right in combinations(arrays,2):
            pair=energy.analyze_samples(arrays[left]+arrays[right],sample_rate=24000)
            cross=pair.mean_power_spectrum-powers[left]-powers[right];cross_sum+=cross
            removed=energy.analyze_samples(wave-arrays[left]-arrays[right],sample_rate=24000)
            e=np.array(errors(removed.mean_power_spectrum)['squaredOverReference'])
            interactions.append(dict(left=left,right=right,crossPowerOverReference=(weights@cross/total).tolist(),
                errorInteractionSquaredOverReference=(full_e-without[left]-without[right]+e).tolist()))
        reconstructed=sum(powers.values())+cross_sum
        conservation=float(np.max(abs(reconstructed-full.mean_power_spectrum))/max(float(full.mean_power_spectrum.max()),float(sum(powers.values()).max()),1e-30))
        require(conservation<1e-10,'Feature/cross-power conservation failed')
        return dict(schema=schema.to_json(),schemaId=schema.identity,full=full_report,fullError=full_error,
            fullErrorPercent=100*float(np.sqrt(np.sum(full_e))),features=rows,interactions=interactions,
            crossPowerConservationError=conservation,
            qualification='Feature powers do not add to coherent mixed power. Positive removal delta means removing that path worsens error; negative means removal improves this particular combination. Pair interactions are conditional, not an additive causal allocation. All bins including model-only tails remain included.')
