use piano_core::{Engine,EngineConfig,Event,TimedEvent,params::partial_freq};
use std::io::{self, Write};
fn main() {
    let mut cfg=EngineConfig::default();
    cfg.channels=2;
    let s=&mut cfg.model.scale;
    s.wound_lengths_by_key=true;
    s.tension_by_key=true;
    s.len_c8=0.0494;
    s.ratio_per_octave=1.91;
    s.break_note=41;
    s.len_a0=2.01;
    for note in 38..=43 {
        let p=cfg.model.note(note);
        print!("{note} {} {} {} {} {}",p.f0,p.b,p.tension,p.length,p.mu);
        for n in 1..=16 { print!(" {}",partial_freq(p.f0,p.b,n)); }
        println!();
        let mut synth=Engine::new(cfg);
        let mut buf=io::BufWriter::new(std::fs::File::create(format!("u{note}.f32")).unwrap());
        let event=[TimedEvent{frame:0,event:Event::NoteOn{note,velocity:80}}];
        for block in 0..375 {
            let (mut l,mut r)=([0f32;128],[0f32;128]);
            synth.process_stereo(if block==0 {&event} else {&[]}, &mut l,&mut r);
            for (x,y) in l.iter().zip(r) {
                buf.write_all(&x.to_le_bytes()).unwrap();
                buf.write_all(&y.to_le_bytes()).unwrap();
            }
        }
    }
}
