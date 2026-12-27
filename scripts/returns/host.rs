mod bow;
mod string;
mod dsp;
use std::io::{Write, stdout};

fn main() {
    let mut buffer = stdout().lock();
    for pressure in (16..=128).step_by(16) {
        let mut wire = string::BowedString::new(24000.);
        wire.beta = 0.125;
        for _ in 0..1000 {
            let sample = wire.tick(240., 0.13, (pressure as f32)/128.);
            buffer.write_all(&sample.to_le_bytes()).unwrap();
            buffer.write_all(&[wire.stuck as u8]).unwrap();
        }
    }
}
