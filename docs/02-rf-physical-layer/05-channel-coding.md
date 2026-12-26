# 5. Channel coding, interleaving and error correction

## Principle

All channels follow one pattern: parity bits detect errors, a convolutional code corrects them, and interleaving spreads neighbouring bits over several bursts so that a fade does not wipe out a whole word. The usual result is a block of **456 coded bits = 4 bursts × 114 bits**.

<!-- diagram: coding-chain.mmd -->
```mermaid
flowchart LR
    U["User or signalling bits"] --> P["Parity<br/>error detection"]
    P --> T["Tail bits"]
    T --> C["Convolutional code<br/>error correction"]
    C --> X["Puncturing<br/>where needed"]
    X --> I["Interleaving<br/>4, 8 or 22 bursts"]
    I --> B["Burst formatting<br/>stealing flags"]
    B --> M["GMSK"]
```

The generator polynomials (constraint length 5) [TS-100909]:

$$G_0 = 1 + D^3 + D^4, \qquad G_1 = 1 + D + D^3 + D^4 \qquad \text{(rate 1/2)}$$

$$G_1,\quad G_2 = 1 + D^2 + D^4,\quad G_3 = 1 + D + D^2 + D^3 + D^4 \qquad \text{(rate 1/3)}$$

## Channels

| Channel | Input | Protection | Coded | Interleaving | Clause |
|---|---|---|---|---|---|
| Full rate speech | 182 class 1 + 78 class 2 bits, 20 ms | 3 parity bits on the 50 most important, rate 1/2 on class 1, none on class 2 | 456 | 8 half-bursts | 3.1 |
| Data 9.6 kbit/s | 4 × 60 bits, 20 ms | Rate 1/2, 32 of 488 bits punctured | 456 | 22 bursts | 3.3 |
| Data 4.8 kbit/s | 2 × 60 bits, 20 ms | Rate 1/3 | 456 | 22 bursts | 3.4 |
| SACCH, FACCH and most control channels | 184 bits | 40-bit Fire code, rate 1/2 | 456 | 4 bursts (FACCH: 8 half-bursts) | 4.1, 4.2 |
| SCH | 25 bits | 10 parity bits, rate 1/2 | 78 | None: one burst | 4.7 |
| RACH and group call uplink access | 8 bits | 6 parity bits combined with the cell colour code, rate 1/2 | 36 | None: one burst | 4.6, 4.9 |

The data rows show 60 bits per 5 ms (12 kbit/s) or per 10 ms (6 kbit/s). These are rate-adapted: 9.6 and 4.8 kbit/s are user rates, the remainder is framing.

## Why 4.8 kbit/s is the robust choice

| | 9.6 kbit/s | 4.8 kbit/s |
|---|---|---|
| Effective code rate | 240/456 = 0.53 | 120/456 = 0.26 |
| Free distance before puncturing | 7 | 12 |
| Specified error rate, RA250 at the sensitivity level | 0.1 % | 0.01 % |
| Same, TU50 without hopping | 0.5 % | 0.01 % |

Free distances were computed by [coding.py](../../simulations/gsmr_lab/coding.py) `DERIVED`; the error rates are from [TS-100910, Table 1]. Half the rate gives about ten times fewer residual errors at the same signal level in the rural profile. The advantage shrinks for a slow mobile without hopping: under interference at 3 km/h (TU3) the limits are 8 % and 3 % [TS-100910, Table 2]. This is consistent with EIRENE making 4.8 kbit/s its one MI bearer, though EIRENE does not give the reason. `HYPOTHESIS` (HYP-03)

## Interleaving: protection against delay

The data interleaver spreads a block over 22 bursts with 6, 12, 18, 24 … 24, 18, 12, 6 bits per burst. Losing one burst costs at most 24 of 456 bits, instead of 114 for a control block.

| Channel | Bursts | Approximate span |
|---|---|---|
| SACCH | 4, one per 120 ms | 480 ms multiframe |
| Speech | 8 half-bursts | 32 or 37 ms from first to last; one block in three crosses a SACCH or idle frame |
| Data | 22 | 102 to 106 ms from first to last, including the one or two SACCH and idle frames it crosses |

The span of the data channel is one part of the 0.5 s end-to-end limit for a 28-octet block ([data chapter](../01-architecture/04-data-and-etcs-architecture.md), DISC-25). At 4.8 kbit/s, 28 octets alone take 47 ms, or 58 ms if each is sent with start and stop bits. `DERIVED`

## Interleaving and train speed

Interleaving helps only if the fade is shorter than the span.

**The standard shows the effect.** The reference error limits under interference, without frequency hopping, are much looser at 3 km/h than at 50 km/h [TS-100910, Table 2]:

| Channel, GSM 900, no hopping | 3 km/h (TU3) | 50 km/h (TU50) |
|---|---|---|
| Speech frames lost (TCH/FS) | 21α % | 6α % |
| Data 9.6 kbit/s, bit errors | 8 % | 0.8 % |
| Data 4.8 kbit/s, bit errors | 3 % | 0.01 % |
| SDCCH blocks lost | 22 % | 13 % |

The factor α lies between 1 and 1.6 and may differ between the two conditions (note 3 of the table), so the ratio for speech is between about 2 and 6.

**A synthetic study shows the reason.** It is a toy model: a burst counts as lost when its Rayleigh envelope is 10 dB below the mean, and a block fails when more than a quarter of its bursts are lost. For whole bursts that means 2 of 4, 3 of 8 or 6 of 22, so the columns are not equally strict. Frame positions follow the 26-multiframe.

| Speed | Mean fade | Control, 4 bursts in a row | Speech, 8 bursts | Data, 22 bursts | SACCH, 4 bursts over 360 ms |
|---|---|---|---|---|---|
| 3 km/h | 52 ms | 10.3 % | 12.0 % | 16.5 % | 4.9 % |
| 50 km/h | 3.1 ms | 5.2 % | 4.3 % | 2.4 % | 4.5 % |
| 250 km/h | 0.6 ms | 4.7 % | 3.3 % | 1.4 % | 4.3 % |
| 500 km/h | 0.3 ms | 4.6 % | 3.3 % | 1.4 % | 4.9 % |

At walking pace a mean fade outlasts a whole control or speech block. It does not outlast a data block of about 104 ms, but it covers half of it, which is more than the quarter that the toy model tolerates. Only the SACCH, which spreads its bursts widely, is indifferent to speed. This is the opposite of the intuition that slow is easy. **Shunting at low speed in a yard is a difficult case**, and frequency hopping, which would help, needs several carriers. Speeds above about 50 km/h already give most of the benefit. Do not use the percentages of the toy model as GSM performance; no decoder was modelled.

## Frame stealing

When a handover command must go out quickly, FACCH frames replace speech or data. Each handover therefore damages traffic even if the radio link is perfect. For ETCS that is a short disturbance, after which lost data has to be sent again.
