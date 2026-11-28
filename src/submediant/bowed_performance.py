"""Bowed technique, physical-string assignment and pre-DSP phrase interpretation."""
from dataclasses import dataclass,field,replace
from enum import Enum
from .component_model import identifier,number,require,record,RATE,identity,typed_tuple,integer,MAX_FRAMES
from .performance_model import Note,ResolvedPerformanceEvent
from .bowed_plan import StrokeGesture,StringEvent,TransitionSchedule,TransitionKind,Vibrato
from .bowed_controls import SpectralColorCurve,ContactDriveCurve,ResolvedControlCurve
from .bowed_amplitude import BowAmplitudeShape,ResolvedBowAmplitude
from .phrase_directions import BeatClock,DirectionProfile,InterpretationTrace,PerformanceMode,PerformanceOptions
from .family_expression import AttackPerformer,ExpressionEvaluator,FamilyExpressionOptions,FrameDirection
from .ranged_values import FixedRange,RangedNumber

PRESSURE=FixedRange(0,1,3,3)
COLOR=FixedRange(-12,12,1,3,'dB')

class Excitation(Enum):
    ARCO='arco'
    PIZZICATO='pizzicato'

class BowStyle(Enum):
    DETACHE='detache'
    SLUR='slur'
    SAUTILLE='sautille'

class BowDirection(Enum):
    UP='up'
    DOWN='down'


@dataclass(frozen=True)
class BowTechnique:
    """Authored bow selection and articulation for a BowedNote.

    Optional string/stroke IDs coordinate assignment and shared gestures.
    Excitation, style, and direction use enums from ``submediant.bowed_performance``.
    Pressure/color are ranged controls; amplitude, color, and contact curves shape
    one stroke. The performance interpreter resolves these before DSP execution."""
    string: str|None=None
    stroke: str|None=None
    excitation: Excitation=Excitation.ARCO
    style: BowStyle=BowStyle.DETACHE
    direction: BowDirection=BowDirection.DOWN
    pressure: RangedNumber=.6
    color: RangedNumber=0
    vibrato: Vibrato|None=None
    amplitude: BowAmplitudeShape|None=None
    color_curve: SpectralColorCurve|None=None
    contact_curve: ContactDriveCurve|None=None
    def __post_init__(self):
        for id_ in (self.string,self.stroke):
            if id_ is not None: identifier(id_)
        require(isinstance(self.excitation,Excitation) and isinstance(self.style,BowStyle) and isinstance(self.direction,BowDirection),'Invalid bow gesture')
        require(self.vibrato is None or isinstance(self.vibrato,Vibrato),'Invalid vibrato')
        require(self.amplitude is None or isinstance(self.amplitude,BowAmplitudeShape),'Invalid amplitude shape')
        require(self.color_curve is None or isinstance(self.color_curve,SpectralColorCurve),'Expected spectral color curve')
        require(self.contact_curve is None or isinstance(self.contact_curve,ContactDriveCurve),'Expected contact drive curve')
        require(self.excitation is Excitation.ARCO or self.color_curve is None and self.contact_curve is None,'Pizzicato cannot declare bow controls')
        require(self.excitation is Excitation.ARCO or self.stroke is None and self.amplitude is None,'Pizzicato cannot declare a bow stroke/amplitude shape')
        require(self.style is not BowStyle.SLUR or self.stroke is not None,'A slur requires a stroke group')
        require(self.excitation is Excitation.ARCO or self.style is BowStyle.DETACHE,'Pizzicato does not take a bow style')
        object.__setattr__(self,'pressure',PRESSURE.from_dsp(self.pressure));object.__setattr__(self,'color',COLOR.from_dsp(self.color))
    @classmethod
    def from_dict(cls,data):
        record(data,(),('string','stroke','excitation','style','direction','pressure','color','vibrato','amplitude','colorCurve','contactCurve'))
        vib=data.get('vibrato')
        if vib is not None:
            record(vib,('depthCents','rateHz','startFraction'))
            vib=Vibrato(vib['depthCents'],vib['rateHz'],vib['startFraction'])
        return cls(data.get('string'),data.get('stroke'),Excitation(data.get('excitation','arco')),BowStyle(data.get('style','detache')),BowDirection(data.get('direction','down')),data.get('pressure',.6),data.get('color',0),vib,BowAmplitudeShape.from_dict(data['amplitude']) if 'amplitude' in data else None,SpectralColorCurve.from_dict(data['colorCurve']) if 'colorCurve' in data else None,ContactDriveCurve.from_dict(data['contactCurve']) if 'contactCurve' in data else None)


