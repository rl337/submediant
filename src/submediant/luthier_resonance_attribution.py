"""Coherent between-mesh modal discrepancy, not reference-recording attribution."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import linear_sum_assignment
from .component_model import require


@dataclass(frozen=True)
class ResonanceAttributionOptions:
    minimum_mac: float = .8
    maximum_frequency_ratio: float = 1.1
    cluster_gap: float = .005
    def __post_init__(self):
        require(self.minimum_mac==.8 and self.maximum_frequency_ratio==1.1 and self.cluster_gap==.005,'Version modal matching rules')


class ResonanceAttributor:
    def __init__(self,options:ResonanceAttributionOptions):self.options=options

    def match(self,a,b):
        require(a.observations.shape[0]==b.observations.shape[0] and np.allclose(a.positions,b.positions,rtol=0,atol=1e-12),'Identical radiation locations required')
        # Match top/back fields only. The two concentrated aperture observations
        # are excluded so they cannot overwhelm distributed plate volumes.
        x=a.observations[:-2];y=b.observations[:-2]
        nx=np.linalg.norm(x,axis=0);ny=np.linalg.norm(y,axis=0)
        mac=abs((x/np.maximum(nx,1e-30)).T@(y/np.maximum(ny,1e-30)))**2
        fa=np.sqrt(a.squared_frequency)/(2*np.pi);fb=np.sqrt(b.squared_frequency)/(2*np.pi)
        ratio=np.maximum(fa[:,None]/fb[None,:],fb[None,:]/fa[:,None])
        valid=(ratio<=self.options.maximum_frequency_ratio)&(nx[:,None]>nx.max()*1e-8)&(ny[None,:]>ny.max()*1e-8)
        rows,cols=linear_sum_assignment(np.where(valid,1-mac+abs(np.log(ratio))*.05,1e6))
        pairs=[]
        for i,j in zip(rows,cols):
            if not valid[i,j] or mac[i,j]<self.options.minimum_mac:continue
            alternatives_b=np.flatnonzero(valid[i]&(mac[i]>=mac[i,j]-.05))
            alternatives_a=np.flatnonzero(valid[:,j]&(mac[:,j]>=mac[i,j]-.05))
            ambiguous=any(abs(fb[k]/fb[j]-1)>=self.options.cluster_gap for k in alternatives_b) or any(abs(fa[k]/fa[i]-1)>=self.options.cluster_gap for k in alternatives_a)
            if not ambiguous:pairs.append((int(i),int(j)))
        # Merge near-degenerate groups in either bank. Individual identity is
        # deliberately withheld inside these clusters.
        clusters=[]
        for i,j in pairs:
            touches=[k for k,c in enumerate(clusters) if any(abs(fa[i]/fa[u]-1)<self.options.cluster_gap or abs(fb[j]/fb[v]-1)<self.options.cluster_gap for u,v in c)]
            joined=[(i,j)]
            for k in reversed(touches):joined+=clusters.pop(k)
            clusters.append(joined)
        return clusters,fa,fb,mac

    def compare(self,a,b,hz,receivers):
        clusters,fa,fb,mac=self.match(a,b)
        ca=np.array([a.components(hz,r) for r in receivers]);cb=np.array([b.components(hz,r) for r in receivers])
        delta=cb.sum(axis=1)-ca.sum(axis=1);norm=float(np.vdot(delta,delta).real)
        reference=float(np.vdot(cb.sum(axis=1),cb.sum(axis=1)).real)
        if norm<=max(reference,1e-30)*1e-20:return dict(available=False,reason='Negligible between-mesh discrepancy')
        rows=[];useda=set();usedb=set();reconstructed=np.zeros_like(delta)
        for pairs in clusters:
            ia=[i for i,j in pairs];ib=[j for i,j in pairs];useda.update(ia);usedb.update(ib)
            contribution=cb[:,ib].sum(axis=1)-ca[:,ia].sum(axis=1);reconstructed+=contribution
            competing=max([float(v) for i,j in pairs for v in np.r_[np.delete(mac[i],j),np.delete(mac[:,j],i)]],default=0.)
            unambiguous=len(pairs)==1 and mac[pairs[0]]-competing>.05
            row=dict(oldModes=ia,newModes=ib,oldHz=fa[ia].tolist(),newHz=fb[ib].tolist(),unambiguousSingleton=bool(unambiguous),minimumPlateFieldMac=float(min(mac[i,j] for i,j in pairs)),
                signedAllocation=float(np.vdot(contribution,delta).real/norm),nonadditiveOwnNorm=float(np.vdot(contribution,contribution).real/norm),
                isolatedFullLinewidthHz=(b.damping[ib]/(2*np.pi)).tolist(),
                shiftInLinewidths=[float((fb[j]-fa[i])/(b.damping[j]/(2*np.pi))) for i,j in pairs])
            # Only unambiguous singletons receive diagnostic swaps. Rayleigh
            # damping travels with its squared frequency as a pole package.
            if unambiguous:
                i,j=pairs[0];omega=48000*np.tan(np.pi*np.asarray(hz)/24000)
                qa=a.force[i]*(-omega**2)/(a.squared_frequency[i]-omega**2+1j*a.damping[i]*omega)
                qb=b.force[j]*(-omega**2)/(b.squared_frequency[j]-omega**2+1j*b.damping[j]*omega)
                if abs(a.force[i])>1e-20 and abs(b.force[j])>1e-20 and np.all(abs(qa)>1e-25) and np.all(abs(qb)>1e-25):
                    # Each modal component already includes its force residue.
                    pole_ratio=(a.squared_frequency[i]-omega**2+1j*a.damping[i]*omega)/(b.squared_frequency[j]-omega**2+1j*b.damping[j]*omega)
                    pole=ca[:,i]*pole_ratio-ca[:,i]
                    residue=cb[:,j]/pole_ratio-ca[:,i]
                    row['poleOnlyAllocation']=float(np.vdot(pole,delta).real/norm)
                    row['residueOnlyAllocation']=float(np.vdot(residue,delta).real/norm)
                    row['interactionAllocation']=row['signedAllocation']-row['poleOnlyAllocation']-row['residueOnlyAllocation']
            rows.append(row)
        unmatched=delta-reconstructed
        residual=dict(oldModes=sorted(set(range(len(fa)))-useda),newModes=sorted(set(range(len(fb)))-usedb),
            signedAllocation=float(np.vdot(unmatched,delta).real/norm),nonadditiveOwnNorm=float(np.vdot(unmatched,unmatched).real/norm))
        total=sum(r['signedAllocation'] for r in rows)+residual['signedAllocation']
        require(abs(total-1)<1e-9,'Coherent discrepancy allocation lost')
        rows.sort(key=lambda r:abs(r['signedAllocation']),reverse=True)
        by_frequency=np.sum(abs(delta)**2,axis=0);ids=np.argsort(by_frequency)[-12:][::-1]
        return dict(available=True,relativeL2=float(np.sqrt(norm/max(reference,1e-30))),allocationSum=total,
            clusters=rows,unmatched=residual,hotspots=[dict(hz=float(hz[i]),fraction=float(by_frequency[i]/norm)) for i in ids],
            qualification='Equal receiver/frequency weights; signed coherent allocation sums to one, own norms are nonadditive. Plate-field observation MAC excludes aperture entries. Linewidth is a weakly-damped isolated-mode proxy. Swaps are diagnostics, not physical candidates.')
