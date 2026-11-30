# Rickshaw Stop room research

Research date: 2026-11-29. Target era: approximately 2008–2009, as recalled by
the maintainer. Status: source dossier for an authored early-reflection preset, not a measured
interior model or an accepted acoustic replica. See the [preset assumptions](../architecture/recording-studios.md#preset-assumptions-and-limits).

## Supported dimensions

The venue is at 155 Fell Street, San Francisco. A 2021 planning packet for the
adjacent development at 159 Fell labels the east neighbor as 155 Fell Street,
block 0834 / lot 016, two stories, music venue. Its **lot size is 27 ft 6 in by
120 ft**, equivalent to **8.382 m by 36.576 m**. These are parcel dimensions,
not measured clear interior dimensions or the performance-room footprint.

The maintainer accepts treating the building envelope as unchanged between the
planning drawing, the supplied photographs and the target-era shows. Use this
as an authored continuity assumption. It does not turn the parcel boundary into
the clear interior audience-room dimensions or establish unchanged partitions.

Source: [SF Planning packet, existing site plan A1.00, PDF page 39](https://commissions.sfplanning.org/cpcpackets/2019-012676DNX.pdf#page=39).
The drawing is dated 01.08.21. The label and dimension context were visually
checked against a rendered page, rather than inferred from the neighboring
development's own floor plans. Later plans do not by themselves establish the
2008–2009 interior arrangement.

The venue's own description gives **4,000 sq ft total, including a 1,000 sq ft
mezzanine** (approximately 371.6 and 92.9 square metres). Subtraction suggests
about **3,000 sq ft / 278.7 square metres downstairs overall**, but that is an
inference from rounded published areas. It is not the audience floor area:
stage, circulation, bar, service spaces and other uses need accounting.

Source: [Rickshaw Stop, About](https://rickshawstop.com/about/). The same source
describes a former TV studio, high ceilings, large red curtains and a balcony.
It supplies no numerical ceiling height or stage dimensions.

## Target-era recollections and remaining unknowns

The maintainer recalls a small stage up front, a brick building and bare concrete
floors around 2008–2009. Retain these as explicitly memory-based model inputs,
pending period photographs or plans. Brick construction does not establish which
interior surfaces were exposed or covered, and a photo of a floor alone may not
establish its substrate or finish.

Further maintainer recollections place the stage at one far end of the long,
narrow room. It occupied almost the entire end wall, leaving enough clearance
for a rear door to open and for people to pass. This recollection does not
establish a verified egress width or compliance with any fire regulation.

The maintainer, a little under six feet tall, remembers the stage edge as about
chest height and photographing performers comfortably from a standing position.
An initial authored height estimate is approximately 4 ft / 1.2 m, with an
uncertainty range of roughly 3.5–4.5 ft / 1.05–1.35 m. These are interpretations
of the recollection, not sourced measurements.

Remembering an early-career Silversun Pickups show, the maintainer describes a
drum kit comfortably at the rear, other instruments abreast in front of it,
and space for the lead singer to walk across the stage. The performance/date
has not been independently verified. Treat this as a spatial constraint rather
than a numerical measurement: the stage accommodates rear drums and a front
performance line with lateral movement. The singer may share that front line;
do not assume a separate third lane from this account alone.

The maintainer selected **14 ft / 4.2672 m stage depth** as the authored model
assumption, based on the described arrangement. Use that value for the first
layout; the earlier 12–16 ft range records estimation uncertainty, not a request
to vary the chosen depth. This is an accepted design assumption, not a measured
reconstruction or an acoustic calibration bound. Keep stage width tied to the still-unknown interior width
minus the still-unknown door passage, rather than the parcel width. Performer,
instrument and microphone heights should be relative to the raised platform.

The maintainer authorizes using people and recognizable objects in the supplied
photographs as approximate scale references for stage height and depth. Keep the
current nominal height of about 1.2 m and selected depth of 4.2672 m as provisional
authoring values until a defensible reconstruction supports a revision. The
images have perspective, crop and occlusion uncertainty: compare references at
similar depth, account for camera elevation and distinguish people on the stage
from people on the audience floor. Unknown person heights, hidden feet and an
unclear rear stage boundary prevent a reliable direct pixel-ratio measurement
from these screenshots alone. Any later estimate should report a range and its
reference assumptions, not centimetre-level photographic accuracy.

The maintainer also recalls little sound-absorbing material on the walls and
substantial audible echo. The initial acoustic target is therefore a reflective,
lightly treated space with prominent room reflections. Treat this as qualitative
listening recollection: it does not establish absorption coefficients, scattering,
frequency-dependent decay times or the presence of distinct repeat echoes versus
diffuse reverberation. Audition both transient reflections and the decay against
that remembered character as the model develops.

The venue's published red curtains remain a separately sourced feature. Their
coverage, placement and deployment in 2008–2009 are unknown; do not turn them into
blanket wall absorption or omit them solely to make the room more reflective.

The maintainer selects heavy, pleated theatrical stage drapes—the kind used as
closing curtains in a stage production—as the authored curtain material class.
Use that class for the first preset, rather than thin domestic curtains. This
is a modeling assumption, not identification of the photographed fabric. Exact
fiber, mass per area, backing, fullness, wall air gap and frequency-dependent
absorption remain unknown. Keep curtain coverage/deployment separate from its
material response; do not treat every boundary as curtained or as fully absorbing.

After viewing the photographs, the maintainer recalls curtains at the shows too,
but often a much sparser audience than pictured. The intended first Rickshaw
configuration is therefore a sparse standing show with curtains present and
prominent audible room sound; exact attendance and curtain coverage remain
authored inputs. Retain a crowded configuration as a separate occupancy case.
The remembered high PA level describes the listening experience, not a measured
increase in boundary reflectivity. In a linear room model, raising source gain
raises direct and reflected pressure together; it does not change absorption
coefficients or decay time. Speaker distortion/limiting, feedback and any
level-dependent material response require separate evidence and models.

General acoustic context: absorption depends on frequency, material thickness
and mounting, and reduces reflected sound without removing the direct path.
Curtains therefore need not imply a dry room, particularly across the full band.
See [OSHA's technical discussion of room absorption and reflected sound](https://www.osha.gov/otm/section-3-health-hazards/chapter-5).
This source supplies general physics, not Rickshaw-specific material values.

A firsthand [2011 concert account](https://ampoda.wordpress.com/category/uncategorized/show-reviews/page/3/)
describes a low stage. This supports investigating that feature, but supplies
neither stage dimensions nor proof of the exact earlier configuration.

Still unknown:

- Clear interior width and length of the performance space.
- Ceiling height/profile and underside height below the mezzanine.
- Measured stage dimensions and placement relative to entrance and balcony;
  authored stage depth is selected above, while width and height remain provisional.
- Mezzanine footprint, open edge, stairs and partition geometry.
- Exposed wall/floor/ceiling materials and curtain coverage in the target era.
- Room impulse responses, band-dependent decay and occupancy effects.

Do not substitute a single 27.5-by-120-foot empty box for the venue's acoustic
interior. The parcel gives an outer geometric bound, not the room volume.

## User-supplied mezzanine photograph

On 2026-11-29 the maintainer supplied a screenshot of a photograph identified as
the view from the mezzanine toward the stage. The photograph's capture date is
unknown. This is a different viewpoint from the earlier Yelp link, which the
maintainer described as looking from the stage toward the entrance. Yelp initially
blocked inspection with a device-verification page; the maintainer subsequently
supplied a screenshot of that linked image, allowing visual inspection of both
directions. The reverse view's orientation and venue identification are supplied
by the maintainer; the entrance itself is not clearly identifiable in the crop.

Visible in the supplied screenshot:

- A raised stage at the far end of the audience space, with a relatively narrow
  audience area between the camera and stage. Perspective alone supplies no
  reliable dimensions or stage-height measurement.
- Substantial pleated red curtains along both visible sides, including beside
  the stage. The walls behind them are largely concealed; exposed brick cannot
  be established from this view.
- A light-colored ceiling covering with a quilted or rippled appearance, crossed
  by exposed dark framing, pipes/cables and metal ductwork. Appearance alone does
  not establish its material, thickness, acoustic purpose or absorption.
- A foreground mezzanine railing, a crowded seated audience and a mixing desk
  on the right side of the audience area. People and chairs obscure most of the
  floor, so this image cannot establish its finish or substrate.

This evidence qualifies a bare, uniformly reflective room assumption: at least
in the photographed configuration, significant curtains and an unidentified
ceiling covering were present. Their acoustic effects remain unknown. Preserve
the maintainer's earlier echo recollection as a separate target-era observation;
visible soft-looking surfaces do not establish a short decay, and this photograph
does not prove the same curtain deployment or ceiling treatment in 2008–2009.

For the authored model, represent curtain deployment/coverage separately from the
underlying wall material, and keep ceiling treatment an explicit uncertain input.
Occupancy is also a separate comparison variable: a crowded seated event is not
evidence for the empty-room or standing-concert response. The mezzanine creates
geometry that a first shoebox approximation will omit; disclose that limitation.
No material coefficient, decay time or numerical dimension is inferred from this
image. The screenshot is not redistributed as a repository asset.

### Reverse view: stage toward entrance

The second supplied screenshot shows a densely occupied standing audience,
substantial red curtains on the right side and a smaller visible curtain area
at the upper left. A light-colored upper rear surface and dark lower rear area
are visible, but crowding, low light and the crop conceal much of the rear layout.
It does not independently locate the entrance, establish mezzanine dimensions,
or identify the substrate of the small visible floor patches. Its date and the
relationship between the two photographed event configurations are unknown.

Together the images provide opposing views of the audience space: one toward the
raised stage from the mezzanine, and the other identified as toward the entrance
from the stage. They strengthen the visual evidence for substantial curtains and
constrain a future room illustration, while leaving metric geometry and acoustic
coefficients unresolved. Neither image establishes a bare-brick interior. Keep
both photographs separate from the 2008–2009 recollections and do not assume they
document one contemporaneous configuration. Neither screenshot is redistributed.

## Excluded evidence and next steps

Rickshaw Theatre in Vancouver is a different venue. Its published 26-by-17-by-4-foot
stage dimensions do not apply to Rickshaw Stop in San Francisco. Tertiary venue
summaries with contradictory founding dates/building histories were not used to
confirm brickwork or concrete flooring.

The most useful additional evidence is a period venue technical pack, egress plan,
or interior drawing showing stage and mezzanine, followed by dated room photographs.
Until those are available, any implementation should distinguish the sourced outer
bound and published floor areas from authored assumptions. No numerical stage size,
ceiling height, reverberation time or absorption coefficients have been established
by this research. No external contact was made.

The downloaded planning packet, rendered source page and extraction notes are
local ignored evidence under `build/research/rickshaw-stop/`. Source drawings and
photographs are not redistributed as project assets.
