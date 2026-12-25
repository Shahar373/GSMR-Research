# Findings

The results that matter most, with their evidence. "Verified" means verified against documents, not equipment.

| # | Finding | Class | Where |
|---|---|---|---|
| 1 | GSM-R is a Release 1999 selection plus listed later change requests. The newest 3GPP text is the wrong reference | `VERIFIED_PRIMARY` | [Landscape](../../docs/00-foundation/standards-landscape.md) |
| 2 | "R-GSM" in the standard is 876-915 MHz, not the 4 MHz railway band | `VERIFIED_PRIMARY` | [Spectrum](../../docs/02-rf-physical-layer/01-spectrum.md) |
| 3 | The physical layer is unchanged GSM. What is railway-specific is band, coverage probability, receiver robustness and time limits | `VERIFIED_PRIMARY` for the parts, `DERIVED` for the summary | [Architecture 5](../../docs/01-architecture/05-availability-interoperability-roaming.md) |
| 4 | For ETCS the network is not trusted for safety. EuroRadio covers corruption and forgery; delay, loss, reordering and replay are left to the ETCS application. The bearer mainly determines availability. This does not hold for the emergency call | `VERIFIED_PRIMARY` [SUBSET-037-2, 4.1.1, Annex A]; `DERIVED` for the consequence | [Data](../../docs/01-architecture/04-data-and-etcs-architecture.md) |
| 5 | Transparent 4.8 kbit/s (BS25) is the only circuit data rate required for ETCS, in SRS 16.1.0 and in SUBSET-093 v4.0.0 | `VERIFIED_PRIMARY`; the superseded v2.3.0 also asked for 9.6 kbit/s | [DISC-07](../../docs/00-foundation/discrepancies.md) |
| 6 | Requirement (500 km/h) and test profile (250 km/h) at 900 MHz do not match | `VERIFIED_PRIMARY` that both texts say so; the significance is open | [Mobility](../../docs/02-rf-physical-layer/06-channel-and-mobility.md) |
| 7 | At 500 km/h, without line of sight, a channel estimate held over one burst has an error of about −10 dB: the channel changes within the burst | `DERIVED` | same |
| 8 | Timing advance is no obstacle at railway speeds: one step per 4 s at 500 km/h | `DERIVED` | [Synchronisation](../../docs/02-rf-physical-layer/04-synchronisation.md) |
| 9 | A compliant public network can still disturb a compliant GSM-R receiver. This led to the improved receiver | `VERIFIED_SECONDARY` | [Interference](../../docs/02-rf-physical-layer/07-link-budget-and-interference.md) |
| 10 | Core redundancy restores service but does not have to preserve calls | `VERIFIED_PRIMARY` | [Availability](../../docs/01-architecture/05-availability-interoperability-roaming.md) |
| 11 | How a train moves between GSM-R and FRMCS areas is not yet specified in the architecture document. TS 103 765-3, 7.1.4.1, has an on-board procedure only; all applications of a train use one system at a time | `VERIFIED_PRIMARY` | [FRMCS](../../docs/01-architecture/06-migration-and-frmcs.md) |
| 12 | Welte's talk is mostly right; eleven statements need correction, precision or confirmation | `VERIFIED_PRIMARY` per item | [Cross-check](../../docs/references/welte-episode-11-cross-check.md) |
