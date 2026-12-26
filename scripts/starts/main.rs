// Unmodified Openhorn voice. Compile with the exact files in the replay recipe.
mod engine;
mod voice;
mod chain;
mod control;
mod string;
use std::io::Write;

fn main() {
    let m=engine::Model::load("trumpet_v3.json").unwrap();
    let mut file=std::fs::File::create(std::env::args().nth(1).unwrap()).unwrap();
    for breath in [64.,96.,80.] {
        let chain=chain::ChainParams{enabled:false,..chain::ChainParams::default()};
        let mut v=voice::Voice::new(&m,3.,2.,chain);
        v.set_note(Some(60));
        for _ in 0..24000 {
            let y=v.sample(breath/127.,0.);
            for x in [y,v.lip_probe()[0]] { file.write_all(&x.to_le_bytes()).unwrap(); }
        }
    }
}
