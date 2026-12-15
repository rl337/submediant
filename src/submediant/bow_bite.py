"""Continuous, report-only spectral texture observations for annotated bowed notes."""
from dataclasses import asdict, dataclass
import numpy as np
from .component_model import require, integer, number
from .performance_energy import EnergySpan, PerformanceEnergyAnalyzer, PerformanceEnergyConfig


@dataclass(frozen=True)
class BiteOptions:
    sample_rate: int = 24000
    window_frames: int = 1920
    hop_frames: int = 240
    high_hz: float = 3000.
    maximum_hz: float = 8000.
    relative_harmonic: float = 6.
    minimum_cycles: float = 4.
    minimum_off_mask_fraction: float = .12
    baseline_edge_seconds: float = .06
    minimum_baseline_frames: int = 3
    brightness_scale_db: float = 6.
    irregularity_scale: float = .15
    tag_rise: float = .2
    minimum_event_frames: int = 2
    floor_db: float = -90.
    max_frames: int = 24000 * 30

    def __post_init__(self):
        require(self.sample_rate == 24000, 'Bite analysis requires 24kHz')
        integer(self.window_frames, 960, 3840, 'Bite window')
        require(self.window_frames % 2 == 0, 'Bite window must be even')
        integer(self.hop_frames, 120, self.window_frames // 2, 'Bite hop')
        number(self.high_hz, 1000, 6000, 'High band')
        number(self.maximum_hz, self.high_hz + 100, 10000, 'Analysis bandwidth')
        number(self.relative_harmonic, 2, 12, 'Relative band')
        number(self.minimum_cycles, 3, 10, 'Minimum cycles')
        number(self.minimum_off_mask_fraction, .05, .5, 'Off-mask coverage')
        number(self.baseline_edge_seconds, .04, .2, 'Baseline margin')
        integer(self.minimum_baseline_frames, 3, 30, 'Baseline support')
        number(self.brightness_scale_db, 1, 12, 'Brightness scale')
        number(self.irregularity_scale, .01, .5, 'Irregularity scale')
        number(self.tag_rise, .01, 2, 'Navigation threshold')
        integer(self.minimum_event_frames, 1, 20, 'Event support')
        number(self.floor_db, -140, -40, 'Power floor dBFS')
        integer(self.max_frames, self.window_frames, 24000 * 244, 'Observation bound')


@dataclass(frozen=True)
class BiteNote:
    id: str
    start_frame: int
    stop_frame: int
    fundamental_hz: float | None = None

    def __post_init__(self):
        EnergySpan(self.id, self.start_frame, self.stop_frame)
        if self.fundamental_hz is not None:
            number(self.fundamental_hz, 20, 5000, 'Bite frequency anchor')


def finite(value):
    return float(value) if np.isfinite(value) else None


class BowBiteAnalyzer:
    implementation_id = 'submediant.bow-bite-observation-v2'

    def __init__(self, options: BiteOptions, energy: PerformanceEnergyAnalyzer):
        self.options, self.energy = options, energy

    def analyze(self, samples, notes, *, pitch_track=None, include_series=False):
        o = self.options
        require(isinstance(samples, np.ndarray) and samples.ndim == 1 and samples.dtype.kind == 'f'
                and 0 < len(samples) <= o.max_frames and np.isfinite(samples).all(), 'Invalid bite samples')
        require(isinstance(notes, (tuple, list)) and len(notes) <= 512 and all(isinstance(n, BiteNote) and n.stop_frame <= len(samples) for n in notes)
                and len({n.id for n in notes}) == len(notes), 'Invalid bite notes')
        if pitch_track is not None:
            require(isinstance(pitch_track, np.ndarray) and pitch_track.ndim == 2 and pitch_track.shape[1] == 2
                    and len(pitch_track) <= o.max_frames // 120 + 2 and np.isfinite(pitch_track).all()
                    and np.all(np.diff(pitch_track[:, 0]) > 0), 'Invalid pitch track')
        spans = tuple(EnergySpan(n.id, n.start_frame, n.stop_frame) for n in notes)
        energy = self.energy.measure(samples, spans)
        centers = np.arange(0, len(samples), o.hop_frames)
        residual = np.interp(centers, energy.centers, energy.residual_db)
        energy_db = np.interp(centers, energy.centers, energy.energy_db)
        freq = np.fft.rfftfreq(o.window_frames, 1 / o.sample_rate)
        band = (freq >= 80) & (freq <= o.maximum_hz)
        high = (freq >= o.high_hz) & band
        window = np.hanning(o.window_frames)
        denominator = o.window_frames * float(window @ window)
        half = o.window_frames // 2
        rows = []
        previous = None
        previous_note = None
        floor = 10 ** (o.floor_db / 10)
        for i, c in enumerate(centers):
            owners = [n for n in notes if n.start_frame <= c < n.stop_frame]
            n = owners[0] if len(owners) == 1 else None
            left, right = max(0, c - half), min(len(samples), c - half + o.window_frames)
            y = np.zeros(o.window_frames)
            y[left - (c - half):right - (c - half)] = samples[left:right]
            y -= np.mean(y)
            p = np.abs(np.fft.rfft(y * window)) ** 2 / denominator
            p[1:-1] *= 2
            total = float(p[band].sum())
            usable = total > floor and len(owners) > 0
            normalized = p[band] / max(total, 1e-30)
            high_share = float(p[high].sum() / total) if usable else np.nan
            flux = float(np.maximum(normalized - previous, 0).sum()) if usable and n is not None and previous is not None and previous_note == n.id else np.nan
            previous, previous_note = (normalized, n.id) if usable and n is not None else (None, None)
            flags = []
            window_overlap = n is not None and any(other.id != n.id and other.start_frame < min(n.stop_frame, c + half) and other.stop_frame > max(n.start_frame, c - half) for other in notes)
            if len(owners) > 1 or window_overlap: flags.append('overlapping-notes')
            if left == 0 or right == len(samples): flags.append('clip-edge-window')
            if np.max(np.abs(samples[left:right]), initial=0) >= .999: flags.append('possible-clipping')
            edge = n is not None and (c - half < n.start_frame or c - half + o.window_frames > n.stop_frame)
            if edge: flags.append('note-edge-window')
            f = n.fundamental_hz if n is not None else None
            low_f = high_f = f
            if pitch_track is not None and n is not None and f is not None:
                select = pitch_track[(pitch_track[:, 0] >= max(n.start_frame, c - half))
                                     & (pitch_track[:, 0] < min(n.stop_frame, c + half))]
                valid = (select[:, 1] > 0) & (np.abs(1200 * np.log2(np.maximum(select[:, 1], 1e-12) / f)) <= 100)
                select = select[valid]
                a, b = max(n.start_frame, c - half), min(n.stop_frame, c + half)
                gaps = np.diff(np.r_[a, select[:, 0], b])
                if len(select) >= 3 and gaps.max(initial=0) <= .04 * o.sample_rate:
                    low_f, high_f = float(select[:, 1].min()), float(select[:, 1].max())
                    f = float(np.median(select[:, 1]))
                else:
                    f = low_f = high_f = None
                    flags.append('unresolved-pitch-support')
            off = coverage = np.nan
            if usable and f is not None and not edge and len(owners) == 1 and not window_overlap:
                if f * o.window_frames / o.sample_rate >= o.minimum_cycles:
                    mask = np.zeros(len(freq), dtype=bool)
                    for h in range(1, int(o.maximum_hz / low_f) + 2):
                        mask |= (freq >= h * low_f - 2 * o.sample_rate / o.window_frames) & (freq <= h * high_f + 2 * o.sample_rate / o.window_frames)
                    outside = band & ~mask
                    coverage = float(outside.sum() / band.sum())
                    if coverage >= o.minimum_off_mask_fraction:
                        off = float(p[outside].sum() / total)
                        if off > .7: flags.append('weak-harmonic-alignment')
                    else: flags.append('unresolved-harmonic-neighborhoods')
                else: flags.append('insufficient-pitch-cycles')
            elif f is None: flags.append('missing-frequency-anchor')
            relative_bins = int(np.count_nonzero(band & (freq >= o.relative_harmonic * f))) if f is not None else 0
            if f is not None and relative_bins < 3: flags.append('insufficient-relative-bandwidth')
            relative = float(p[band & (freq >= o.relative_harmonic * f)].sum() / total) if usable and f is not None and relative_bins >= 3 else np.nan
            row = dict(frame=int(c), seconds=float(c / o.sample_rate), note_ids=[n.id for n in owners],
                       usable=bool(usable), high_share=finite(high_share), above_harmonic_share=finite(relative),
                       off_harmonic_share=finite(off), off_mask_fraction=finite(coverage), flux=finite(flux), relative_band_bins=relative_bins,
                       relative_bandwidth_hz=relative_bins * o.sample_rate / o.window_frames,
                       centroid_hz=finite(float(p[band] @ freq[band] / total) if usable else np.nan),
                       flatness=finite(float(np.exp(np.mean(np.log(np.maximum(p[band], 1e-30)))) / np.mean(p[band])) if usable else np.nan),
                       energy_db=finite(energy_db[i]), local_energy_db=finite(residual[i]), flags=flags,
                       age_seconds=float((c - n.start_frame) / o.sample_rate) if n else None,
                       phase=('attack' if c - n.start_frame < .08 * o.sample_rate else 'release' if n.stop_frame - c <= .08 * o.sample_rate else 'interior') if n else 'unassigned',
                       brightness_rise_db=None, relative_brightness_rise_db=None, irregularity_rise=None, rise_index=None, rise_components={})
            rows.append(row)
        for i, row in enumerate(rows):
            neighbors = [r for r in rows[max(0, i-2):i+3] if r['note_ids'] == row['note_ids'] and len(r['note_ids']) == 1 and r['usable']]
            row['energy_slope_db_per_second'] = (neighbors[-1]['energy_db'] - neighbors[0]['energy_db']) / (neighbors[-1]['seconds'] - neighbors[0]['seconds']) if len(neighbors) >= 2 else None
        observations, events = [], []
        for n in notes:
            selected = [r for r in rows if r['note_ids'] == [n.id] and r['usable']]
            margin = max(half, round(o.baseline_edge_seconds * o.sample_rate))
            interior = [r for r in selected if n.start_frame + margin <= r['frame'] < n.stop_frame - margin]
            supported = len(interior) >= o.minimum_baseline_frames
            def median(key, source):
                values = [r[key] for r in source if r[key] is not None]
                return float(np.median(values)) if values else None
            base_high = median('high_share', interior) if supported else None
            base_relative = median('above_harmonic_share', interior) if supported else None
            base_off_values = [r['off_harmonic_share'] for r in interior if r['off_harmonic_share'] is not None]
            base_off = float(np.median(base_off_values)) if supported and len(base_off_values) >= o.minimum_baseline_frames else None
            for r in selected:
                brightness = 10 * np.log10(max(r['high_share'], 1e-10) / max(base_high, 1e-10)) if base_high is not None else None
                irregularity = r['off_harmonic_share'] - base_off if base_off is not None and r['off_harmonic_share'] is not None else None
                relative_brightness = 10 * np.log10(max(r['above_harmonic_share'], 1e-10) / max(base_relative, 1e-10)) if base_relative is not None and r['above_harmonic_share'] is not None else None
                components = {}
                if brightness is not None and r['high_share'] >= .005: components['absolute_brightness'] = max(0., brightness) / o.brightness_scale_db
                if relative_brightness is not None and r['above_harmonic_share'] >= .005: components['relative_brightness'] = max(0., relative_brightness) / o.brightness_scale_db
                if irregularity is not None: components['irregularity'] = max(0., irregularity) / o.irregularity_scale
                r.update(brightness_rise_db=brightness, relative_brightness_rise_db=relative_brightness, irregularity_rise=irregularity, rise_index=max(components.values()) if components else None, rise_components=components)
            active = [r for r in selected if r['rise_index'] is not None and r['rise_index'] >= o.tag_rise]
            groups = []
            for r in active:
                if not groups or r['frame'] - groups[-1][-1]['frame'] > o.hop_frames: groups.append([])
                groups[-1].append(r)
            note_events = []
            for group in groups:
                if len(group) < o.minimum_event_frames: continue
                peak = max(group, key=lambda r: r['rise_index'])
                e = dict(note_id=n.id, start_seconds=group[0]['seconds'], stop_seconds=min(n.stop_frame, group[-1]['frame'] + o.hop_frames) / o.sample_rate,
                         peak_seconds=peak['seconds'], rise_index=peak['rise_index'], phase=peak['phase'], baseline_frames=len(interior),
                         spectral_support_seconds=o.window_frames/o.sample_rate, sampled_persistence_seconds=len(group)*o.hop_frames/o.sample_rate,
                         tags=['bite-rise-candidate'] + (['brightness-rise'] if peak['brightness_rise_db'] is not None and peak['brightness_rise_db'] >= o.tag_rise * o.brightness_scale_db else [])
                         + (['relative-brightness-rise'] if peak['rise_components'].get('relative_brightness',0) >= o.tag_rise else [])
                         + (['irregularity-rise'] if peak['irregularity_rise'] is not None and peak['irregularity_rise'] >= o.tag_rise * o.irregularity_scale else []), evidence=peak)
                events.append(e); note_events.append(len(events) - 1)
            observations.append(dict(id=n.id, baseline_status='observed' if supported else 'insufficient-interior', baseline_frames=len(interior),
                high_share_median=median('high_share', selected), above_harmonic_share_median=median('above_harmonic_share', selected),
                off_harmonic_share_median=median('off_harmonic_share', selected), interior_high_share=base_high, interior_above_harmonic_share=base_relative, interior_off_harmonic_share=base_off,
                event_indices=note_events, tags=['bite-rise-candidate'] if note_events else []))
        result = dict(version=2, implementation=self.implementation_id, options=asdict(o),
            status='observed' if any(r['usable'] for r in rows) else 'insufficient-signal-or-activity',
            pitch_source='supplied-frame-track' if pitch_track is not None else 'declared-note-anchor-only',
            resolution_hz=o.sample_rate / o.window_frames, window_seconds=o.window_frames / o.sample_rate,
            notes=observations, events=events,
            limits=['Continuous descriptors are primary; navigation tags are authored screening, not calibrated perception or inferred force.',
                    'Off-harmonic share is not isolated friction noise. Masks include Hann main-lobe width and observed pitch range; unresolved coverage remains unavailable.',
                    'No cross-note flux; note-edge spectra can mix adjacent notes. Onset/release, overlaps, clipping and missing pitch are flagged.',
                    'Within-note baselines do not remove absolute note texture. No baseline is invented for short notes.',
                    'Rise index = max(positive absolute/relative high-share dB changes/6, positive off-harmonic share change/.15), with actual scales in options; no physical units.',
                    'Two-hop tag persistence is not 20ms spectral resolution: overlapping 80ms windows smear transients; unannotated release tails may contaminate later notes.',
                    'No pressure, speed, direction, bow reversal or player intent is measured. Recording chain and pitch remain confounds.'])
        if include_series: result['timeseries'] = rows
        return result


class BowBiteConfig(PerformanceEnergyConfig):
    """Compose continuous, report-only spectral texture observations for annotated bowed notes.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bite_options()``: ``BiteOptions()``.
        * ``get_bite_analyzer_class()``: ``BowBiteAnalyzer``.

    Examples:
        >>> config = BowBiteConfig()
        >>> type(config.get_bite_options()).__name__
        'BiteOptions'"""
    def get_bite_options(self): return BiteOptions()
    def get_bite_analyzer_class(self): return BowBiteAnalyzer
    def configure(self):
        super().configure()
        self.register_instance(BiteOptions, self.get_bite_options())
        self.register(BowBiteAnalyzer, self.get_bite_analyzer_class(), singleton=True)
