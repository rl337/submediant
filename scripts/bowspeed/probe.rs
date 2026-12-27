use pms::bowed_string::{BowedString, InstrumentKind, ViolinParams};
fn main() {
    for seed in [37, 61] {
        for pressure in [0.35, 0.65] {
            for speed in [0.04, 0.08] {
                let mut p = ViolinParams {manual_bowing:true, bow_pressure:pressure,
                    vibrato_depth:0., ambience:0., ..Default::default()};
                let mut cello = BowedString::new(InstrumentKind::Cello,48000.,seed);
                cello.note_on(50.,0.82,&p,0);
                let mut energy = 0.;
                for i in 0..12000 {
                    p.manual_bow_pos = 0.5 + speed*i as f64/(48000.*0.05);
                    let y = cello.process_sample(&p);
                    assert!(y.is_finite());
                    energy += y*y;
                    #[cfg(probe)]
                    if i>=7200 {println!("{seed} {pressure} {speed} {i} {} {}",cello.vb,cello.observed_load);}
                }
                eprintln!("{seed} {pressure} {speed} {energy}");
            }
        }
    }
}