@dataclass(frozen=True)
class BowedNote(Note):
    """A pitched Note with keyword-only BowTechnique; requires a compatible bowed instrument."""
    bow: BowTechnique=field(default_factory=BowTechnique,kw_only=True)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.bow,BowTechnique),'Expected typed bow technique')


@dataclass(frozen=True)
class BowedDirectionVoicing:
    profile: DirectionProfile
    pressure_delta: float
    color_delta: float
    roughness: float
    vibrato_depth: float
    bloom: float
    def __post_init__(self):
        require(isinstance(self.profile,DirectionProfile),'Invalid direction voicing')
        for name,lo,hi in (('pressure_delta',-.5,.5),('color_delta',-6,6),('roughness',0,.2),('vibrato_depth',0,30),('bloom',0,.3)):
            number(getattr(self,name),lo,hi,name)


@dataclass(frozen=True)
class BowedInterpretationOptions:
    performance_mode: PerformanceMode|None=field(default=None,kw_only=True)
    amplitude_shape: BowAmplitudeShape=field(default_factory=BowAmplitudeShape.shaped,kw_only=True)
    color_curve: SpectralColorCurve=field(default_factory=lambda:SpectralColorCurve.constant(0),kw_only=True)
    contact_curve: ContactDriveCurve=field(default_factory=lambda:ContactDriveCurve.constant(1),kw_only=True)
    directions: tuple[BowedDirectionVoicing,...]=(
        BowedDirectionVoicing(DirectionProfile.AWKWARD,-.12,-3,0,14,.18),
        BowedDirectionVoicing(DirectionProfile.GOAT,.18,2,.06,8,.06))
    def __post_init__(self):
        require(isinstance(self.directions,(tuple,list)) and len(self.directions)==2 and all(isinstance(d,BowedDirectionVoicing) for d in self.directions),'Expected complete typed direction profiles')
        object.__setattr__(self,'directions',tuple(self.directions))
        require(self.performance_mode is None or isinstance(self.performance_mode,PerformanceMode),'Expected typed performance mode')
        require(isinstance(self.amplitude_shape,BowAmplitudeShape),'Expected typed amplitude shape')
        require(isinstance(self.color_curve,SpectralColorCurve) and isinstance(self.contact_curve,ContactDriveCurve),'Expected typed default bow controls')
        require({d.profile for d in self.directions}==set(DirectionProfile),'Incomplete/duplicate direction profiles')


@dataclass(frozen=True)
class PerformanceContour:
    phrase: str
    start: int
    stop: int
    ramp: int
    pressure_delta: float
    color_delta: float
    roughness: float
    vibrato_depth: float
    bloom: float
    intensity: float=1
    def __post_init__(self):
        number(self.intensity,0,1,'contour intensity')
        identifier(self.phrase);integer(self.start,0,MAX_FRAMES-1,'contour start');integer(self.stop,self.start+1,MAX_FRAMES,'contour stop');integer(self.ramp,0,MAX_FRAMES,'contour ramp')
        for name,lo,hi in (('pressure_delta',-.5,.5),('color_delta',-6,6),('roughness',0,.2),('vibrato_depth',0,30),('bloom',0,.3)):number(getattr(self,name),lo,hi,name)
    def weight(self,frames):
        import numpy as np
        inside=(frames>=self.start)&(frames<self.stop)
        if not self.ramp: return inside.astype(float)
        u=np.clip(np.minimum(frames-self.start,self.stop-frames)/self.ramp,0,1)
        return u*u*(3-2*u)*inside


