# Bridge and scattering replay

Use the accompanying protocol in docs/inspiration/luthier2-ports.md.
From the project root use the qualified Submediant environment with
`PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1` for `python scripts/ports/baseline.py`
and `python scripts/ports/timing.py`. Baseline calls only original providers.
Use `python -m acceptance run taloneth_register_supports` and `python -m acceptance run taloneth_held_bridge`
to measure the numerical interventions. Keep timing outside CI.

For external observations, set JAXMODAL and FLAMO to clean checkouts of
the two revisions in the protocol. Use a separate Python 3.12 environment
with numpy 2.2.6, torch 2.6.0+cpu and soundfile 0.14.0. The following
recipe extracts the three exact modules required, avoiding unrelated
package initialization. It does not modify either repository.

```sh
set -eu
base=$PWD/scripts/ports
run=$PWD/build/port-captures
mkdir -p "$run"/{jaxdiffmodal,flamo/auxiliary,one,two}
git -C "$JAXMODAL" show 6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0:jaxdiffmodal/excitations.py >"$run/jaxdiffmodal/excitations.py"
for file in utils.py auxiliary/scattering.py
do
  git -C "$FLAMO" show "bf93df28b3aa22b43b1fc1acba146c3c9c7cbad2:flamo/$file" >"$run/flamo/$file"
done
for trial in one two
do
  (cd "$run/$trial" && PYTHONPATH="$run" OPENBLAS_NUM_THREADS=1 python "$base/probes.py")
done
for file in delay_scattering.json modal_contacts.json
do
  cmp "$run/one/$file" "$run/two/$file"
  cmp "$run/one/$file" "tests/fixtures/mechanics/$file"
done
```
