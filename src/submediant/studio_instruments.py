"""Constructor-injected executable instruments for the Wiggle studio profile."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Mapping

import numpy as np

from .song_model import (AssetBundle, CompositeAsset, FilterAsset, GraphAsset,
                         PcmAsset, Recipe)
from .wire_format import RATE, require, js_round
from .wiggle_vm import render_recipe


class RecipeRenderer:
    """Wiggle DSP implementation boundary; injected into instruments/effects."""
    def render(self, recipe: Recipe, library=(), inputs=None, observe=None):
        return render_recipe(recipe, library, dict(inputs) if inputs is not None else None, _observe=observe)


class Instrument(ABC):
    """An executable sound source; display group names are not instrument types."""
    @abstractmethod
    def render(self, patch):
        raise NotImplementedError


class GraphInstrument(Instrument):
    def __init__(self, recipes: RecipeRenderer):
        self.recipes=recipes

    def render(self, patch: GraphAsset, library=()):
        return np.asarray(self.recipes.render(patch.recipe,library),dtype=np.int32)


class PcmInstrument(Instrument):
    def render(self, patch: PcmAsset):
        return np.asarray(patch.samples,dtype=np.int32)


@dataclass(frozen=True)
class CompositePart:
    at: int
    samples: np.ndarray
    gain_milli: int


class CompositeInstrument:
    """Legacy Soundscape mixing retains its own quantization and saturation."""
    def render(self, parts: tuple[CompositePart, ...], frames: int):
        mix=np.zeros(frames,dtype=np.float64)
        for part in parts:
            mix[part.at:part.at+len(part.samples)]+=part.samples*part.gain_milli
        return js_round(mix/1000).clip(-32768,32767)


class GraphEffect:
    def __init__(self, recipes: RecipeRenderer):
        self.recipes=recipes

    def render(self, recipe: Recipe, inputs: Mapping[str,np.ndarray], observe=None):
        return self.recipes.render(recipe,inputs=inputs,observe=observe)


class InstrumentRack:
    """Resolve typed patches; lineage caches belong to each render invocation."""
    def __init__(self, graph: GraphInstrument, pcm: PcmInstrument,
                 composite: CompositeInstrument, recipes: RecipeRenderer):
        self.graph,self.pcm,self.composite,self.recipes=graph,pcm,composite,recipes

    def render(self, bundle: AssetBundle, root: str, *, lengths=None):
        cache,active={},set()
        edges=0
        def visit(key,depth):
            nonlocal edges
            require(depth<=8 and key not in active,'Asset depth limit or cyclic lineage')
            if key in cache:
                samples,height=cache[key]
                require(depth+height-1<=8,'Asset depth exceeds eight')
                return samples,height
            require(key in bundle.assets,f'Unknown audio asset: {key}')
            patch=bundle.assets[key];active.add(key)
            require(len(cache)+len(active)<=128,'Asset lineage exceeds 128 nodes')
            height=1
            if isinstance(patch,GraphAsset):
                samples=self.graph.render(patch,bundle.library)
            elif isinstance(patch,PcmAsset):
                samples=self.pcm.render(patch)
            elif isinstance(patch,CompositeAsset):
                edges+=len(patch.tracks);require(edges<=128,'Asset lineage exceeds 128 edges')
                parts=[];size=0
                for track in patch.tracks:
                    source=bundle.assets.get(track.source_id)
                    require(source is not None and source.manifest_hash==track.source_manifest_hash,'Pinned audio source mismatch')
                    child,child_height=visit(track.source_id,depth+1)
                    height=max(height,child_height+1)
                    end=len(child) if track.trim_end_frames is None else track.trim_end_frames
                    require(track.trim_start_frames<end<=len(child),'Invalid asset trim')
                    size=max(size,track.offset_frames+end-track.trim_start_frames)
                    require(size<=60*RATE,'Asset exceeds 60 seconds')
                    parts.append(CompositePart(track.offset_frames,child[track.trim_start_frames:end],track.gain_milli))
                samples=self.composite.render(tuple(parts),size)
            elif isinstance(patch,FilterAsset):
                raise ValueError('Reusable filter requires an input')
            else:
                raise ValueError(f'Unsupported patch type: {type(patch).__name__}')
            active.remove(key);cache[key]=(samples,height)
            return samples,height
        result=visit(root,1)[0]
        if lengths is not None:
            lengths.update({key:len(samples) for key,(samples,_) in cache.items()})
        return result

    def trace_placement(self,bundle,trace,occurrence,bundle_name,bus,root,lengths,origin,left,right):
        def walk(key,node_origin,lo,hi,scope):
            if not trace.overlaps(lo,hi): return
            patch=bundle.assets[key]
            if isinstance(patch,GraphAsset) and trace.takes(bundle_name,key):
                def capture(node,samples,node_scope):
                    trace.capture(occurrence,bundle_name,key,node,samples,node_origin,lo,hi,(*scope,*node_scope),bus)
                self.recipes.render(patch.recipe,bundle.library,observe=capture)
            elif isinstance(patch,CompositeAsset):
                for i,track in enumerate(patch.tracks):
                    placement=node_origin+track.offset_frames
                    end=lengths[track.source_id] if track.trim_end_frames is None else track.trim_end_frames
                    walk(track.source_id,placement-track.trim_start_frames,max(lo,placement),
                         min(hi,placement+end-track.trim_start_frames),(*scope,i))
        walk(root,origin,left,right,())