@dataclass(frozen=True)
class PerformedBowedNote(BowedNote,ResolvedPerformanceEvent):
    contours: tuple[PerformanceContour,...]=field(default=(),kw_only=True)
    mode_contour: PerformanceContour|None=field(default=None,kw_only=True)
    linked_from: str|None=field(default=None,kw_only=True)
    linked_to: str|None=field(default=None,kw_only=True)
    crossing_from: bool=field(default=False,kw_only=True)
    crossing_to: bool=field(default=False,kw_only=True)
    amplitude: ResolvedBowAmplitude|None=field(default=None,kw_only=True)
    gesture: StrokeGesture|None=field(default=None,kw_only=True)
    string_event: StringEvent|None=field(default=None,kw_only=True)
    incoming_transition: TransitionSchedule|None=field(default=None,kw_only=True)
    outgoing_transition: TransitionSchedule|None=field(default=None,kw_only=True)
    def __post_init__(self):
        super().__post_init__();typed_tuple(self,'contours',PerformanceContour)
        for name,kind in (('mode_contour',PerformanceContour),('gesture',StrokeGesture),('string_event',StringEvent),('incoming_transition',TransitionSchedule),('outgoing_transition',TransitionSchedule),('amplitude',ResolvedBowAmplitude)):
            require(getattr(self,name) is None or isinstance(getattr(self,name),kind),'Invalid resolved '+name)
        require(type(self.crossing_from) is bool and type(self.crossing_to) is bool,'Invalid crossing flags')
        for value in (self.linked_from,self.linked_to):
            if value is not None:identifier(value)


