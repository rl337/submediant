# Current marimba

Marimba has one supported packaged sound: the accepted damping-corrected model.
Ordinary `kind: "marimba"` JSON and `MarimbaDefinition` both use it. There is no
runtime profile selector. Older unversioned descriptions now play this current
sound; historical playback is not a compatibility promise.

The correction changes only effective decay envelopes. Pitches, mode amplitudes,
contact excitation, score velocities and native synthesis are unchanged. On the
previously examined development recordings, decay-shape error improved 31.0%,
with an accepted 1.9% increase in the broader spectral/temporal/level objective.
The full correction failed balance guards; the accepted model uses 30% of that
log-space correction. These are engineering checks, not independent validation
or uniquely measured physical parameters.

The package retains 24 current response pins and one JSON resource. Its `v2`
filename identifies provenance; it is not a menu of supported versions.
`marimba-equipment package` verifies the current pins and cannot regenerate an
obsolete profile. Native block/spool determinism and the existing xylophone pins
remain checked. Physical dimensions and reference redistribution licensing remain
unresolved.

The old profile is available from Git commit
`341fe9763d0e1b74881369af6199059c4bb87a9f`, path
`src/submediant/data/marimba/register-v1.json`, blob
`f053372b7c806e6064cf00bbb72f3a025e0f22dc`.
Its SHA-256 is
`36582c5d0351665b6d09e820f2b518681d3bccd88af39ccf1557e9df6b2feb97`.
Historical research uses a separate ignored baseline artifact, never a fallback
inside the runtime loader. Frozen experiments and earlier audio remain intact.
Recover that artifact with `python3 scripts/marimba_baseline_archive.py prepare`;
the command reads the immutable Git blob and checks its SHA before writing.
