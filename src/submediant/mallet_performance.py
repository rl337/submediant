"""Experimental strike-time interpretation using the shared passage directions.

This policy is authored xylophone expression, not measured mallet mechanics.
DSP receives numeric controls; editorial labels stop at this interpretation pass.
"""
from dataclasses import dataclass
from enum import Enum
import math

from .component_model import identifier, integer, number, require, record, typed_tuple, identity
from .phrase_directions import BeatClock, DirectionProfile, PerformanceMode, PhraseDirection, InterpretationTrace


class MalletRole(Enum):
    MELODY = 'melody'
    SUPPORT = 'support'


@dataclass(frozen=True)
class ScoredMalletStrike:
    id: str
    part: str
    beat: float
    duration_beats: float
    pitch: int
    velocity: float
    role: MalletRole
    source_bar: int | None = None

    def __post_init__(self):
        identifier(self.id); identifier(self.part)
        number(self.beat, 0, 512, 'strike beat')
        number(self.duration_beats, .001, 16, 'notated duration')
        integer(self.pitch, 65, 96, 'xylophone pitch')
        number(self.velocity, 0, 1, 'authored velocity')
        require(isinstance(self.role, MalletRole), 'Expected mallet role')
        if self.source_bar is not None: integer(self.source_bar, 1, 512, 'source bar')


