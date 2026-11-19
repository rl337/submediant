"""Logical monitoring groups for Wiggle's song phrases and seven kit voices.

These scope taps are not exported stems. Final clipping, bus gain, room effects
and summation belong to the actual timeline mixer, not these group previews.
"""

from dataclasses import dataclass
import re

import numpy as np

from .trace import NodeTrace, RenderTrace


_MUSIC = {
    'music/lead': 'Lead voice',
    'music/reply': 'Plucked voice',
    'music/harmony': 'Harmony voice',
    'music/bass': 'Bass voice',
    'music/other': 'Other phrase voices',
}
_DRUMS = {
    'deep-hull-kick': ('drum/kick', 'Kick'),
    'parade-snare': ('drum/snare', 'Snare'),
    'kit-high-tom': ('drum/high-tom', 'High tom'),
    'kit-low-tom': ('drum/low-tom', 'Low tom'),
    'kit-hat-closed': ('drum/closed-hat', 'Closed hat'),
    'kit-hat-open': ('drum/open-hat', 'Open hat'),
    'kit-crash': ('drum/crash', 'Crash cymbal'),
}
_STAGE = {
    'sine': 'Sine oscillator', 'triangle': 'Triangle oscillator',
    'square': 'Square oscillator', 'sawtooth': 'Sawtooth oscillator',
    'noise': 'Noise source', 'envelope': 'Envelope', 'transport': 'Transport',
    'delay': 'Delay', 'lowpass': 'Low-pass filter', 'gain': 'Gain',
    'mix': 'Mixer', 'multiply': 'Modulator', 'split3': 'Signal split',
    'tune': 'Tuning', 'filter': 'Filter', 'input': 'Input',
}
_BRANCH = re.compile(r'(n\d+)[a-z]\Z')
_PUBLISHED_GENERATORS = ('square','sine','triangle','sawtooth','noise')


@dataclass(frozen=True)
class InstrumentGroup:
    key: str
    label: str
    kind: str
    start_frame: int
    samples: np.ndarray
    node_labels: tuple[str, ...]
    nodes: tuple[NodeTrace, ...]
    settings: tuple[dict, ...] = ()

    def _clip(self, frame, end):
        lo = max(0,frame-self.start_frame)
        hi = min(len(self.samples),end-self.start_frame)
        return self.samples[lo:hi] if lo < hi else self.samples[0:0]

    def peak(self, frame, end):
        """Unnormalized absolute sample peak over a half-open frame window."""
        return int(np.abs(self._clip(frame,end).astype(np.int64)).max(initial=0))

    def active_nodes(self, frame, end, limit=4):
        """Strongest actual node spans overlapping this interval."""
        scored=[]
        for i,n in enumerate(self.nodes):
            lo=max(frame,n.start_frame)-n.start_frame
            hi=min(end,n.start_frame+len(n.samples))-n.start_frame
            if hi > lo:
                peak=int(np.abs(n.samples[lo:hi]).max(initial=0))
                if peak:
                    scored.append((-peak,i,n))
        return tuple(n for _,_,n in sorted(scored)[:limit])


def _voice_role(nodes, prefix):
    """Reconstruct the published harmony compiler voice tag from its topology.

    Unknown graphs are deliberately left unclassified. The role map depends on
    graph shape and published parameter signatures, not a frequency heuristic.
    """
    osc=nodes.get(prefix+'s')
    env=nodes.get(prefix+'e')
    if not osc or osc['op'] not in _PUBLISHED_GENERATORS or not env or env['op']!='envelope':
        return 'music/other'
    f=nodes.get(prefix+'f',{})
    q=nodes.get(prefix+'q',{})
    z=nodes.get(prefix+'z',{})
    m=nodes.get(prefix+'m',{})
    h=nodes.get(prefix+'h',{})
    source=env.get('inputs',{}).get('in')
    op=osc['op']
    duration=osc.get('params',{}).get('durationMs',0)
    attack,release=(env.get('params',{}).get(k) for k in ('attackMs','releaseMs'))

    def envelope(a,r):
        return (attack,release)==(min(a,int(duration*.27+.5)),min(r,int(duration*.66+.5)))

    if source==prefix+'m' and m.get('op')=='mix':
        inputs=set(m.get('inputs',{}).values())
        if op=='triangle' and q.get('op')=='sawtooth' and f.get('op')=='lowpass' and inputs=={prefix+'s',prefix+'f'}:
            if f.get('params',{}).get('alphaMilli')==180 and f.get('inputs',{}).get('in')==prefix+'q' and (envelope(32,72) or envelope(5,15)):
                return 'music/lead'
        if op=='triangle' and q.get('op')=='sine' and f.get('op')=='sine' and inputs=={prefix+'s',prefix+'q',prefix+'f'} and (envelope(24,90) or envelope(5,15)):
            return 'music/lead'
        if op=='triangle' and z.get('op')=='envelope' and z.get('inputs',{}).get('in')==prefix+'q' and inputs=={prefix+'s',prefix+'z'}:
            if q.get('op')=='sine' and envelope(3,42):
                return 'music/lead'
            if q.get('op')=='square' and envelope(21,135):
                return 'music/reply'
        if op=='sine' and h.get('op')=='sine' and inputs=={prefix+'s',prefix+'h'} and envelope(9,215):
            return 'music/lead'
    if source==prefix+'f' and op=='square' and f.get('op')=='lowpass' and f.get('inputs',{}).get('in')==prefix+'s':
        alpha=f.get('params',{}).get('alphaMilli')
        if alpha==105 and envelope(15,80):
            return 'music/harmony'
        if alpha==210 and envelope(3,22):
            return 'music/lead'
    if source==prefix+'s' and ((op=='triangle' and envelope(6,44)) or (op=='sine' and envelope(22,138))):
        return 'music/bass'
    return 'music/other'


