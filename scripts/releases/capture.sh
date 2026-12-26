set -eu
cp "$1"/crates/guitar-phys-core/src/{string_wg,math,profile,generated_profiles}.rs .
cp "$2"/host.rs .
sed -i '/\/\/ Convert T60 ->/i\        println!("{} {} {} {} {}",self.release_vel,t60_y,t60_x,hf_y,hf_x);' string_wg.rs
cat "$2"/probe.rs >>string_wg.rs
rustc --edition=2021 -Awarnings host.rs
./host >trace
uniq -c trace
sha256sum trace
