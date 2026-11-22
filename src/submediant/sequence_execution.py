"""One authoritative typed timeline mixer for compatible studio performances."""
import struct

import numpy as np

from .song_model import SongData, Bus
from .studio_instruments import InstrumentRack, GraphEffect
from .wire_format import RATE, digest, integer, js_round, require


class SequenceMixer:
    """Own the imported placement, drum-gain, and master rounding semantics."""
    def drums(self,samples,gain):
        return js_round(samples.astype(np.float64)*gain) if gain!=1 else samples

    def master(self,music,drums,room,gain):
        return js_round((music+drums+room).astype(np.float64)*gain)


class SequenceRenderer:
    def __init__(self,instruments: InstrumentRack,effects: GraphEffect,mixer: SequenceMixer):
        self.instruments,self.effects,self.mixer=instruments,effects,mixer

    def render(self,song: SongData,*,trace=None,signals=None):
        return self._render(song,trace=trace,signals=signals,verify=True)

    def render_candidate(self,song: SongData):
        """Offline authoring only: compute a fresh pin for an explicitly unpinned draft.

        Normal execution never calls this path. A zero digest cannot be exported
        successfully by render(), and an approved pin cannot bypass verification.
        """
        require(song.expected_wav_sha256=='0'*64,'Candidate must have an explicit unpinned draft digest')
        return self._render(song,verify=False)

    def _render(self,song: SongData,*,trace=None,signals=None,verify=True):
        used=song.output_frames
        if trace is not None: trace.begin(used)
        if signals is not None: signals.begin(used)
        buses={bus:np.zeros(song.frames,dtype=np.int32) for bus in Bus}
        roots,sizes={},{}
        for occurrence,event in enumerate(song.events):
            source=event.source;bundle=song.bundles[source.bundle]
            key=(source.bundle,source.asset)
            if key not in roots:
                lengths={} if trace is not None else None
                roots[key]=self.instruments.render(bundle,source.asset,lengths=lengths)
                if trace is not None: sizes[key]=lengths
            values=roots[key]
            start=integer(event.trim_start_frames,0,len(values)-1,'event trim start')
            end=len(values) if event.trim_end_frames is None else integer(event.trim_end_frames,start+1,len(values),'event trim end')
            take=min(end-start,song.frames-event.offset_frames)
            contribution=event.gain.apply(values[start:start+take])
            buses[source.bus][event.offset_frames:event.offset_frames+take]+=contribution
            if signals is not None:
                contribution.setflags(write=False)
                signals.placement(event.to_wire(),event.offset_frames,contribution)
            if trace is not None and trace.overlaps(event.offset_frames,event.offset_frames+take):
                trace.events.append(dict(event.to_wire(),occurrence=occurrence,endFrame=event.offset_frames+take))
                if trace.focus is None or trace.focus[0]==source.bundle:
                    self.instruments.trace_placement(bundle,trace,occurrence,source.bundle,source.bus.value,source.asset,
                        sizes[key],event.offset_frames-start,event.offset_frames,event.offset_frames+take)
        drums=self.mixer.drums(buses[Bus.DRUMS],song.drum_gain)
        wet=np.zeros(song.frames,dtype=np.int32)
        room=song.room
        for at in range(0,song.frames,room.window_frames):
            start,stop=max(0,at-room.preroll_frames),min(song.frames,at+room.window_frames)
            observe=None
            if trace is not None and trace.takes('room','room') and trace.overlaps(at,stop):
                def observe(node,samples,scope):
                    trace.capture(-1-at//room.window_frames,'room','room',node,samples,start,at,stop,scope,'room')
            values=self.effects.render(room.recipe,{room.input_port:drums[start:stop]},observe)
            wet[at:stop]=values[at-start:stop-start]
        pcm=self.mixer.master(buses[Bus.MUSIC][:used],drums[:used],wet[:used],song.master_gain)
        require(np.min(pcm)>=-32768 and np.max(pcm)<=32767,'Mix exceeds signed 16-bit PCM')
        payload=pcm.astype('<i2').tobytes()
        header=struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(payload),b'WAVE',b'fmt ',16,1,1,RATE,RATE*2,2,16,b'data',len(payload))
        wav=header+payload
        if verify: require(digest(wav)==song.expected_wav_sha256,'Rendered WAV SHA-256 mismatch')
        if trace is not None:
            trace.final_busses(music=buses[Bus.MUSIC],drums=drums,room=wet,output=pcm)
        if signals is not None:
            observed={}
            for name,values in dict(music=buses[Bus.MUSIC],kit=drums,room=wet,output=pcm).items():
                view=values[:used].view();view.setflags(write=False);observed[name]=view
            signals.final_busses(**observed)
        return wav
