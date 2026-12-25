# Hypotheses

Plausible statements that the evidence does not yet support. They must not be quoted as findings.

| ID | Hypothesis | Basis | What would refute it |
|---|---|---|---|
| HYP-01 | Above about 350 km/h, reception without a direct ray is limited by channel change within the burst and not by noise | Closed-form estimate error of −13 dB at 350 km/h, [chapter 6](../../docs/02-rf-physical-layer/06-channel-and-mobility.md) | A receiver test in a scattering channel at 500 km/h without an error floor |
| HYP-02 | On fast lines, the number of handovers determines the ETCS error-free period more than field strength | **Weakened** under SUBSET-093 v4.0.0. Original basis: handover arithmetic in [chapter 8](../../docs/02-rf-physical-layer/08-handover-and-mobility-performance.md) | Field statistics dominated by interference or fades |
| HYP-03 | 4.8 kbit/s was made the interoperable rate because of its stronger coding | Error rates in GSM 05.05 | EIRENE or MORANE change history with another reason |
| HYP-04 | For yards, slow fading and capacity are a greater risk than path loss | GSM 05.05, Table 2, allows several times more errors at 3 km/h than at 50 km/h without hopping; interleaver toy model | Measurements in stations |
| HYP-05 | Tunnel mouths need specific handover design because level and serving cell change together | Engineering reasoning | Measurements showing smooth transitions |
| HYP-06 | Early specification of redundancy was limited because group calls assume one anchor MSC | TS 103 147 cites 3GPP solutions for group calls with RANflex only from Release 7, and for GCR redundancy from Release 11 | Older ETSI or UIC work with a complete scheme |
