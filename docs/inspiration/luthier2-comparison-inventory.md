# REF15 — Direct comparison inventory

The [source register](luthier2-sources.md) supplies the pinned implementations, credits and detailed hypotheses. Each row below links the matching project block. The revision prefix identifies its full permalink there. The only release pin is OpenWInD 0.12.4. Its inspected wheel SHA-256 is `a0df790803527eec7664a984f253e949bda7bfe1eab4a04257717cdeca59fe9a`.

## How to dispatch REF16

* **Replay** means an external single-event host was rebuilt and its original sample matched on Linux. The [REF13 record](luthier2-archive.md) includes the piano table constraint. Only the four specified probes have this status. [REF14](luthier2-holdouts.md) reserved the development samples for replay checks and scored new controls separately.
* **Engine** means an instrument candidate for a local build trial. First isolate an independently usable target, confirm the exact source and third-party terms, and prove two fresh processes reproduce a frozen event. No build or output rights are implied.
* **Tool** means a candidate for a numerical fixture such as complex pressure, contact work or an impulse response. Apply the same dependency and rights checks. A renderer wrapper and its underlying solver count as one reference for a common observable.
* **Hold** means concept or citation only at this review. No execution, extraction of outputs or direct comparison approved by this classification. Resolve the listed restriction before changing status. P38 passed only a syntax check of its pinned worklet under Node 24.22.3.

Code terms are recorded separately from any rights to redistribute recordings, pretrained weights, instrument definitions or datasets. Unknown indicates that a usable grant was not established. Keep captures private. For an external build, record compiler, precision, host settings, generated dependencies, controls, preparation and raw and prepared hashes. Preserve exact differences as separate identities. For the Submediant side, use local types, injected services and unchanged defaults. For tools, compare the same physical quantity at the same plane and units.

Treat shared code, shared datasets and common literature as different relationships. P27 and P28 share a synthesis lineage. P13 and P08, P60 and P14, and P72 and P70 reuse a solver or toolkit. P61 and P62 need an underlying implementation check. Treat P78 and P82 scale data as dependent. P74, P83 and P84 cite the same literature without establishing shared code. For other rows independence remains unproven unless separately demonstrated.

## Register

