"""Instrument-specific drive stages around the shared weak-coupling receivers."""
import numpy as np
from .audio_component import AudioComponent,AudioBlock,BlockOptions,DeviceAudio
from .component_model import RATE,require
from .sympathetic_resonance import SympatheticResonance


def maximum(edges):
    value=peak=0.
    for _,direction,amount in sorted(edges):value+=direction*amount;peak=max(peak,value)
    return peak


class ResonanceDrive:
    """Adapter over an already resolved instrument, without a global registry."""
    def __init__(self,stage,bank,voices,kernel,tuning=None):
        self.stage,self.bank,self.voices,self.kernel,self.tuning=stage,bank,tuple(voices),kernel,tuning
    def prepare(self,notes,frames):
        state=self.bank.block_state(notes,frames);edges={v:[] for v in self.voices};end=0
        if self.stage in ('guitar-pre-electrical','ukulele-endpoint'):
            for note,modes,size in state['entries']:
                if self.stage=='guitar-pre-electrical':bound=sum(abs(m.velocity_coefficient) for m in modes)*note.velocity
                else:
                    bound=sum(abs(m.amplitude)*np.hypot(1,m.gamma/(2*np.pi*m.frequency)) for m in modes)*note.velocity*self.bank.definition.level.as_dsp_float()
                edges[note.voice].extend(((note.start_frame,1,bound),(note.start_frame+size,-1,bound)));end=max(end,note.start_frame+size)
            for e in state.get('handling_events',()):
                edges[e.voice].extend(((e.start,1,e.amplitude),(e.start+e.frames,-1,e.amplitude)));end=max(end,e.start+e.frames)
        else:
            for note in state['notes']:
                kernel=state['kernels'][note.pitch];bound=float(abs(kernel).max())*note.velocity
                edges[note.voice].extend(((note.start_frame,1,bound),(note.start_frame+len(kernel),-1,bound)));end=max(end,note.start_frame+len(kernel))
        return state,end,{v:maximum(e) for v,e in edges.items()},maximum([e for group in edges.values() for e in group])
    def window(self,state,first,last):
        if self.stage=='ukulele-endpoint':return {v:s for v,s in self.bank.window(state,first,last).outputs.items() if v!='out'}
        outputs={}
        for voice in self.voices:
            part=dict(state)
            if self.stage=='guitar-pre-electrical':
                part['drive_voice']=voice
                part['entries']=tuple(e for e in state['entries'] if e[0].voice==voice)
                if 'handling_events' in part:part['handling_events']=tuple(e for e in part['handling_events'] if e.voice==voice)
                outputs[voice]=self.bank.source_window(part,first,last)
            else:
                part['notes']=tuple(n for n in state['notes'] if n.voice==voice)
                outputs[voice]=self.bank.window(part,first,last).outputs['out']
        return outputs
    def validate(self,profile,controls,notes):
        require(profile.stage==self.stage,'Coupling observation stage mismatch')
        require(all(r.voice in self.voices and all(a.source in self.voices for a in r.routes) for r in profile.receivers),'Coupling route outside instrument inventory')
        if self.tuning is None:return
        # Availability is explicit and persistent; note-off never reopens a string.
        for r in profile.receivers:
            opened=r.initially_open;start=0;intervals=[]
            for c in sorted((c for c in controls if c.voice==r.voice),key=lambda c:c.frame):
                if opened:intervals.append((start,c.frame+profile.mute_frames))
                opened=c.open;start=c.frame
            if opened:intervals.append((start,RATE*94+1))
            opening=self.tuning[int(r.voice[7:])-1]
            for note in notes:
                if note.voice==r.voice and note.pitch!=opening:
                    require(not any(a<note.end_frame and b>note.start_frame for a,b in intervals),'Open receiver contradicts fretted note; explicitly mute before fretting')


