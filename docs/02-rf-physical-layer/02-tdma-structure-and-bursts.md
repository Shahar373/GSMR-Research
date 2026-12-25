# 2. FDMA/TDMA structure and bursts

Everything in this chapter is inherited from GSM. GSM-R changes nothing in the frame structure; what differs is how some channels are used for group calls.

## Access scheme

Each 200 kHz carrier is divided into eight time slots. A **physical channel** is a slot number on a carrier (or on a hopping sequence). Uplink and downlink are separated by 45 MHz in frequency and by three slots in time, so a mobile does not have to transmit and receive at once.

## Timing

The basic unit is the symbol period [TS-100959, 2.1]:

$$T_s = \frac{6}{1.625\times10^{6}}\ \text{s} = 3.692\ \mu\text{s}, \qquad R_s = 270.833\ \text{ksym/s}$$

| Unit | Definition | Duration |
|---|---|---|
| Quarter symbol | T_s / 4 | 12/13 µs |
| Time slot | 156.25 symbols | 15/26 ms = 576.9 µs |
| TDMA frame | 8 slots | 60/13 ms = 4.615 ms |
| 26-multiframe (traffic) | 26 frames | 120 ms exactly |
| 51-multiframe (control) | 51 frames | 235.4 ms |
| Superframe | 26 × 51 = 1326 frames | 6.12 s |
| Hyperframe | 2048 superframes | 3 h 28 min 53.76 s |

[TS-100908, 4.3]; all durations are recalculated in [test_theory.py](../../tests/test_theory.py).

<!-- diagram: frame-hierarchy.mmd -->
```mermaid
flowchart TB
    H["Hyperframe<br/>2048 superframes, 3 h 28 min 53.76 s"] --> S["Superframe<br/>1326 frames, 6.12 s"]
    S --> M26["26-multiframe<br/>120 ms, traffic and SACCH"]
    S --> M51["51-multiframe<br/>235.4 ms, control channels"]
    M26 --> F["TDMA frame<br/>8 slots, 4.615 ms"]
    M51 --> F
    F --> T["Time slot<br/>156.25 symbols, 576.9 µs"]
    T --> B["Burst<br/>normal, access, synchronisation,<br/>frequency correction, dummy"]
```

**Why 26 and 51?** They have no common factor. The idle frame of a traffic channel therefore slides across the control multiframe of a neighbouring cell, so that a busy mobile eventually sees that cell's synchronisation burst. Handover preparation depends on this. `DERIVED`

## Bursts

Lengths in symbols; each row sums to 156.25 [TS-100908, 5.2].

| Burst | Structure | Purpose |
|---|---|---|
| Normal | 3 tail, 58 data, 26 training, 58 data, 3 tail, 8.25 guard | Traffic and most control information |
| Frequency correction | 3, 142 fixed zeros, 3, 8.25 | A pure tone for frequency acquisition |
| Synchronisation | 3, 39 data, 64 training, 39 data, 3, 8.25 | Frame number and cell colour code |
| Dummy | Same as a normal burst, fixed content | Keeps the BCCH carrier at constant power |
| Access | 8 tail, 41 training, 36 data, 3 tail, 68.25 guard | First contact, when the distance is unknown |

Of the 58 data symbols per half, 57 carry coded data and one is a **stealing flag**, which says whether signalling has replaced traffic.

### Why the access burst is short

A mobile that has no timing advance yet transmits late by the round-trip time. The 68.25-symbol guard period absorbs it:

$$d_{max} \approx \frac{68.25\,T_s\,c}{2} = 37.8\ \text{km}$$

The usable limit is lower, because the timing advance field stops at 63 symbols, or 34.9 km ([chapter 4](04-synchronisation.md)).

## Spectral efficiency

Gross: 270.833 kbit/s in 200 kHz = **1.35 bit/s/Hz**. Net values are much smaller:

| Service | Net user rate per slot | Per carrier, bit/s/Hz |
|---|---|---|
| Full rate speech | 13 kbit/s | 0.52 |
| ETCS data at 4.8 kbit/s | 4.8 kbit/s | 0.19 |

Frequency reuse divides these again. The 4.8 kbit/s channel looks wasteful but buys robustness ([chapter 5](05-channel-coding.md)). `DERIVED`

## What group calls change

- One downlink channel per cell serves all listeners; the uplink of the same channel belongs to one talker.
- The notification channel (NCH) uses common control channel blocks that are reserved for access grants [TS-100908, 6.5.1].
- Listeners send no SACCH measurement reports [TS-100933, 4.2.1.1]. The network cannot hand them over; they reselect cells themselves ([chapter 8](08-handover-and-mobility-performance.md)).

The mapping of logical channels in detail is the subject of Phase 3.
