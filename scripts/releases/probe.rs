pub fn probe() {
    let prof = crate::generated_profiles::PROFILE_STEEL_DREADNOUGHT;
    let sp = &prof.strings[5];
    let ep = &prof.excitation;
    let g = GlobalStringParams { string_damping: 0.5, inharmonicity: 0.5,
        palm_mute_depth: 0., pitch_glide: 0., fret_buzz: 0., squeak_level: 0.,
        polarization_coupling: 0., vibrato_rate_hz: 0., vibrato_depth_cents: 0.,
        cc_palm_mute: 0., cc_let_ring: 0., body_modes_hz: [100., 200., 300.] };
    for v in [0.2,0.9] {
        let mut s = PhysicalString::new(5);
        s.prepare(48000.);
        let mut rng = Rng::new(77);
        let p = PluckParams {event_id:1, pitch_semitones:42., fret:2, velocity:0.8,
            articulation:Articulation::Normal, pick_direction:PickDirection::Down,
            pick_position:0.2, pick_hardness:0.5, pick_noise:0., finger_mix:0.,
            harmonic_node:0, tuning_drift_cents:0.};
        s.trigger(&p,sp,ep,&mut rng);
        s.articulation=Articulation::Slide;
        s.current_pitch=42.;
        s.last_slide_fret=42;
        s.target_pitch=43.;
        s.pitch_slew_per_sample=1./512.;
        s.release(v,0.);
        for _ in 0..512 {
            s.process_sample(0.,sp,ep,&g,&mut rng);
        }
    }
}
