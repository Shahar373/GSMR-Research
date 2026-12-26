# 3. Propagation comparison and railway environments

## 3.1 Comparison matrix

"900 MHz" and "railway" say whether the *published scope* covers them, not whether the model can be computed.

### Mean loss

| Model | Frequency | Distance | Inputs | 900 MHz | Railway in scope | Typical error source | Use here |
|---|---|---|---|---|---|---|---|
| Free space [P.525-5] | any | far field | f, d | yes | reference only | everything else | implemented, `REFERENCE_VERIFIED` |
| Two-ray | roughness ≪ λ | below radio horizon | heights, ground | yes | no | other echoes, uneven deck | implemented, `ANALYTICALLY_VERIFIED` |
| Log-distance | as fitted | as fitted | n, L(d₀) | if fitted there | fits for viaduct and cutting exist, see [3.2](#railway-fits-at-930-mhz) | n and L(d₀) moved to another line | implemented, `ANALYTICALLY_VERIFIED` |
| Okumura-Hata | 150 MHz to 1000–2000 MHz, [sources differ](02-propagation-models.md#25-okumura-hata) | 1–20 km | f, d, heights, class | yes | **no** | choice of class: 29 dB | implemented, `REFERENCE_VERIFIED` against [TR 43.030] |
| COST 231-Hata | 1500–2000 MHz | 1–20 km | as Hata | **no** | no | frequency range | not implemented on purpose |
| 38.901 RMa LOS | 0.5–30 GHz | 10 m–10 km | f, d, heights | yes | no | LOS state | implemented, `REFERENCE_VERIFIED` |
| P.1546-6 | 30–4000 MHz | 1–1000 km | f, d, height, % time, % location | yes | no | terrain | described only |
| P.1411-13 | 300 MHz–300 GHz | below 1 km | street geometry | yes | §9.1 gives train *statistics* from 1.89 GHz up | geometry | statistics cited |
| Tunnel waveguide [P.2040-4] | 200 MHz–12 GHz checked | beyond the near zone | section, wall, roughness, tilt | yes | no: checked in one empty pedestrian corridor | train, curves | implemented, `REFERENCE_VERIFIED` |
| Knife-edge [P.526-16] | any | d ≫ λ | profile | yes | generic | rounded or multiple edges | implemented, `REFERENCE_VERIFIED` |

### Fluctuation

| Model | Describes | Parameters | Deep-fade behaviour | Railway evidence opened |
|---|---|---|---|---|
| Log-normal | Local mean over metres | σ, d_c | n/a | 930 MHz: σ 6.28 dB near, 3.48 dB far; d_c 22 m and 96 m [He et al., WCNC 2013] |
| Rayleigh | Envelope, no direct path | Ω | probability ∝ power | Best fit in only 2.0 % of cutting segments, same source as Rice |
| Rician | Envelope, direct path | Ω, K | ∝ power, scaled by e^(−K) | Best fit in 68.4 % of cutting segments, 930 MHz [He et al., TAP 2013] |
| Nakagami-m | Envelope, flexible | Ω, m | ∝ power^m (misleading for Rice) | Best fit in 28.6 %, same source |
| Clarke-Jakes | Time variation | f_d | n/a | Not confirmed for roof antennas |
| Tapped delay line | Echo structure | delays, powers | per tap | P.1411-13 Table 36 above 1.8 GHz |

![Path loss](../../simulations/rf-dsp/figures/png/fig23_path_loss_vs_distance.png)

## 3.2 Choosing a model

| Question | Start with | Then |
|---|---|---|
| Is the equipment plausible for this range? | Free space, link budget | Add measured excess loss |
| Why does level oscillate near the mast? | Two-ray with the real antenna pattern | Measure |
| First sketch of an open line | RMa LOS *and* Hata open, side by side | Treat the difference as uncertainty |
| Cutting or bridge | Knife-edge for blocked parts | Measure; compare with published fits for similar lines |
| Tunnel | Waveguide formula for band, polarization, trend | Measure with a train in the tunnel |
| Receiver test | Conformance profiles | Do not call it a prediction of the line |

**No opened standard provides a mean-loss model whose scope includes a railway at 900 MHz.** Research papers do: next section. The defensible practice is a simple model with parameters fitted to the line, plus a stated uncertainty. **(judgement, from the matrix)**

### Railway fits at 930 MHz

A survey tabulates log-distance fits to measurements on high-speed lines [Wang et al. 2016, Table III]. These are the rows it attributes to 930 MHz. The original papers were **not opened**, so distance range, antenna pattern and fitting method are unknown here.

| Row in the survey | Environment | Exponent n | Shadowing σ (dB) |
|---|---|---|---|
| [56] | Open viaduct; non-open viaduct | 3.665; 4.326 | not given |
| [60], [62] | Viaduct | function of antenna heights | 2.1–3.1 |
| [61] | Viaduct | function of reference distance | 2.1–3.1 |
| [69] | Viaduct, before; after a break distance | function of viaduct height | 4.93; 2.47 |
| [73] | Cutting | 4.3 | 3.5 |
| [74] | Deep; low cutting | function of cutting width | 4; 3 |

The table has no 930 MHz row for open flat line, station or tunnel.

**Do not insert the table into the survey's own formula.** The survey writes PL = A + 10n log₁₀(d) with d in metres. For rows [56] and [73] the intercept is A = 71.83 dB. That is the free-space loss at **100 m** (71.8 dB at 930 MHz), not at 1 m. **(derived)**

| Reading of row [56], open viaduct, at 2 km | Loss |
|---|---|
| Literal, d in metres | 192.8 dB |
| A taken at d₀ = 100 m | 119.5 dB |
| Free space | 97.8 dB |

Only the second reading is physically plausible. The 73 dB difference shows why an exponent is useless without its reference distance.

How sure is the reference distance? It was inferred here; no original paper that states it could be opened.

| Rows | Intercept | Implied reference at 930 MHz | Confidence |
|---|---|---|---|
| [56], [73] | 71.83 dB | 100 m | Strong inference: free space at 100 m is 71.82 dB |
| [60], [62], [74] | 85.5 dB | 483 m | Weak: not a round distance. Free space at 500 m is 85.8 dB. It may be a fitted constant |
| [61] | 20 log(4πd₀/λ) | d₀ is explicit, 200 m or more | The distance term must then be d/d₀ |
| [69] | function of viaduct height | none needed | Metres are self-consistent: both branches meet near 410 m. Loss falls with distance before that point, so antenna effects are probably included |

Obtain the original papers before using any row.

## 3.3 Railway environments

The classification follows the high-speed-train channel survey [Wang et al. 2016], which lists open space, viaduct, cutting, hilly terrain, tunnel and station. The measured values are single campaigns, not constants.

### Open line, rural

- Direct path most of the time; two-ray pattern modified by the narrow vertical beam of the mast antenna.
- Close to the mast the train runs *under* the main beam. Shadowing measured in this region was larger (6.28 dB) and changed faster (22 m) than further away [He et al., WCNC 2013]. The nearest place is not the most stable one.
- Vegetation varies with season. **(judgement)**

### Viaduct, elevated railway

- The track lies above most scatterers. Higher viaducts raise K and reduce fading severity [Wang et al. 2016].
- Reported K mean 3.79 dB and fade depth about 16 dB at 930 MHz (abstract of He et al. 2011 only; full text not opened).
- Parapets and the deck edge can block the lower part of the Fresnel zone. Visibility reaches far, so distant cells interfere more.

### Cutting

- Steep walls produce strong, short-delay echoes and guide some energy; the rim diffracts when the mast is set back.
- 930 MHz: mean K 1.52 dB, standard deviation of K 4.67 dB, fade depth about 17 dB. K rose up to about 200 m from the mast and flattened after that. Bridges across the cutting cost about 5 dB extra [He et al., TAP 2013].
- The paper's introduction adds that Hata and Winner "may result in 15 and 20 dB errors" on the same line. That is quoted from earlier papers, not a result for this cutting, and the sign is not given.

### Hills and valleys

- The only common environment with delay spreads of many microseconds. The mean level may be good while echoes from a far slope arrive several symbols late.
- For a 270.833 ksym/s signal one symbol is 3.69 µs. The hilly conformance profile extends to 20 µs [TS 45.005], about five symbols.

### Tunnel

- Waveguide propagation after a near zone ([2.15](02-propagation-models.md#215-tunnel-as-a-lossy-waveguide)). Frequency, section and polarization decide; free-space formulas are wrong in both directions.
- The portal is an abrupt change: coupling loss when the source is outside, and possibly a cell change at speed.
- Delay spread in a straight tunnel is small, since the higher modes that travel slower are attenuated first. **(derived qualitatively)**

### Station and depot

- Low speed makes fades *long*: at 1 GHz and 30 km/h a 10 dB Rayleigh fade lasts 4.8 ms on average, and a standing train may stay in one. Averaging and interleaving in time do not help; frequency or antenna diversity does.
- Many reflectors, metal roofs, other trains as moving walls. Urban profiles are the nearest standard description.

### Inside the carriage

- Vehicle loss of 3 to 28 dB [DfT/Arup] plus body loss. Coated glass dominates ([2.17](02-propagation-models.md#217-penetration-loss-and-train-carriages)).
- With a planar antenna at the carriage wall, one campaign saw 10 dB more loss than with an omnidirectional antenna [Wang et al. 2016].

## 3.4 Fictional profiles used in the laboratory

| Invented profile | rms delay spread | B₀.₅ | B₀.₉ |
|---|---|---|---|
| Open track | 0.05 µs | never reached | 2.41 MHz |
| Deep cutting | 0.14 µs | 2.50 MHz | 555 kHz |
| Dense urban | 0.78 µs | 433 kHz | 100 kHz |
| Distant hillside | 3.99 µs | 704 kHz | **19 kHz** |

The hillside has five times the urban delay spread, yet its 50 % bandwidth is *wider*, because a weak late echo only ripples the correlation. At 90 % the order reverses. Quote the correlation level with every coherence bandwidth.

![Frequency selectivity](../../simulations/rf-dsp/figures/png/fig30_frequency_selectivity.png)
