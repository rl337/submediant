# REF13 — Original calibration archive

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Identity check

Use the SHA-256 anchors already published in the [R01 register](luthier2-sources.md#r01-internal-calibration) on `af8e8c6`. Reject a different ZIP before parsing. Require a unique and complete manifest, all payload digests, links from paired results to baseline, protocol, native renders, profiles and fitted renders, and the published source and preparation pairs. Independently repeat the recorded preparation and compare PCM samples exactly. Record any externally rebuilt source with its own digest, without replacing the frozen identity. These are archive checks only. Held-out response belongs to REF14.

## Verified on Linux

The original `build/luthier2/Luthier2-private-R01.zip` was present in this workspace. It matched `232ae98c533e2b2855163d7e6c7b97d50555a36ce744d6142278ff9b4ae567b7`. All 30 payloads passed the manifest and all eight original and prepared hashes matched the register. The [audit](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reference_archive.py) checks those pairs through the separately pinned baseline and protocol. Each prepared WAV contained 24,000 samples that matched independent polyphase preparation and rounding. No archive code runs during this check. The archive, captures and fitted observation profiles remain private and ignored by Git. The report contains no audio.

The [comparison inventory](luthier2-comparison-inventory.md) pins the four upstream engines. For the source rebuilds we checked the available source files against their pinned Git blobs, reviewed the archived hosts and compiled in a separate directory with GCC 14.2.0 and Rust 1.85.1. The first attempt reproduced the PMS cello, Pajupilli pluck and DustyTable empty groove byte for byte. The piano raw float32 file instead hashed to `039df7b758287cdd68d752cf11c8af272d5a6725656411f1450d1a5a0798f7e3`. Preserve that case as a new capture. Its fitted error was never used to change the R01 result.

### Piano build control

Replacing only the generated `instrument.inc` with the retained table restored the original piano hash. The same [Resonant Grand generator](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/model/solve.py) with Python 3.12.14, NumPy 2.5.5 and SciPy 1.18.1 produced the following default-resolution table hashes. Each setting ran in a separate process.

| OpenBLAS threads | SHA-256 |
|---|---|
| 1 | `c2df4a894fc73c9fe774787a88280b0de7ab93b08a933b649c7825cd957a8df5` |
| 2 | `33ad70bf067d07240dc4f6c95b2ce9f4e33397b9d9668610b1151c35d99641cb` |
| 4 | `2c83982a7e432510dc2d68fb544f8c775dfd283930e56a9042b5bc2ff433f30c` |
| Unset | `2cec625b1634e429c4b0523d5282a716ed01ed8ed69754efad39888fa63d368d` |

The first build used Python 3.13.18 and one thread. Its table matched the single-thread row. The two-thread row matched the retained table and rebuilding against it reproduced the R01 piano exactly. Thread count is a recovery lead for this environment. Check the table hash on other CPUs and numerical libraries before assuming identical results. No claim about perceptual significance follows from a digest change.

## Replay

Use the original private archive and fresh report names. Omit `--captures` for archive verification alone. Without the ZIP the published numbers remain historical evidence only. Do not substitute a reconstructed ZIP or promote differently hashed sources.

```sh
python scripts/instrument_study.py luthier reference-audit --help
python scripts/instrument_study.py luthier reference-audit --archive build/luthier2/Luthier2-private-R01.zip --output build/luthier2/REF13/original.json
python scripts/instrument_study.py luthier reference-audit --archive build/luthier2/Luthier2-private-R01.zip --captures build/luthier2/REF15/pinned/refs --output build/luthier2/REF13/pinned.json
```

For optional rebuilds use a separate scratch directory containing the reviewed R01 drivers and pinned source directories named `pms`, `pajupilli`, `DustyTable` and `ResonantGand`. Make each run in a fresh directory. The driver expects Bash, g++ and rustc. From that directory run the following and compare the table digest before accepting the piano.

```sh
mkdir -p generated refs
OPENBLAS_NUM_THREADS=2 python3 -B ResonantGand/model/solve.py --output-dir generated
sha256sum generated/instrument.inc
for case in piano pluck bow surface
do
  bash make-probes.sh "$case"
done
```

The archive-only report hashed to `707a6362d69237449c985e6b97fee4987b7af7066cb65a6f8602125d53918809`. The first recapture report hashed to `66f86d9822d5d5b5de63ecaa00dd37544760b6f2d1a6d56329a44c24d5965945`. The exact recapture report hashed to `a5600405aa6afc1b117350799cfed2ace201b0980fef88a80c66d89d09261299`.

REF14 can now test the four frozen matches on held-out inputs. Freeze the original filters before generating new targets. Keep the new reference, native instrument and filtered output separate. Calibration agreement does not establish mechanical accuracy.
