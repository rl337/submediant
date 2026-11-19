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