class BowedPerformer:
    implementation_id='submediant.bowed-interpretation-v4'
    def __init__(self,options: BowedInterpretationOptions): self.options=replace(options,performance_mode=options.performance_mode or PerformanceMode.NORMAL)
    def resolve(self,definition,notes,phrases,clock):
        return self.resolve_plan(definition,notes,phrases,clock).notes
    def resolve_plan(self,definition,notes,phrases,clock):
        strings={s.id:s for s in definition.strings};selected=[]
        mode=self.options.performance_mode
        automatic=mode is not PerformanceMode.NON_EXPRESSIVE
        default_amplitude=self.options.amplitude_shape if automatic else BowAmplitudeShape.flat()
        default_color=self.options.color_curve if automatic else SpectralColorCurve.constant(0)
        default_contact=self.options.contact_curve if automatic else ContactDriveCurve.constant(1)
        baseline_profile=DirectionProfile.AWKWARD if mode is PerformanceMode.AWKWARD else DirectionProfile.GOAT if mode is PerformanceMode.GOAT else None
        baseline_voicing=next((v for v in self.options.directions if v.profile is baseline_profile),None)
        require(not any(isinstance(n,PerformedBowedNote) for n in notes),'Performance has already been interpreted')
        for n in notes:
            require(n.slide_from is None,'Bowed slides require explicit pitch bend data')
            bow=n.bow if isinstance(n,BowedNote) else BowTechnique()
            choices=[s for s in definition.strings if s.open_pitch.as_int()<=n.pitch<=s.open_pitch.as_int()+24]
            string=bow.string or (n.voice if n.voice in strings else choices[-1].id if choices else None)
            require(string in strings and strings[string] in choices,'Unplayable cello string assignment')
            require(not (n.pitch==strings[string].open_pitch.as_int() and bow.vibrato and bow.vibrato.depth_cents),'Open strings cannot use finger vibrato')
            contours=[]
            for p in (phrases if automatic else ()):
                lo,hi=clock.frame(p.start_beat),clock.frame(p.end_beat)
                if hi<=n.start_frame or lo>=n.end_frame: continue
                amount=p.intensity.as_dsp_float()
                voicing=next(v for v in self.options.directions if v.profile is p.profile)
                values=tuple(getattr(voicing,k)*amount for k in ('pressure_delta','color_delta','roughness','vibrato_depth','bloom'))
                contours.append(PerformanceContour(p.id,lo,hi,clock.frame(p.ramp_beats),*values,intensity=amount))
            selected.append(PerformedBowedNote(n.id,n.start_frame,n.duration_frames,n.pitch,n.velocity,n.voice,n.slide_from,n.bends,n.finger_lift,bow=replace(bow,string=string),contours=tuple(contours)))
        by_string={s:sorted((n for n in selected if n.bow.string==s),key=lambda n:n.start_frame) for s in strings}
        links={}
        for ns in by_string.values():
            for i,n in enumerate(ns):
                prior=ns[i-1] if i else None;nxt=ns[i+1] if i+1<len(ns) else None
                require(prior is None or prior.end_frame<=n.start_frame,'Physical string assignments overlap')
                continuous=lambda a,b:bool(a and b and a.end_frame==b.start_frame and a.bow.excitation is b.bow.excitation is Excitation.ARCO and a.bow.style is not BowStyle.SAUTILLE and b.bow.style is not BowStyle.SAUTILLE)
                links[n.id]=(prior.id if continuous(prior,n) else None,nxt.id if continuous(n,nxt) else None)
        # Logical voice continuity may cross physical strings. Each string keeps
        # its own oscillator; a short energy handoff does not become a slide.
        crossings={n.id:[False,False] for n in selected}
        for voice in {n.voice for n in selected}:
            line=sorted((n for n in selected if n.voice==voice),key=lambda n:n.start_frame)
            for a,b in zip(line,line[1:]):
                if continuous(a,b) and a.bow.string!=b.bow.string:
                    links[a.id]=(links[a.id][0],b.id);links[b.id]=(a.id,links[b.id][1])
                    crossings[a.id][1]=True;crossings[b.id][0]=True
        self.validate_strokes(selected,tuple(strings))
        envelopes={};gestures={};groups={}
        for n in selected:
            if n.bow.excitation is Excitation.ARCO:
                key=('stroke',n.bow.stroke) if n.bow.stroke else ('note',n.id)
                groups.setdefault(key,[]).append(n)
        for key,ns in groups.items():
            explicit=[n.bow.amplitude for n in ns if n.bow.amplitude is not None]
            require(not explicit or all(s==explicit[0] for s in explicit),'Conflicting amplitude shapes in a shared stroke')
            shape=explicit[0] if explicit else default_amplitude
            envelope=ResolvedBowAmplitude(min(n.start_frame for n in ns),max(n.end_frame for n in ns),shape)
            def chosen(name,default):
                values=[getattr(n.bow,name) for n in ns if getattr(n.bow,name) is not None]
                require(not values or all(v==values[0] for v in values),'Conflicting '+name+' in a shared stroke')
                return values[0] if values else default
            gesture=StrokeGesture(identity(key),envelope.start,envelope.stop,ns[0].bow.direction.value,envelope,ResolvedControlCurve(envelope.start,envelope.stop,chosen('color_curve',default_color)),ResolvedControlCurve(envelope.start,envelope.stop,chosen('contact_curve',default_contact)))
            for n in ns: envelopes[n.id]=envelope;gestures[n.id]=gesture
        transitions={}
        for n in selected:
            if links[n.id][0]:
                transitions[n.id]=TransitionSchedule(links[n.id][0],n.id,n.start_frame,n.start_frame+216,TransitionKind.CROSS_STRING if crossings[n.id][0] else TransitionKind.SAME_STRING)
        def baseline(n):
            if baseline_voicing is None:return None
            g=gestures.get(n.id);start=g.start if g else n.start_frame;stop=g.stop if g else n.end_frame
            v=baseline_voicing
            return PerformanceContour('mode-default',start,stop,0,v.pressure_delta,v.color_delta,v.roughness,v.vibrato_depth,v.bloom)
        resolved=tuple(replace(n,mode_contour=baseline(n),gesture=gestures.get(n.id),string_event=StringEvent(n.id,n.bow.string,n.start_frame,n.end_frame,n.pitch,gestures[n.id].id if n.id in gestures else None,n.bends,n.bow.vibrato),incoming_transition=transitions.get(n.id),outgoing_transition=transitions.get(links[n.id][1]),linked_from=links[n.id][0],linked_to=links[n.id][1],crossing_from=crossings[n.id][0],crossing_to=crossings[n.id][1],amplitude=envelopes.get(n.id)) for n in selected)
        return BowedPerformancePlan.from_notes(resolved)
    @staticmethod
    def validate_strokes(notes,strings):
        groups={}
        for n in notes:
            if n.bow.excitation is not Excitation.ARCO: continue
            active=[m for m in notes if m.bow.excitation is Excitation.ARCO and m.start_frame<=n.start_frame<m.end_frame]
            require(len(active)<=2,'This bowed renderer supports at most two simultaneous strings')
            if len(active)==2:
                a,b=active;require(abs(strings.index(a.bow.string)-strings.index(b.bow.string))==1,'Double stops require adjacent strings')
                require(a.bow.stroke is not None and a.bow.stroke==b.bow.stroke,'A double stop requires an explicit shared stroke')
            if n.bow.stroke: groups.setdefault(n.bow.stroke,[]).append(n)
        for ns in groups.values():
            ns=sorted(ns,key=lambda n:n.start_frame)
            require(len({n.bow.direction for n in ns})==1,'A shared stroke cannot reverse direction')
            end=ns[0].end_frame
            for n in ns[1:]:
                require(n.start_frame<=end,'A shared stroke cannot bridge a written rest');end=max(end,n.end_frame)