@dataclass(frozen=True)
class MalletScore:
    title: str
    tempo_bpm: float
    beats: float
    strikes: tuple[ScoredMalletStrike, ...]
    phrases: tuple[PhraseDirection, ...] = ()

    def __post_init__(self):
        require(isinstance(self.title, str) and 0 < len(self.title) <= 160, 'Invalid score title')
        clock = BeatClock(self.tempo_bpm)
        number(self.beats, .001, 512, 'score length')
        require(clock.frame(self.beats) <= 90*24000, 'Score exceeds 90 seconds')
        typed_tuple(self, 'strikes', ScoredMalletStrike); typed_tuple(self, 'phrases', PhraseDirection)
        require(0 < len(self.strikes) <= 10000 and len({s.id for s in self.strikes}) == len(self.strikes), 'Invalid strike IDs/count')
        require(len({p.id for p in self.phrases}) == len(self.phrases) and len(self.phrases) <= 128, 'Invalid phrase IDs/count')
        parts = {s.part for s in self.strikes}
        require(all(s.beat+s.duration_beats <= self.beats for s in self.strikes), 'Strike outside score')
        require(all(set(p.parts) <= parts and p.end_beat <= self.beats for p in self.phrases), 'Phrase outside score or unknown part')
        for phrase in self.phrases:
            span = clock.frame(phrase.end_beat)-clock.frame(phrase.start_beat)
            require(span > 0, 'Phrase is empty after frame quantization')
            require(clock.frame(phrase.ramp_beats) <= span//2, 'Phrase ramp exceeds quantized span')
        for part in parts:
            spans = sorted((p for p in self.phrases if part in p.parts), key=lambda p:p.start_beat)
            require(all(a.end_beat <= b.start_beat for a,b in zip(spans,spans[1:])), 'Overlapping directions for a part')
        attacks = {}
        for strike in self.strikes:
            frame = clock.frame(strike.beat)
            attacks.setdefault(frame, []).append(strike)
        require(all(len(group) <= 2 for group in attacks.values()), 'More than two simultaneous mallet strikes')
        require(all(len({s.pitch for s in group}) == len(group) for group in attacks.values()), 'Duplicate bar strike at one frame')


@dataclass(frozen=True)
class MalletExpressionOptions:
    """Versioned editorial bounds; never write these into the source notes."""
    awkward_brightness_db: float = -2.5
    goat_brightness_db: float = 3.

    def __post_init__(self):
        number(self.awkward_brightness_db, -6, 0, 'awkward brightness')
        number(self.goat_brightness_db, 0, 6, 'GOAT brightness')


@dataclass(frozen=True)
class ResolvedMalletStrike:
    authored: ScoredMalletStrike
    frame: int
    amplitude_milli: int
    brightness_tenths_db: int

    def __post_init__(self):
        require(isinstance(self.authored,ScoredMalletStrike), 'Expected authored mallet strike')
        integer(self.frame,0,90*24000-1,'resolved strike frame')
        integer(self.amplitude_milli,0,1000,'resolved impulse strength')
        integer(self.brightness_tenths_db,-60,60,'resolved upper-mode balance')


@dataclass(frozen=True)
class MalletPerformance:
    score: MalletScore
    strikes: tuple[ResolvedMalletStrike, ...]
    trace: tuple[InterpretationTrace, ...]
    interpretation_identity: str

    def __post_init__(self):
        require(isinstance(self.score,MalletScore), 'Expected source mallet score')
        typed_tuple(self,'strikes',ResolvedMalletStrike)
        typed_tuple(self,'trace',InterpretationTrace)
        clock = BeatClock(self.score.tempo_bpm)
        expected = tuple(sorted(self.score.strikes,key=lambda s:(clock.frame(s.beat),s.id)))
        require(tuple(s.authored for s in self.strikes)==expected, 'Resolved strikes differ from source')
        require(all(s.frame==clock.frame(s.authored.beat) for s in self.strikes), 'Resolved strike timing changed')
        require(isinstance(self.interpretation_identity,str) and len(self.interpretation_identity)==64 and
                all(c in '0123456789abcdef' for c in self.interpretation_identity), 'Invalid interpretation identity')


class MalletPerformer:
    implementation_id = 'submediant.mallet-phrase-interpretation-v1'

    def __init__(self, options: MalletExpressionOptions):
        self.options = options

    def target(self, profile, strike, position):
        # Metrical rules are independent of note IDs and iteration order.
        beat_in_bar = strike.beat % 4
        downbeat = abs(beat_in_bar) < 1e-9
        backbeat = abs(beat_in_bar-2) < 1e-9
        crest = math.sin(math.pi*position)**2
        if profile is DirectionProfile.AWKWARD:
            # A recessed melody and weak downbeats make the line less assured.
            metric = .84 if downbeat else 1. if backbeat else .94
            role = .90 if strike.role is MalletRole.MELODY else 1.
            return (.78+.10*position)*metric*role, self.options.awkward_brightness_db
        require(profile is DirectionProfile.GOAT, 'Unsupported mallet profile')
        metric = 1.13 if downbeat else 1.07 if backbeat else .96
        role = 1.05 if strike.role is MalletRole.MELODY else .82
        return (.90+.22*crest)*metric*role, self.options.goat_brightness_db*(.3+.7*crest)

    def resolve(self, score, mode=PerformanceMode.NORMAL):
        require(isinstance(score, MalletScore) and isinstance(mode, PerformanceMode), 'Expected typed score/mode')
        clock = BeatClock(score.tempo_bpm)
        spans = [(p,clock.frame(p.start_beat),clock.frame(p.end_beat),clock.frame(p.ramp_beats)) for p in score.phrases]
        resolved = []
        for strike in sorted(score.strikes, key=lambda s:(clock.frame(s.beat),s.id)):
            frame = clock.frame(strike.beat); factor, brightness = 1., 0.
            if mode not in (PerformanceMode.NORMAL, PerformanceMode.NON_EXPRESSIVE):
                profile = DirectionProfile.AWKWARD if mode is PerformanceMode.AWKWARD else DirectionProfile.GOAT
                # For unmarked material, the attack is the note's sole control clock.
                factor, brightness = self.target(profile, strike, .5)
            if mode is not PerformanceMode.NON_EXPRESSIVE:
                for phrase,start,stop,ramp in spans:
                    if strike.part in phrase.parts and start <= frame < stop:
                        intensity = phrase.intensity.as_dsp_float()
                        weight = intensity*min(1.,(frame-start)/ramp,(stop-frame)/ramp) if ramp else intensity
                        target_gain,target_brightness = self.target(phrase.profile,strike,(frame-start)/(stop-start))
                        factor += weight*(target_gain-factor)
                        brightness += weight*(target_brightness-brightness)
            amplitude = math.floor(1000*strike.velocity*factor+.5)
            require(0 <= amplitude <= 1000, 'Interpreted strike exceeds impulse headroom')
            # Signed nearest with ties away from zero; make quantization explicit.
            db = math.floor(abs(brightness)*10+.5)*(1 if brightness >= 0 else -1)
            resolved.append(ResolvedMalletStrike(strike,frame,amplitude,db))
        trace = tuple(InterpretationTrace(part,p.id,p.profile.value,
            'suppressed' if mode is PerformanceMode.NON_EXPRESSIVE else 'resolved',
            'Strike strength and upper-mode balance; pitch, timing, notated duration and existing rings preserved.')
            for p in score.phrases for part in p.parts)
        key = identity((self.implementation_id,self.options,mode,score,tuple(resolved)))
        return MalletPerformance(score,tuple(resolved),trace,key)


def mallet_score_from_dict(data):
    """Expand explicit motif/form data; ornaments are score data, not tag effects."""
    record(data, ('format','version','title','part','tempoBpm','melodyVelocity','supportVelocity','motifs','form'))
    require(data['format']=='submediant.mallet-arrangement' and type(data['version']) is int and data['version']==1,
            'Unsupported mallet arrangement')
    identifier(data['part'])
    for name in ('melodyVelocity','supportVelocity'): number(data[name],0,1,name)
    motifs = data['motifs']; form = data['form']
    require(isinstance(motifs,dict) and 1 <= len(motifs) <= 32, 'Invalid motifs')
    require(isinstance(form,list) and 1 <= len(form) <= 32, 'Invalid arrangement form')
    for key,bars in motifs.items():
        identifier(key); require(isinstance(bars,list) and 1 <= len(bars) <= 64, 'Invalid motif bars')
        for bar in bars:
            record(bar, ('sourceBar','events'))
            if bar['sourceBar'] is not None: integer(bar['sourceBar'],1,512,'source bar')
            require(isinstance(bar['events'],list) and 1 <= len(bar['events']) <= 64, 'Invalid bar events')
            last_end = 0
            for event in bar['events']:
                require(isinstance(event,list) and len(event)==3, 'Expected onset, duration, pitches')
                at,duration,pitches = event
                number(at,0,4,'bar onset'); number(duration,.001,4,'bar duration')
                require(at >= last_end and at+duration <= 4, 'Overlapping or out-of-bar notation')
                require(isinstance(pitches,list) and 0 <= len(pitches) <= 2 and len(set(pitches))==len(pitches), 'Invalid pitches')
                for pitch in pitches: integer(pitch,65,96,'xylophone pitch')
                last_end = at+duration
    strikes = []; phrases = []; beat = 0; section_ids = set()
    for section in form:
        record(section, ('id','motif'), ('profile','intensity','rampBeats'))
        identifier(section['id']); require(section['id'] not in section_ids, 'Duplicate section ID')
        section_ids.add(section['id'])
        require(section['motif'] in motifs, 'Unknown motif')
        start = beat
        for bar_index,bar in enumerate(motifs[section['motif']]):
            for event_index,(at,duration,pitches) in enumerate(bar['events']):
                for voice,pitch in enumerate(sorted(pitches)):
                    role = MalletRole.MELODY if pitch==max(pitches) else MalletRole.SUPPORT
                    strikes.append(ScoredMalletStrike(f'{section["id"]}-b{bar_index}-e{event_index}-v{voice}',
                        data['part'],beat+at,duration,pitch,
                        data['melodyVelocity'] if role is MalletRole.MELODY else data['supportVelocity'],role,bar['sourceBar']))
            beat += 4
        if section.get('profile') is not None:
            phrases.append(PhraseDirection(section['id'],DirectionProfile(section['profile']),start,beat,
                (data['part'],),section.get('intensity',1.),section.get('rampBeats',1.)))
        else:
            require(not {'intensity','rampBeats'} & set(section), 'Unmarked section has direction controls')
    return MalletScore(data['title'],data['tempoBpm'],beat,tuple(strikes),tuple(phrases))