[REF16 tasks](luthier2-plan.md#external-comparisons) cover each eligible comparison and every conditional build candidate. Batch 13 added P86, bringing the roster to four replayed hosts, 31 engine candidates, 16 tool candidates and 35 holds.

Batch 12 classified four replayed hosts, 30 instrument build candidates, 16 numerical fixture candidates and 35 holds. Engine and Tool rows are unbuilt in this audit. Hold rows have no validated build.

| ID | Project | Pin | Route | Code terms | Build evidence or next control |
|---|---|---|---|---|---|
| P01 | [FrankenSim](luthier2-sources.md#frankensim) | `f6740452b0c1` | Hold | Rider | Restricted concepts only. Exclude from builds and sample targets. |
| P02 | [Resonant Grand](luthier2-sources.md#resonant-grand) | `1f0ba8f7daed` | Replay | MIT | Grand C++ host. Keep the generated board table pinned. P02a uses a separate reduced restrike control. |
| P03 | [PMS](luthier2-sources.md#pms) | `e788369a3627` | Replay | MIT or Apache-2.0 | Rust cello replay. XA07 and XA05 separately tested reduced lip and breath controls. |
| P04 | [Pajupilli](luthier2-sources.md#pajupilli) | `066976b4340e` | Replay | Apache-2.0 | RE32 missed six intact phase checks. XA29 and RE39 qualified the matched reference across 32 attacks. |
| P05 | [DustyTable](luthier2-sources.md#dustytable) | `95db756f1563` | Replay | MIT DSP | Standalone mechanics and vinyl DSP only. XK07 uses a mechanical analogy. No music or bundled assets. |
| P06 | [stk](luthier2-sources.md#stk) | `6aacd357d762` | Engine | STK notice | Build a bowed loop without sample assets. Group STK-inspired junctions with P29. |
| P07 | [BowedStringJUCE](luthier2-sources.md#bowedstringjuce) | `e1d701beb5ab` | Hold | Unknown | JUCE friction demonstration. Check project rights separately from JUCE. |
| P08 | [ness](luthier2-sources.md#ness) | `14c7b47e4cb3` | Engine | MIT | NESS network solver. P13 generates inputs for this same solver. |
| P09 | [faustlibraries](luthier2-sources.md#faustlibraries) | `ed5bc32ef5f6` | Hold | Per file | Faust pluck ports. Resolve library exceptions and generated DSP terms first. |
| P10 | [ddsp-piano](luthier2-sources.md#ddsp-piano) | `e868b7ccd3fe` | Engine | Apache-2.0 | IR10 isolated the oscillator bank under analytical strike envelopes. Checkpoint rights and learned velocity mapping remain separate. |
| P11 | [Moan](luthier2-sources.md#moan) | `9019bcb0ac50` | Hold | Mixed | Check ProWave and workstation terms separately before reed comparison. |
| P12 | [cppBrass](luthier2-sources.md#cppbrass) | `40be9586d73f` | Hold | Unknown | P12a verified local spatial interpolation only. No upstream build or dynamic remeshing. |
| P13 | [Ness-Brass-Interface](luthier2-sources.md#ness-brass-interface) | `09ffe84648f2` | Hold | Unknown | NESS input generator only. Do not count as a second renderer. |
| P14 | [OpenWInD](luthier2-sources.md#openwind) | `0.12.4` | Tool | GPLv3 | REF01 regenerated hose columns. P60a tested steps. NF14 matched reserved extrema but tied on the closed control. |
| P15 | [jaxdiffmodal](luthier2-sources.md#jaxdiffmodal) | `6980979dfb8a` | Tool | GPLv3 | Spatial modal gradients. Keep VKPlate and VKGong reference links explicit. |
| P16 | [flamo](luthier2-sources.md#flamo) | `bf93df28b3aa` | Tool | MIT | Delay and scattering attenuation. Use an impulse response. |
| P17 | [ddsp](luthier2-sources.md#ddsp) | `676aa9d8016e` | Tool | Apache-2.0 | Spectral analysis on synthetic signals. P10 belongs to this method family. |
| P18 | [chowdsp_wdf](luthier2-sources.md#chowdsp_wdf) | `1df5843aef2c` | Tool | BSD-3 | Wave digital port update test. Compare P24 with matched component histories. |
| P19 | [VKPlate](luthier2-sources.md#vkplate) | `bf842a6dd775` | Tool | GPLv3 | Plate eigenvectors. Check basis alignment before comparing with P15. |
| P20 | [magpie-python](luthier2-sources.md#magpie-python) | `9779bbd9f461` | Tool | GPLv3 | Spatial mode fit. Hold out modes and compare with the P15 family. |
| P21 | [VKGong](luthier2-sources.md#vkgong) | `35dfbf41f0f9` | Tool | CC BY-SA 4.0 | Gong modal conversion. Check code and data scope separately before capture. |
| P22 | [ChowKick](luthier2-sources.md#chowkick) | `4a11869c961f` | Engine | BSD-3 | Pulse and filter. Check WDF component origins against P18. |
| P23 | [BYOD](luthier2-sources.md#byod) | `1cf22b6ac802` | Tool | GPLv3 | Scanner taps in isolation. Compare channel phase with P26. |
| P24 | [WaveDigitalFilters](luthier2-sources.md#wavedigitalfilters) | `f391774967fa` | Tool | GPLv3 | Circuit memory. Use pulse pairs alongside P18. |
| P25 | [flute-thesis](luthier2-sources.md#flute-thesis) | `7294fe5410f0` | Hold | Unknown | P25a checked an isolated head and chimney with two local solvers. Thesis permissions remain unresolved. |
| P26 | [setBfree](luthier2-sources.md#setbfree) | `39a2106444ed` | Engine | [GPLv2 text](https://github.com/pantherb/setBfree/blob/39a2106444ed253912ccae10ee0e2ec1476f5863/COPYING) | Tonewheel leakage and foldback without preset or performance assets. |
| P27 | [dexed](luthier2-sources.md#dexed) | `6b85c8e3f81e` | Engine | [GPLv3 text](https://github.com/asb2m10/dexed/blob/6b85c8e3f81e461b32372007660156bf88479ed8/LICENSE) | DX engine derived from P28. Use a local synthetic patch. |
| P28 | [music-synthesizer-for-android](luthier2-sources.md#music-synthesizer-for-android) | `f67d41d313b7` | Engine | [Apache-2.0](https://github.com/google/music-synthesizer-for-android/blob/f67d41d313b7dc85f6fb99e79e515cc9d208cfff/COPYING) | Android FM feedback. Group with P27 when measuring agreement. |
| P29 | [violino](luthier2-sources.md#violino) | `50a2123c1191` | Engine | MIT or Apache-2.0 | STK-inspired bow junction. Group with P06. |
| P30 | [GuitarPhys](luthier2-sources.md#guitarphys) | `5b77d47ded77` | Engine | MIT declaration | GuitarPhys slides. Compare at matched fret crossings. |
| P31 | [GayageumSynth](luthier2-sources.md#gayageumsynth) | `3f7348eb6596` | Engine | MIT notice | Gayageum. Check JUCE packaging and separate bridge position from damping. |
| P32 | [Yaybahar](luthier2-sources.md#yaybahar) | `53cb71b46550` | Hold | Unknown | Distributed springs. Test reciprocal load with independent local branches. |
| P33 | [cellophysicalmodelling](luthier2-sources.md#cellophysicalmodelling) | `8eabb464c69e` | Hold | Unknown | Cello delay loop. Trace whether vibrato changes the addressed sample. |
| P34 | [qiano](luthier2-sources.md#qiano) | `36513417ddbb` | Engine | GPLv2 text | IR34 matched the isolated hammer at the held escape time. An imposed wave supplies the return. |
| P35 | [fan455 piano synthesis](luthier2-sources.md#fan455-piano-synthesis) | `ea868d57794b` | Tool | MIT | NF35 compared isolated PlateModel entries on an independently tagged mesh. Reject the upstream rib selector. |
| P36 | [jstolberg rhodes](luthier2-sources.md#jstolberg-rhodes) | `dedf7156f159` | Hold | Unknown | Rhodes pickup fit. Require independent recording rights. |
| P37 | [Tines](luthier2-sources.md#tines) | `32449a40061f` | Hold | Unknown | Delayed string feedback. A tine label does not establish tine mechanics. |
| P38 | [synxylo](luthier2-sources.md#synxylo) | `d0c3d0b73c65` | Hold | MIT wrapper | Node syntax only. Check stmlib, Csound mode and Elements ancestry before execution. |
| P39 | [Voc](luthier2-sources.md#voc) | `35b38ac3f7f9` | Engine | MIT core | Voc follows Pink Trombone. Keep CWEB, generated C and documentation terms distinct. |
| P40 | [Dizi Modeler](luthier2-sources.md#dizi-modeler) | `39400601cd54` | Hold | Unknown | P40a and P40b isolated the membrane branch. The reciprocal test uses synthetic oscillators. Output rights unresolved. |
| P41 | [Openhorn](luthier2-sources.md#openhorn) | `7dbf224c3fbf` | Engine | Apache-2.0 | IR41 passed three trumpet starts using settled pressure. No full signal-chain comparison. |
| P42 | [Physical Modeling Saxophone](luthier2-sources.md#physical-modeling-saxophone) | `a9218f6fa32f` | Hold | Unknown | P42a and P42b tested apex and filter mechanisms independently. Verify upstream patch scope. |
| P43 | [Aulos](luthier2-sources.md#aulos) | `2423fea3e269` | Engine | AGPLv3 port | IR43 verified isolated MIT reed DSP re-entry. Plugin lifecycle excluded. |
| P44 | [Tao](luthier2-sources.md#tao) | `2b0941882bd5` | Engine | GPLv2 text | P44b matched isolated recontacts. IR44 still requires the separate grid comparison. |
| P45 | [Darbuka Plugin](luthier2-sources.md#darbuka-plugin) | `64087aa57a35` | Hold | Unknown | Hand drum. IR and plugin rights need separate checks. |
| P46 | [Los Platos](luthier2-sources.md#los-platos) | `ecfc416508ec` | Engine | MIT | Disting NT cymbal. Check SDK and obtain a standalone DSP path first. |
| P47 | [Bell Web](luthier2-sources.md#bell-web) | `5dbe57c93a25` | Hold | Unknown | Doublet beating. Compare against local constant-energy modal pairs. |
| P48 | [FM1 Fimba](luthier2-sources.md#fm1-fimba) | `16acfea57c74` | Engine | GPL-3.0-only | Kalimba aperture. Hold excitation fixed. |
| P49 | [Balatube](luthier2-sources.md#balatube) | `716ee260e650` | Engine | GPLv3 | VCV bar and tube. Isolate the Rack dependency. |
| P50 | [PercPhysicalModel](luthier2-sources.md#percphysicalmodel) | `95f75f291825` | Hold | Unknown | Plate and membrane. Use independent thickness controls. |
| P51 | [Resonarium](luthier2-sources.md#resonarium) | `a4004aa67f15` | Engine | GPLv3 | Waveguide bank. Track silent advancement across reassignment. |
| P52 | [GutterSynth](luthier2-sources.md#guttersynth) | `fb481d47336c` | Engine | GPLv3 | SuperCollider feedback. Separate resets from stable limit cycles. |
| P53 | [Bing Bong](luthier2-sources.md#bing-bong) | `59fe2a46a1b4` | Hold | Unknown | Embedded FM drum. Separate modulation sidebands from glide. |
| P54 | [Chimera Brass](luthier2-sources.md#chimera-brass) | `bae38435424b` | Engine | MIT code | IR54 matched pressure summaries at both ports after two waits. Piston only, no assets. |
| P55 | [Margaret Hopkins’ trumpet continuation examples](luthier2-sources.md#margaret-hopkins-trumpet-continuation-examples) | `31da66f5a3c7` | Hold | Unknown | P55a verified growth and delayed attack locally. Manlab dependency and thesis rights unresolved. |
| P56 | [PeakPickingTools](luthier2-sources.md#peakpickingtools) | `89485c46ae52` | Tool | MIT code | NF56 prescribed poles. P56a identified both pairs on synthetic responses. No measured fit. |
| P57 | [SlideGuide](luthier2-sources.md#slideguide) | `9bed57cab850` | Tool | MIT | NF57 verified the first three roots and absolute impedance scaling under matched slope. |
| P58 | [Gabriel’s Horn](luthier2-sources.md#gabriels-horn) | `fba660ed673d` | Tool | MIT | NF58 passed two-mode pressure and power on a disk. Diagonal loads failed. |
| P59 | [Brazz](luthier2-sources.md#brazz) | `5c122f1f166f` | Engine | MIT | IR59 failed high-band power on all three starts. P59a verified an independent pre-shock control. |
| P60 | [Simplified Trumpet Lab](luthier2-sources.md#simplified-trumpet-lab) | `17bdf7805593` | Hold | Unknown | REF01 used P14 for a fresh calculation. Historical table rights and provenance remain open. |
| P61 | [calcimp-python](luthier2-sources.md#calcimp-python) | `2f31dd9bf513` | Hold | Unknown | REF02 confirmed diameters. Branch closure and common C core with P62 remain unverified. |
| P62 | [calcimp-R](luthier2-sources.md#calcimp-r) | `8d4b96f608fa` | Tool | MIT wrapper | R terminations. Confirm underlying solver terms and lineage with P61. |
| P63 | [Virtual Trumpet](luthier2-sources.md#virtual-trumpet) | `8695404f5137` | Hold | Unknown | Design bibliography. Sine output is unsuitable as a physical brass target. |
| P64 | [Woodwind and Brass Physical Modelling Synthesizer](luthier2-sources.md#woodwind-and-brass-physical-modelling-synthesizer) | `f9734fe18603` | Hold | Unknown | Plugin winds. Separate mouthpiece and resonator assumptions. |
| P65 | [Trombolese](luthier2-sources.md#trombolese) | `f57b50fae197` | Engine | GPLv3 text | IR65 missed a crossover. XA28 and RE38 recovered it as a transient. No sustained switch established. |
| P66 | [Flute Physical Modelling](luthier2-sources.md#flute-physical-modelling) | `d0fbe3c1f943` | Engine | MIT subset | Brochec flute. Exclude third-party files. Check shared literature with P85. |
| P67 | [Flute_DigitalWaveguide](luthier2-sources.md#flute_digitalwaveguide) | `5818e83915a2` | Engine | GPLv3 text | JUCE flute. Isolate the cubic return and check framework terms. |
| P68 | [ts-flute](luthier2-sources.md#ts-flute) | `a3358fc5ed93` | Hold | Unknown | Pan flute. Separate oscillator tuning from pipe tuning. |
| P69 | [FlutePhysicalModel](luthier2-sources.md#flutephysicalmodel) | `7dda205a7796` | Hold | Unknown | Max sigmoid path. Check running host and patch permissions. |
| P70 | [Air Column Modeling Toolkit (ACMT)](luthier2-sources.md#air-column-modeling-toolkit-acmt) | `122453847896` | Hold | Unknown | REF04 and XA04 checked toolkit versions and losses. P70a matched the directed solver. P70b tied upper peak bins at one spacing. |
| P71 | [ClarinetModelling](luthier2-sources.md#clarinetmodelling) | `77c634017adb` | Hold | Unknown | REF04 verified control encoding. P71a missed its swept-flow peak target in a local reduced model. |
| P72 | [Sheng free-reed simulator](luthier2-sources.md#sheng-free-reed-simulator) | `f4885093cca8` | Hold | Unknown | REF05 separated assumptions from attributed reed inputs. Shares ACMT with P70. |
| P73 | [Dynamics of a cylindrical reed instrument](luthier2-sources.md#dynamics-of-a-cylindrical-reed-instrument) | `2f3501b1d0d1` | Hold | Report only | REF05 recovered the stability condition. Equation 27 and the numerical listing disagree. |
| P74 | [Oscilla physical oboe](luthier2-sources.md#oscilla-physical-oboe) | `10a1536a099b` | Engine | Apache-2.0 | IR74 verified the closed-key attack with nonzero staple loss. |
| P75 | [Breathz](luthier2-sources.md#breathz) | `669972be48e3` | Engine | MIT | IR75 verified independent resonance changes in the bassoon voice. Presets share the reed loop. |
| P76 | [Yvhann bassoon and clarinet acoustics](luthier2-sources.md#yvhann-bassoon-and-clarinet-acoustics) | `7e579adbf5c5` | Tool | MIT | NF76 compared cylinder and frustum pressure fields. P76a checked stepped-field convergence and peak spacing. |
| P77 | [ImpedanceCalculation](luthier2-sources.md#impedancecalculation) | `aeb4f10df492` | Hold | Unknown | P77a verified synthetic calibration with known states. External data rights remain unresolved. |
| P78 | [unsampled-piano](luthier2-sources.md#unsampled-piano) | `e1d7886ec9e3` | Engine | [GPLv3 text](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/LICENSE) | IR78 reproduced the concert scale transition on the pinned Rust engine. Verify actual wire sections separately. |
| P79 | [open_grand](luthier2-sources.md#open_grand) | `f1e77c0a900c` | Engine | [MIT](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/LICENSE) | IR79 matched the independently rendered bass setback comparison. Physical setbacks remain unverified. |
| P80 | [forte](luthier2-sources.md#forte) | `6428c4d0b9e2` | Engine | [MIT](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/LICENSE) | IR80 clearance unsupported on the grand. P80b checks horizontal sensitivity of the bridge piezo. |
| P81 | [bBpiano](luthier2-sources.md#bbpiano) | `3df959f31081` | Hold | [Custom CLI license](https://github.com/opus-arc/bBpiano/blob/3df959f310811a2c2cfcf6116568b697834ff8be/LICENSE) | Bibliography only. Qualify separate Plath dataset terms. |
| P82 | [soundgen](luthier2-sources.md#soundgen) | `4f2723c55373` | Hold | Apache-2.0 plus Klang | RT-0425 transcription shared with P78. Original data rights unverified. |
| P83 | [LumiViz](luthier2-sources.md#lumiviz) | `299866174dbb` | Hold | MIT or Apache plus dependencies | P83a remains open. Secondary geometry only, unverified file terms and separate BASS dependency. |
| P84 | [cantus-daw](luthier2-sources.md#cantus-daw) | `9a0a1cdde517` | Hold | MPL and GPL by crate | Design notes only. Shared Almeida reference with P74 and P83. |
| P85 | [flute-lv2](luthier2-sources.md#flute-lv2) | `f9c46c8a4a38` | Hold | Unknown | Faust flute. Separate shared literature with P66 from code lineage. |
| P86 | [synthetic-instruments](luthier2-sources.md#synthetic-instruments) | `a4edc872ce74` | Engine | MIT | IR86 covered closed-vent first-register pressure. Shared Almeida citation. |
| P87 | [algo-piano](luthier2-sources.md#algo-piano) | `a1fe3bec9222` | Hold | Check code and archive terms separately | Plath report only. Shared data with P81. |
| P88 | [FastBowedString](luthier2-sources.md#fastbowedstring) | `9b7c9ffbd52a` | Engine | MIT, verify JUCE build | Fixed pressure and speed, unseen bow position. Related to P07. |
| P89 | [diff-apf](luthier2-sources.md#diff-apf) | `3c3eb98dc758` | Tool | MIT, check PyTorch and torchaudio | Synthetic allpass and delay only. |

REF17 repeated GitHub searches for physical modeling of flute, piano, brass, drum and violin, then followed a focused bowed synthesis search, the PMS bibliography and the Plath DOI. The total is 89 projects. [Batch 14](luthier2-reference-controls.md) independently executed the P06 host and isolated P56 and P62 functions. Engine and Tool labels retain the original dispatch classification.

Batch 15 compared seven more tool outputs with native services. The
[modal and scattering controls](luthier2-ports.md) cover NF15 and NF16.
The [signed attack and tail controls](luthier2-bandwidth.md) cover NF17.
The [circuit controls](luthier2-circuits.md) cover NF18, NF23 and NF24.
The [delay and dispersion study](luthier2-dispersion.md) covers NF89.
Each used two matching process captures of the pinned calculation.
These isolated probes do not establish equivalence of the surrounding
plugins. Eight numerical fixtures and 31 instrument comparisons remain.

Batch 16 ran four new instrument comparisons and two numerical fixtures.
[IR41 and IR59](luthier2-brass-starts.md) separated register agreement
from missing high-frequency power. [IR54 and IR65](luthier2-vent-controls.md)
tested a sealed piston return and a register crossover. [NF57 and NF58](luthier2-bore-controls.md)
covered ideal flare and coupled aperture loads. The fresh OpenWInD column
check reuses P14 and leaves NF14 open. The [RE32 retry](luthier2-wave-retry.md)
uses the existing P04 engine. Six numerical fixtures and 27 instrument
comparisons remain before counting retries. Route labels preserve the
original audit and do not confer redistribution rights.

Batch 17 added [NF76](luthier2-duct-studies.md), leaving five numerical
fixtures and 27 instrument comparisons before retries.
[XA29 and RE39](luthier2-face-clock.md) and [XA28 and RE38](luthier2-register-tracks.md)
reused P04 and P65. The [ACMT checks](luthier2-hole-network.md) and
[Dizi branch study](luthier2-duct-studies.md) include isolated numerical
probes of P70 and P40. Their original Hold status remains in place for
the direct comparison campaign. Neither probe establishes redistribution
rights for a source tree or instrument recording. The [reed tests](luthier2-reed-motion.md)
use analytical controls independently of external build eligibility.

Batch 18 closed [IR10](luthier2-piano-partials.md), [IR34](luthier2-felt-contact.md),
[NF35](luthier2-piano-support.md) and [IR78 and IR79](luthier2-winding-probes.md).
Four numerical fixtures and 23 instrument comparisons remain before
retries. IR80 is one of these. The grand engine senses force beneath
the bridge, so [P80b](luthier2-piano-partials.md) tests a distinct
pickup question and does not close IR80.

Batch 19 closed [IR30](luthier2-string-release.md) and
[IR31](luthier2-pluck-transfer.md). The pinned GuitarPhys Rust host supplied
release and fret contact observations, with no audio comparison. The isolated
GayageumSynth string supplied two bridge moves and a stationary control at
fixed damping. Neither comparison tests a complete plugin. Four numerical
fixtures and 21 instrument comparisons remain before retries.

Batch 20 closed [IR08](luthier2-bow-spatial.md) on the NESS moving
finger network and [IR29](luthier2-bow-return.md) on the violino
pre-body junction. These direct probes leave four numerical fixtures
and 19 instrument comparisons before retries.

Batch 21 closed [IR51](luthier2-bridge-loading.md) with the Resonarium
solo lane across two kinds of silence and [IR52](luthier2-string-feedback.md)
with GutterSynth's actual Duffing oscillator and one active band.
[GayageumSynth](luthier2-course-motion.md) also supplied a two-string
host for P31a. Four numerical fixtures and 17 instrument comparisons remain
before retries.

Batch 22 closed [NF19 and NF20](luthier2-bar-bending.md) with VKPlate
and MAGPIE, [NF21](luthier2-gong-motion.md) with the VKGong kernel on
synthetic modes and [IR49](luthier2-bar-impact.md) with the Balatube
voice host. One numerical fixture and 16 instrument comparisons remain
before retries.

Batch 23 closed [IR22](luthier2-drum-drive.md) on the ChowKick linear
resonator, [IR44](luthier2-palm-motion.md) on an off-node Tao strike
and [IR46](luthier2-cymbal-motion.md) on Los Platos crash pressure.
One numerical fixture and 13 instrument comparisons remain before retries.

Batch 24 closed [IR48](luthier2-grip-cavity.md) on the FM1 Fimba left
body path with identical analytical tine input. The held 73% cover
comparison excludes excitation and effects. One numerical fixture and
12 instrument comparisons remain before retries.

Batch 25 closed [IR26](luthier2-pipe-ranks.md) on setBfree terminal
routing and relative drawbar level, [IR27 and IR28](luthier2-choir-source.md)
on related Dexed and Android scalar kernels and [IR39](luthier2-tract-motion.md)
on a silent-drive Voc closure release. The two FM hosts have identical
baseline output and count as one lineage. One numerical fixture and eight
instrument comparisons remain before retries.

Batch 26 completed [NF14](luthier2-vent-sweep.md) with a refuted
strict improvement claim and closed [IR66 and IR67](luthier2-flute-loop.md),
[IR86](luthier2-apex-motion.md) and [IR88](luthier2-bow-update.md).
No numerical fixtures remain untested. Four original engine comparisons
remain before retries, IR43, IR74, IR75 and IR80.

Batch 27 closed [IR43](luthier2-pipe-reentry.md), [IR74](luthier2-staple-motion.md)
and [IR75](luthier2-bassoon-bell.md). IR80 remains open. The pinned
[grand parameters](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/native/instruments/grand/grand-params.h#L99-L101)
offer pickup blend, sideways sensitivity and preamp resistance. None
sets the requested distance between a short string and pickup.
