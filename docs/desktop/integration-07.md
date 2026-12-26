# Desktop 0.7 integration

This preview combines #13 with research snapshots #14, #15 and #16. Historical reports and examples describe the source revisions. ADR-0007 was proposed at the time of this preview. No physical receiver or operational data was used.

## S17

Fixed-height event rows avoid recalculating every row on repaint. Large time ranges use sparse statistics and a bounded slider. The schedule reader verifies file identity, consumed bytes on modification time changes and the previous row before continuing. This is a consistency check for ordinary append-only producers. It is not an authenticity check or a lock. A producer that preserves timestamps and the boundary row could still evade detection.

CSV records include the actual frame frequency, rate and sequence when provided. During retuning these can describe the previous tuning. The age is based on host time. The count of late and repeated LAB LIVE sequence numbers uses a bounded recent history. Rejecting gaps above a million and timestamps over a day into the future is a local demo policy. Opening another schedule prompts for unsaved rows. Reset, filter changes and closing still discard rows. Export first.

The Windows packaging workflow also runs the S17 tests on Linux with Qt. The defect tests are now ordinary regression tests. Original evidence is in [the review](../../research/s17/bug-register.md).

## S16

The S16 audit baseline is preserved. The new regression expects exactly one semantic change from that baseline, the special X=1 FRMCS network label. X=1 keeps the unknown running number while X=2 and X=3 reject the all-F spare. S16-009 remains visible. For a version 2.0 train packet 2 the inspector retains the layout for diagnostics even though the message is rejected. The reference treats the content as opaque. No new support for that packet is implied.

New exports include fx1 content IDs and a SHA-256 digest of ordered decoded leaves. Replay resolves by fixture name and content even when the list moves. Identical duplicate names with the same input are equivalent here. The digest is sensitive to changes in display text and field structure. It does not cover issue lists or authenticate results. Old exports fall back to positional lookup and verdict comparison. Full offline comparison remains available in [S16](../../research/s16/README.md).

## S15

E08 now chooses the latest delay within 1e-12 of the maximum. This resolves the symmetric tie while retaining the committed experiment. Default OpenBLAS and the Sandybridge, Haswell and Nehalem kernel selections on one Linux host reproduced 12911 and 9152 errors at 10 and 12 dB. Other floating-point quantities matched the existing tolerances. These are not tests on separate CPUs.

The desktop spectrum helper now uses FFT bin spacing, estimates background from mean linear power below a median-relative cutoff and guards the width estimate against isolated noise peaks. This heuristic assumes a noise-dominated spectrum. Broad signals and nonuniform noise require separate validation. This helper is distinct from the RSP1B measurement panel. Tunnel roughness remains open in [S15](../../research/s15/discrepancies.md).

## Table benchmark

In an offscreen Linux test with 10000 bundled events, the S17 benchmark with production row heights measured 9.9999, 10.0008 and 10.0011 events/s in eight-second windows starting near 100, 5100 and 9800 rows. All indices matched. Between checkpoints the table was filled without real-time pacing. This was not a 17-minute soak. Clearing the current selection before resetting the table, with signals and updates blocked during the reset, reduced reset time from 24564 ms to 81 ms on this host. The original S17 benchmark explicitly turned off uniform heights for its first pass. The integrated benchmark now retains the application default.