class PerformanceInterpreter:
    implementation_id='submediant.phrase-interpreter-v2'
    def __init__(self,bowed: BowedPerformer,attacks: AttackPerformer=None,options: PerformanceOptions=None):
        self.bowed=bowed
        self.attacks=attacks or AttackPerformer(ExpressionEvaluator(FamilyExpressionOptions()))
        self.options=options or PerformanceOptions(bowed.options.performance_mode)
        require(self.options.mode is bowed.options.performance_mode,'Conflicting performance modes')
    @property
    def interpretation_identity(self):
        return (self.implementation_id,self.bowed.implementation_id,identity(self.bowed.options),*self.attacks.interpretation_identity,identity(self.options))
    def resolve(self,song,definition,part):
        from .bowed_equipment import BowedInstrumentDefinition
        phrases=tuple(p for p in song.phrases if part.id in p.parts)
        if isinstance(definition,BowedInstrumentDefinition):
            notes=self.bowed.resolve(definition,part.notes,phrases,BeatClock(song.tempo_bpm or 120))
            mode=self.bowed.options.performance_mode
            trace=(InterpretationTrace(part.id,'performance-mode',mode.value,'resolved','Default automatic expression mode; explicit note controls are retained.'),)
            trace+=tuple(InterpretationTrace(part.id,p.id,p.profile.value,'suppressed' if mode is PerformanceMode.NON_EXPRESSIVE else 'resolved','Automatic phrase interpretation disabled; explicit note controls retained.' if mode is PerformanceMode.NON_EXPRESSIVE else 'Phrase blends from mode baseline using its ramped intensity.') for p in phrases)
            return notes,trace
        require(not any(isinstance(n,BowedNote) for n in part.notes),'Instrument does not support bowed technique data')
        mode=self.options.mode;family=self.attacks.family_for(definition)
        if family is None:
            trace=tuple(InterpretationTrace(part.id,p.id,p.profile.value,'uninterpreted','No supported native interpretation; authored events retained.') for p in phrases)
            if mode is not PerformanceMode.NORMAL:trace+=(InterpretationTrace(part.id,'performance-mode',mode.value,'uninterpreted','No supported native mode; authored events retained.'),)
            return (part.events or part.notes),trace
        clock=BeatClock(song.tempo_bpm or 120)
        spans=tuple(FrameDirection(p.id,p.profile,clock.frame(p.start_beat),clock.frame(p.end_beat),p.intensity.as_dsp_float(),clock.frame(p.ramp_beats)) for p in phrases)
        events=self.attacks.resolve_events(part.events or part.notes,family,spans,mode)
        trace=(InterpretationTrace(part.id,'performance-mode',mode.value,'resolved',family.value+' attack velocity; authored pitch, timing and technique retained.'),)
        trace+=tuple(InterpretationTrace(part.id,p.id,p.profile.value,'suppressed' if mode is PerformanceMode.NON_EXPRESSIVE else 'resolved','Native attack interpretation; no added pitch motion.') for p in phrases)
        return events,trace



