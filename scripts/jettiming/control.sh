#!/bin/bash
# Use a fresh target directory and the pinned Pajupilli checkout via PJ.
set -eu
root=$1
mkdir -p "$root"
for aim in 0 100; do
  for seed in 17 29; do
    for ramp in 8 32; do
      echo "$aim $seed $ramp 0"
    done
  done
done >"$root/keys"
git show 06027db601fbe0a38377d38e3c6337121648ea0c:scripts/incoming/probe.sh |
  sed '/^    target(back);/a\    for(int i=0;i<cutoff;++i) std::printf(",[%.17g,%.17g]",dry.jet[i],back[i]);' >"$root/capture.sh"
bash "$root/capture.sh" "$root/host" "$root/keys"
python - "$root" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
rows = [row[-288:] for row in json.loads((root/'host/observations.json').read_text())]
(root/'prefixes.json').write_text(json.dumps(rows, separators=(',', ':'))+'\n')
PY
