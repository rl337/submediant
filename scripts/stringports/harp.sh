set -eu
src=$1/src/plucked.rs
cat scripts/stringports/harp.rs >> "$src"
sed -i '/let (l, r) = self.body.process(s0, s1, ac);/a\                println!("{} {} {} {} {}",s0,s1,l,self.knocks.iter().any(|k|k.1.live) as i32,(self.voices[0].tn > 0. && self.voices[0].fn0 > 0.) as i32);' "$src"
cd "$1"
echo 'fn main() {pms::plucked::measure();}' > measure.rs
rustc --edition=2021 --crate-name pms --crate-type rlib -C opt-level=2 src/lib.rs -o libpms.rlib
rustc --edition=2021 -C opt-level=2 measure.rs --extern pms=libpms.rlib -o measure
./measure >harp.txt 2>counts
./measure >repeat 2>second
cmp harp.txt repeat
cmp counts second
