---
name: wiggle-conformance
description: Implement or validate Submediant's Wiggle VM audio graph, sequence playback, or separately versioned visual interoperability.
---

# Wiggle conformance

Read [WIG-01 through WIG-04](../../../docs/requirements/wiggle-interop.md).

1. Pin the upstream VM revision and fixture expectations. Write down the versions and operation set in scope. Separate source graph assets, timeline operations, expected output, and references to external inputs.
2. Reproduce the reference behavior in Python without recomposing the input. Compare frame counts and canonical output hashes on deterministic audio cases; exercise rounding, trims, timed overlaps, and a room/filter window boundary. Test altered digests, unsupported versions, invalid graphs, and broken pins.
3. If visual support is included, resolve the actual upstream visual format independently. Test synchronization, expected frame count, and independently authored reference fixtures. Do not derive a visual conformance claim from passing audio checks.
4. Update the supported-scope matrix, user-facing commands, and consolidated checks together. Report any skipped or unsupported behavior rather than presenting the implementation as universal parity.

Explicit editorial variants follow [PFI-04–05](../../../docs/requirements/performance-interpretation.md).
Keep them in the offline authoring adapter, verify the exact original and approved
WAV first, and retain source assets/ordering/gain modes and VM semantics. Normal
playback cannot bypass its pin. Only the named zero-digest candidate path computes
a draft's new WAV pin; reload serialized variants and verify them normally. Test
fractional milli/ratio and zero gains, source tampering and independent drafts.
Full-video verification uses the newly pinned mix; original single pins remain intact.