def instrument_groups(sequence: dict, trace: RenderTrace) -> list[InstrumentGroup]:
    """Group source traces by verified compiler voice or named kit component.

    Pass an unfocused `RenderTrace` covering the excerpt. A focused trace
    yields only matching source contributions. Music taps are each voice's
    actual post-envelope / onset-delay signal before phrase mixing. Drum
    taps show actual named module output before rack mixing. Display gain
    is applied from the placement chain; grouped PCM is a monitor, not a stem.
    """
    start,stop=trace.start_frame,trace.stop_frame
    if stop is None or not trace.signals:
        raise ValueError('Render the trace before grouping instruments')
    assets={(b,a['id']):a for b,bundle in sequence['assets'].items() for a in bundle}
    graphs={key:{n['id']:n for n in a['recipe']['nodes']} for key,a in assets.items() if 'recipe' in a}
    events={t['occurrence']:t for t in trace.events}
    names={**_MUSIC,**dict(_DRUMS.values())}
    active={k:[] for k in names}
    labels={k:set() for k in names}
    samples={k:np.zeros(stop-start,dtype=np.int64) for k in names}
    roles={}
    settings={}

    for key,graph in graphs.items():
        if key[1] in _DRUMS:
            group=_DRUMS[key[1]][0]
            labels[group].update(_STAGE.get(n['op'],n['op']) for n in graph.values())
            settings.setdefault(group,tuple(graph.values()))
        elif key[1].startswith('harmony-phrase-'):
            for node in graph.values():
                matched=_BRANCH.fullmatch(node['id'])
                if not matched:
                    continue
                prefix=matched.group(1)
                if (key,prefix) not in roles:
                    roles[key,prefix]=_voice_role(graph,prefix)
                group=roles[key,prefix]
                labels[group].add(_STAGE.get(node['op'],node['op']))

    for n in trace.nodes:
        if n.occurrence not in events or n.bus not in ('music','drums'):
            continue
        key=(n.bundle,n.asset)
        if key not in graphs:
            continue
        graph=graphs[key]
        nid=n.node['id']
        if n.bus=='drums':
            if n.asset not in _DRUMS:
                continue
            group=_DRUMS[n.asset][0]
            output=assets[key]['recipe']['output']
        else:
            match=_BRANCH.fullmatch(nid)
            if not match or not n.asset.startswith('harmony-phrase-'):
                continue
            prefix=match.group(1)
            group=roles.get((key,prefix),'music/other')
            output=prefix+'d' if prefix+'d' in graph else prefix+'e'
        # Do not confuse a nested reusable filter node with a top-level one
        # reusing the same ID. Its traces remain part of the detailed graph.
        if any(isinstance(item,str) for item in n.scope):
            continue
        active[group].append(n)
        if nid==output:
            event=events[n.occurrence]
            gain=event['gain']/(1000 if event['gainMode']=='milli' else 1)
            current=assets[n.bundle,event['rootId']]
            for child_index in n.scope:
                track=current['tracks'][child_index]
                gain*=track['gainMilli']/1000
                current=assets[n.bundle,track['sourceId']]
            if n.bus=='drums':
                gain*=sequence.get('drumGain',1)
            offset=n.start_frame-start
            value=n.samples.astype(np.float64)*gain
            samples[group][offset:offset+len(value)]+=np.floor(value+.5).astype(np.int64)

    result=[]
    for key,label in names.items():
        if key=='music/other' and not active[key]:
            continue
        pcm=samples[key].astype(np.int32)
        pcm.setflags(write=False)
        result.append(InstrumentGroup(key,label,key.split('/')[0],start,pcm,
                                      tuple(sorted(labels[key])),tuple(active[key]),settings.get(key,())))
    return result
