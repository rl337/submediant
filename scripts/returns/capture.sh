#!/usr/bin/env bash
# Pass a directory containing the pinned bow.rs, string.rs and dsp.rs from violino-core/src.
set -eu
work=$(mktemp -d)
cp "$(dirname "$0")/host.rs" "$work"
cp "$1"/{bow,dsp,string}.rs "$work"
cd "$work"
sha256sum -c - <<'PIN'
53d32d1a3e1a93aefee3023b9ede97fd8fbef0a041fa8018f6a3b70b4454a2ff  string.rs
56e7b6c099e7127b7aad6720ed9b1859411ce2024ada6a85f236839e54b32088  dsp.rs
487294ec4f95160a3e448e6a7895afc67bf0065f9848d72689df1b2e1d702cb6  bow.rs
PIN
sed -i '/^    sample_rate: f32,/a\    pub stuck: bool,
 /            sample_rate,$/a\            stuck: false,
 /let new_vel =/a\        self.stuck = bow_friction(dv, slope) == 1.0;' string.rs
rustc --edition=2021 -A dead_code host.rs
./host >a
./host >b
cmp a b
sha256sum a
echo "$work/a"
