set -eu
here=$(dirname "$(realpath "$0")")
cd "$1"
for mode in base probe; do
    flags=''
    if [ "$mode" = probe ]; then
        sed -i -e 's/^    vb: f64,/    pub vb: f64,/' -e '/^    fb: f64,/a\    pub observed_load: f64,' -e '/^            fb: 0.0,/a\            observed_load: 0.,' -e '/let f_center = if fb_eff/i\        self.observed_load = fb_eff;' src/bowed_string.rs
        flags='--cfg probe'
    fi
    rustc --edition=2021 --crate-name pms --crate-type rlib -C opt-level=2 src/lib.rs -o libpms.rlib
    rustc --edition=2021 -C opt-level=2 $flags "$here/probe.rs" --extern pms=libpms.rlib -o cello
    ./cello >"$mode.txt" 2>"$mode.energy"
done
cmp base.energy probe.energy
./cello >repeat.txt 2>repeat.energy
cmp probe.txt repeat.txt
cmp probe.energy repeat.energy