@dataclass(frozen=True)
class BowedPerformancePlan:
    """Resolved bowed notes, shared stroke gestures, and coordinated transition schedules."""
    notes: tuple[PerformedBowedNote,...]
    gestures: tuple[StrokeGesture,...]
    transitions: tuple[TransitionSchedule,...]
    def __post_init__(self):
        typed_tuple(self,'notes',PerformedBowedNote);typed_tuple(self,'gestures',StrokeGesture);typed_tuple(self,'transitions',TransitionSchedule)
        ids={n.id:n for n in self.notes};gestures={g.id:g for g in self.gestures};incoming={t.incoming:t for t in self.transitions}
        require(len(ids)==len(self.notes) and len(gestures)==len(self.gestures) and len(incoming)==len(self.transitions),'Duplicate performance identity')
        require({n.gesture.id for n in self.notes if n.gesture}==set(gestures),'Unused gesture records')
        for n in self.notes:
            e=n.string_event
            require(isinstance(e,StringEvent) and (e.id,e.string,e.start,e.stop,e.pitch,e.bends,e.vibrato)==(n.id,n.bow.string,n.start_frame,n.end_frame,n.pitch,n.bends,n.bow.vibrato),'Resolved string event disagrees with musical event')
            if n.mode_contour:
                expected=(n.gesture.start,n.gesture.stop) if n.gesture else (n.start_frame,n.end_frame)
                require((n.mode_contour.start,n.mode_contour.stop)==expected,'Mode contour has wrong gesture clock')
            if n.bow.excitation is Excitation.ARCO:
                require(n.gesture is not None and gestures.get(e.gesture)==n.gesture and n.amplitude==n.gesture.amplitude,'Unresolved or inconsistent stroke gesture')
                require(n.gesture.id==identity(('stroke',n.bow.stroke) if n.bow.stroke else ('note',n.id)),'Gesture identity disagrees with stroke membership')
                require(n.gesture.start<=n.start_frame<n.end_frame<=n.gesture.stop and n.gesture.direction==n.bow.direction.value,'Event lies outside gesture')
            else:require(e.gesture is None and n.gesture is None and n.amplitude is None,'Plucked event has bow gesture')
            require(n.incoming_transition==incoming.get(n.id),'Incoming transition disagrees with plan')
            require(n.outgoing_transition==(incoming.get(n.linked_to) if n.linked_to else None),'Outgoing transition disagrees with plan')
            require(n.linked_to==(n.outgoing_transition.incoming if n.outgoing_transition else None),'Dangling outgoing link')
            require(n.crossing_from==bool(n.incoming_transition and n.incoming_transition.kind is TransitionKind.CROSS_STRING) and n.crossing_to==bool(n.outgoing_transition and n.outgoing_transition.kind is TransitionKind.CROSS_STRING),'Orphan crossing flags')
            require((n.incoming_transition.outgoing if n.incoming_transition else None)==n.linked_from,'Transition source disagrees with links')
        for t in self.transitions:
            require(t.outgoing in ids and t.incoming in ids,'Transition endpoint missing')
            a,b=ids[t.outgoing],ids[t.incoming]
            require(a.end_frame==b.start_frame==t.start and t.stop==t.start+216 and a.linked_to==b.id,'Transition crosses a rest or has invalid timing')
            require(a.bow.excitation is b.bow.excitation is Excitation.ARCO and a.bow.style is not BowStyle.SAUTILLE and b.bow.style is not BowStyle.SAUTILLE,'Invalid transition articulation')
            cross=a.bow.string!=b.bow.string
            require(cross==(t.kind is TransitionKind.CROSS_STRING) and a.crossing_to==cross and b.crossing_from==cross,'Transition string kind mismatch')
        for string in {n.bow.string for n in self.notes}:
            events=sorted((n for n in self.notes if n.bow.string==string),key=lambda n:n.start_frame)
            require(all(a.end_frame<=b.start_frame for a,b in zip(events,events[1:])),'Resolved physical string events overlap')
        for gesture in self.gestures:
            members=sorted((n for n in self.notes if n.gesture and n.gesture.id==gesture.id),key=lambda n:n.start_frame)
            require(members[0].start_frame==gesture.start and max(n.end_frame for n in members)==gesture.stop,'Gesture span disagrees with its events')
            end=gesture.start
            for n in members:
                require(n.start_frame<=end,'Gesture bridges a rest');end=max(end,n.end_frame)
    def validate_for(self,definition):
        strings={s.id:s for s in definition.strings}
        for n in self.notes:
            require(n.bow.string in strings and strings[n.bow.string].open_pitch.as_int()<=n.pitch<=strings[n.bow.string].open_pitch.as_int()+24,'Unplayable resolved string event')
            require(not (n.pitch==strings[n.bow.string].open_pitch.as_int() and n.bow.vibrato and n.bow.vibrato.depth_cents),'Open string vibrato')
        BowedPerformer.validate_strokes(self.notes,tuple(strings))
    @classmethod
    def from_notes(cls,notes):
        require(isinstance(notes,tuple) and all(isinstance(n,PerformedBowedNote) for n in notes),'Bowed input must pass through the performance interpreter')
        gestures={};transitions={}
        for n in notes:
            if n.gesture:
                require(n.gesture.id not in gestures or gestures[n.gesture.id]==n.gesture,'Conflicting gesture identity')
                gestures[n.gesture.id]=n.gesture
            if n.incoming_transition:
                t=n.incoming_transition;require(t.incoming not in transitions or transitions[t.incoming]==t,'Conflicting transition identity');transitions[t.incoming]=t
        return cls(notes,tuple(gestures.values()),tuple(transitions.values()))
