pub fn measure() {
    let fresh = || PluckedSynth::new(48000., PluckedKind::ConcertHarp, 43);
    for axis in 0..2 {
        let mut synth = fresh();
        eprintln!("modes {}", synth.body.m);
        for i in 0..2048 {
            let a = if i == 0 && axis == 0 {1.} else {0.};
            let b = if i == 0 && axis == 1 {1.} else {0.};
            let ac = synth.body.ac(a);
            println!("{}", synth.body.process(a,b,ac).0);
        }
    }
    for (key, velocity) in [(60,72),(32,106)] {
        let mut synth = fresh();
        synth.params_mut().mechanical_noise = 0.;
        synth.params_mut().sympathetic = 0.;
        synth.note_on(key,velocity);
        eprintln!("{} {}", key, synth.voices[0].push_len);
        synth.render_stereo(&mut [0.;2048], &mut [0.;2048]);
    }
}
