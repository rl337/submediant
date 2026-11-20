"""Python compatibility lane for canonical Wiggle assets and serialized song sequences."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct

import numpy as np

from .wiggle_vm import normalize_recipe, render_recipe
from .trace import RenderTrace

RATE = 24000
ENGINES = {'wiggle-vm-v1', 'wiggle-vm-v2', 'wiggle-vm-v3'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, lo, hi, label):
    require(type(value) is int and lo <= value <= hi, 'Invalid '+label)
    return value


def number(value, hi, label):
    require(type(value) in (int,float) and 0 <= value <= hi and math.isfinite(value), 'Invalid '+label)
    return value


def _quote(text):
    encoded=json.dumps(text,ensure_ascii=False,separators=(',',':'))
    return re.sub(r'[\ud800-\udfff]',lambda m: chr(92)+f'u{ord(m[0]):04x}',encoded)


def canonical(obj):
    if obj is None:
        return 'null'
    if type(obj) is bool:
        return 'true' if obj else 'false'
    if type(obj) is int:
        return str(integer(obj,-(2**53-1),2**53-1,'canonical safe integer'))
    if isinstance(obj,str):
        return _quote(obj)
    if isinstance(obj,list):
        return '['+','.join(map(canonical,obj))+']'
    require(isinstance(obj,dict) and all(isinstance(k,str) for k in obj),'Invalid canonical value')
    keys=sorted(obj,key=lambda k:k.encode('utf-16-be',errors='surrogatepass'))
    return '{'+','.join(_quote(k)+':'+canonical(obj[k]) for k in keys)+'}'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical_hash(obj):
    return digest(canonical(obj).encode('utf-8'))


def js_round(values):
    lower=np.floor(values)
    return (lower+(values-lower>=.5)).astype(np.int32)


class Bundle:
    """Verify pinned native asset manifests and render one root in its bundle."""
    def __init__(self, assets):
        require(isinstance(assets,list) and 1<=len(assets)<=128,'Invalid bundle size')
        self.index={}
        self.library=[]
        for a in assets:
            require(isinstance(a,dict),'Invalid asset')
            k=a.get('id')
            require(isinstance(k,str) and k and k not in self.index,'Duplicate/missing asset ID')
            require(canonical_hash({n:v for n,v in a.items() if n!='manifestHash'})==a.get('manifestHash'),f'{k}: manifest hash mismatch')
            v,engine,kind=a.get('schemaVersion'),a.get('rendererVersion'),a.get('kind')
            if v==2:
                require(kind in ('Wiggle','Filter') and engine in ENGINES,f'{k}: unsupported asset type')
                recipe=a.get('recipe')
                require(isinstance(recipe,dict) and recipe.get('engine')==engine and recipe.get('kind')==('filter' if kind=='Filter' else 'sound'),f'{k}: invalid recipe type')
                require(canonical_hash(recipe)==a.get('recipeHash'),f'{k}: recipe hash mismatch')
                if kind=='Filter':
                    self.library.append({'recipeHash':a['recipeHash'],'recipe':recipe})
            else:
                require(v==1 and engine=='wiggle-pcm-v1' and kind in ('Wiggle','Soundscape'),f'{k}: unsupported legacy asset')
            self.index[k]=a
        for a in self.index.values():
            if a['schemaVersion']==2:
                require(normalize_recipe(a['recipe'],self.library)==a['recipe'],
                        f'{a["id"]}: recipe is not in canonical form')

    def render(self, root, *, lengths=None):
        cache,active={},set()
        edges=0
        def visit(key,depth):
            nonlocal edges
            require(depth<=8 and key not in active,'Asset depth limit or cyclic lineage')
            if key in cache:
                buf,height=cache[key]
                require(depth+height-1<=8,'Asset depth exceeds eight')
                return buf,height
            require(key in self.index,f'Unknown audio asset: {key}')
            a=self.index[key]
            active.add(key)
            require(len(cache)+len(active)<=128,'Asset lineage exceeds 128 nodes')
            height=1
            if a['schemaVersion']==2:
                require(a['kind']=='Wiggle','Reusable filter requires an input')
                buf=np.asarray(render_recipe(a['recipe'],self.library),dtype=np.int32)
            elif a['kind']=='Wiggle':
                audio=a['audio']; samples=audio['samples']
                require(audio['sampleRate']==RATE and isinstance(samples,list) and 1<=len(samples)<=RATE*10,'Invalid PCM source')
                require(all(type(x) is int and -32768<=x<=32767 for x in samples),'Invalid PCM samples')
                buf=np.asarray(samples,dtype=np.int32)
            else:
                tracks=a['tracks']
                require(isinstance(tracks,list) and 1<=len(tracks)<=16,'Invalid track count')
                edges+=len(tracks)
                require(edges<=128,'Asset lineage exceeds 128 edges')
                parts=[]; size=0
                for tr in tracks:
                    source=self.index.get(tr['sourceId'])
                    require(source is not None and source['manifestHash']==tr.get('sourceManifestHash'),'Pinned audio source mismatch')
                    child,child_height=visit(tr['sourceId'],depth+1)
                    height=max(height,child_height+1)
                    at=24*integer(tr['offsetMs'],0,60000,'offset')
                    start=24*integer(tr['trimStartMs'],0,60000,'trim start')
                    end=len(child) if tr['trimEndMs'] is None else 24*integer(tr['trimEndMs'],1,60000,'trim end')
                    gain=integer(tr['gainMilli'],0,2000,'gain')
                    require(start<end<=len(child),'Invalid asset trim')
                    size=max(size,at+end-start)
                    require(size<=60*RATE,'Asset exceeds 60 seconds')
                    parts.append((at,child[start:end],gain))
                mix=np.zeros(size,dtype=np.float64)
                for at,values,gain in parts:
                    mix[at:at+len(values)]+=values*gain
                buf=js_round(mix/1000).clip(-32768,32767)
            active.remove(key)
            cache[key]=buf,height
            return buf,height
        result=visit(root,1)[0]
        if lengths is not None:
            lengths.update({key:len(buf) for key,(buf,_) in cache.items()})
        return result

    def trace_placement(self, trace, occurrence, bundle, bus, root, lengths, origin, left, right):
        # Re-observe only overlapping selected leaves on the same checked DSP
        # path. The observer cannot modify the buffers in the timeline mix.
        def walk(key,node_origin,lo,hi,scope):
            if not trace.overlaps(lo,hi):
                return
            asset=self.index[key]
            if asset['schemaVersion']==2:
                if trace.takes(bundle,key):
                    def capture(node,samples,node_scope):
                        trace.capture(occurrence,bundle,key,node,samples,node_origin,lo,hi,
                                      (*scope,*node_scope),bus)
                    render_recipe(asset['recipe'],self.library,_observe=capture)
            elif asset['kind']=='Soundscape':
                for i,t in enumerate(asset['tracks']):
                    child=t['sourceId']
                    placement=node_origin+24*t['offsetMs']
                    trim=24*t['trimStartMs']
                    end=lengths[child] if t['trimEndMs'] is None else 24*t['trimEndMs']
                    walk(child,placement-trim,max(lo,placement),
                         min(hi,placement+end-trim),(*scope,i))
        walk(root,origin,left,right,())


def render_asset(root_id, assets):
    return Bundle(assets).render(root_id)


def replay(s, *, trace: RenderTrace | None = None, signals=None):
    """Verify a serialized sequence and render its pinned 24 kHz PCM WAV.

    Optional signals observe begin(used), placement(event, at, samples), and
    final_busses(music, kit, room, output). Sample arrays are read-only; this
    lightweight observer never invokes the detailed node trace path.
    """
    require(isinstance(s,dict) and s.get('format')=='submediant.wiggle-sequence' and type(s.get('version')) is int and s['version']==1 and s.get('sampleRate')==RATE,'Unsupported sequence version')
    frames=integer(s['frames'],1,240*RATE,'frame count')
    used=integer(s['outputFrames'],1,frames,'output frame count')
    if trace is not None:
        trace.begin(used)
    if signals is not None:
        signals.begin(used)
    window=integer(s['roomWindowFrames'],1,10*RATE,'room window')
    preroll=integer(s['roomPrerollFrames'],0,10*RATE,'room preroll')
    dg=number(s['drumGain'],2,'drum gain')
    mg=number(s['masterGain'],2,'master gain')
    expected=s.get('expectedWavSha256')
    require(isinstance(expected,str) and re.fullmatch(r'[0-9a-f]{64}',expected),'Expected a WAV SHA-256 digest')
    assets,events=s['assets'],s['events']
    require(isinstance(assets,dict) and 1<=len(assets)<=128 and isinstance(events,list) and 1<=len(events)<=10000,'Invalid asset bundles or events')
    bundles={b:Bundle(values) for b,values in assets.items()}
    buses={b:np.zeros(frames,dtype=np.int32) for b in ('music','drums')}
    roots={}
    sizes={}
    for occurrence,e in enumerate(events):
        at=integer(e['offsetFrames'],0,frames-1,'event offset')
        bus,bundle,root=e['bus'],e['bundle'],e['rootId']
        require(bus in buses and bundle in bundles and isinstance(root,str),'Unknown event bus or bundle')
        key=(bundle,root)
        if key not in roots:
            lengths={} if trace is not None else None
            roots[key]=bundles[bundle].render(root,lengths=lengths)
            if trace is not None:
                sizes[key]=lengths
        values=roots[key]
        start=integer(e['trimStartFrames'],0,len(values)-1,'event trim start')
        end=len(values) if e['trimEndFrames'] is None else integer(e['trimEndFrames'],start+1,len(values),'event trim end')
        take=min(end-start,frames-at)
        mode=e['gainMode']
        require(mode in ('ratio','milli'),'Invalid event gain mode')
        gain=number(e['gain'],2 if mode=='ratio' else 2000,'event gain')
        part=values[start:start+take].astype(np.float64)*gain
        if mode=='milli':
            part/=1000
        contribution=js_round(part)
        buses[bus][at:at+take]+=contribution
        if signals is not None:
            contribution.setflags(write=False)
            signals.placement(e, at, contribution)
        if trace is not None and trace.overlaps(at,at+take):
            trace.events.append(dict(e,occurrence=occurrence,endFrame=at+take))
            if trace.focus is None or trace.focus[0]==bundle:
                bundles[bundle].trace_placement(trace,occurrence,bundle,bus,root,
                                                sizes[key],at-start,at,at+take)
    drums=buses['drums']
    if dg!=1:
        drums=js_round(drums.astype(np.float64)*dg)
    wet=np.zeros(frames,dtype=np.int32)
    room=s['roomRecipe']
    require(room.get('kind')=='filter','Room recipe must be a filter')
    require(normalize_recipe(room)==room,'Room recipe is not in canonical form')
    ports=[n['params'] for n in room['nodes'] if n['op']=='input']
    require(len(ports)==1 and window+preroll<=24*ports[0]['maxDurationMs'],'Room window exceeds VM input bound')
    port=ports[0]['name']
    for at in range(0,frames,window):
        start,stop=max(0,at-preroll),min(frames,at+window)
        observe=None
        if trace is not None and trace.takes('room','room') and trace.overlaps(at,stop):
            def observe(node,samples,scope):
                trace.capture(-1-at//window,'room','room',node,samples,start,at,stop,scope,'room')
        v=render_recipe(room,(),{port:drums[start:stop]},_observe=observe)
        wet[at:stop]=v[at-start:stop-start]
    pcm=js_round((buses['music'][:used]+drums[:used]+wet[:used]).astype(np.float64)*mg)
    require(np.min(pcm)>=-32768 and np.max(pcm)<=32767,'Mix exceeds signed 16-bit PCM')
    payload=pcm.astype('<i2').tobytes()
    header=struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(payload),b'WAVE',b'fmt ',16,1,1,RATE,RATE*2,2,16,b'data',len(payload))
    wav=header+payload
    require(digest(wav)==expected,'Rendered WAV SHA-256 mismatch')
    if trace is not None:
        trace.final_busses(music=buses['music'],drums=drums,room=wet,output=pcm)
    if signals is not None:
        observed={}
        for name,values in dict(music=buses['music'],kit=drums,room=wet,output=pcm).items():
            view=values[:used].view()
            view.setflags(write=False)
            observed[name]=view
        signals.final_busses(**observed)
    return wav


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sequence',type=Path)
    parser.add_argument('output',type=Path,nargs='?')
    args=parser.parse_args()
    wav=replay(json.loads(args.sequence.read_text(encoding='utf-8')))
    if args.output:
        args.output.write_bytes(wav)
    print(f'{args.sequence}: {digest(wav)}')


if __name__=='__main__':
    main()