class ResonantInstrument(AudioComponent):
    """Prepared offline timeline with canonical, bounded evaluation windows.

    Notes and availability controls are fixed before playback. Caller block
    sizes partition delivery, not source/FIR arithmetic or receiver advancement.
    """
    implementation_id='submediant.observation-resonant-instrument-v2'
    def __init__(self,dry,drive,profile,controls,engine):
        self.dry,self.drive,self.profile,self.controls,self.engine=dry,drive,profile,tuple(controls),engine
    def block_state(self,notes,frames):
        self.engine.plan(self.profile,self.controls,frames);self.drive.validate(self.profile,self.controls,notes)
        state={}
        try:
            source,end,bounds,dry_bound=self.drive.prepare(notes,frames);state['source']=source
            kernel=self.drive.kernel;require(end+self.profile.tail_frames+len(kernel)-1<=frames,'Output truncates sympathetic/downstream tail')
            wet_bound=sum(r.gain*sum(a.weight*bounds[a.source] for a in r.routes) for r in self.profile.receivers)
            require((dry_bound+wet_bound)*sum(abs(kernel))<.98,'Combined dry/sympathetic headroom exceeded')
            state['dry']=self.dry.block_state(notes,frames);state['engine']=self.engine.state(self.profile,self.controls,frames)
            state['history']=np.zeros(len(kernel)-1)
            state.update(cursor=0,frames=frames,notes=tuple(notes),tile=None,quantum=2048)
            return state
        except BaseException:self.release_block_state(state);raise
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Resonant instrument has no external audio inputs')
        require(block.start==state['cursor'] and block.total==state['frames'],'Nonsequential resonant blocks')
        outputs={};cursor=block.start
        while cursor<block.end:
            tile=state['tile']
            if tile is None or cursor==state['tile_block'].end:
                # Always anchor at the previous canonical boundary, including
                # a partial final tile. Long FIR dot reductions can otherwise
                # round differently for different caller window lengths.
                window=AudioBlock(cursor,min(state['quantum'],state['frames']-cursor),state['frames'])
                tile=self._process_window(state['notes'],{},window,state)
                state['tile'],state['tile_block']=tile,window
            window=state['tile_block'];stop=min(block.end,window.end)
            for port,values in tile.outputs.items():
                if port not in outputs:outputs[port]=np.zeros(block.frames)
                outputs[port][cursor-block.start:stop-block.start]=values[cursor-window.start:stop-window.start]
            cursor=stop
        state['cursor']=block.end
        return DeviceAudio(outputs,{})
    def _process_window(self,notes,inputs,block,state):
        require(not inputs,'Resonant instrument has no external audio inputs')
        if self.drive.stage=='guitar-pre-electrical':
            start=max(0,block.start-127);source=self.drive.bank.source_window(state['source'],start,block.end)
            if len(source)<128:source=np.pad(source,(0,128-len(source)))
            dry=np.convolve(source,self.drive.kernel)[block.start-start:block.end-start]
        elif self.drive.stage=='ukulele-endpoint':
            kernel=self.drive.kernel;start=max(0,block.start-len(kernel)+1)
            source=self.drive.bank.window(state['source'],start,block.end).outputs['out']
            if len(source)<len(kernel):source=np.pad(source,(0,len(kernel)-len(source)))
            dry=np.convolve(source,kernel)[block.start-start:block.end-start]
        else:dry=self.dry.process_block(notes,{},block,state['dry']).outputs['out']
        drives=self.drive.window(state['source'],block.start,block.end)
        limit=self.engine.options.max_block_frames
        if block.frames<=limit:receivers=self.engine.advance(state['engine'],drives,block.start)
        else:
            # Receiver step limits do not change the canonical source/FIR
            # windows or their lookback budget. Controls remain sample-scoped.
            pieces={}
            for first in range(block.start,block.end,limit):
                last=min(block.end,first+limit)
                part=self.engine.advance(state['engine'],{v:s[first-block.start:last-block.start] for v,s in drives.items()},first)
                for voice,values in part.items():pieces.setdefault(voice,[]).append(values)
            receivers={v:np.concatenate(parts) for v,parts in pieces.items()}
        wet=sum(receivers.values(),np.zeros(block.frames))
        kernel=self.drive.kernel;history=state['history'];joined=np.r_[history,wet]
        if len(joined)<len(kernel):joined=np.pad(joined,(0,len(kernel)-len(joined)))
        observed=np.convolve(joined,kernel)[len(history):len(history)+block.frames]
        if len(history):state['history']=np.r_[history,wet][-len(history):]
        output=dry+observed
        require(np.isfinite(output).all() and np.max(abs(output),initial=0)<1,'Sympathetic output exceeds headroom')
        return DeviceAudio(dict(out=output,dry=dry,sympathetic=observed,**{'receiver-'+v:s for v,s in receivers.items()}),{})
    def process(self,notes,inputs,frames):
        values={}
        for block in self.audio_blocks(notes,inputs,frames,BlockOptions(2048)):
            for name,signal in block.outputs.items():values.setdefault(name,[]).append(signal)
        return DeviceAudio({name:np.concatenate(parts) for name,parts in values.items()},{})
    def release_block_state(self,state):
        if 'source' in state:self.drive.bank.release_block_state(state.pop('source'))
        if 'dry' in state:self.dry.release_block_state(state.pop('dry'))
        state.clear()
