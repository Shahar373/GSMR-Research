# 7. Comparison: GSM, GSM-R, TETRA, DMR Tier III, FRMCS

## How to read this

The comparison is conceptual. It does not rank the systems: they were designed for different users. GSM-R entries were verified in Phase 1. TETRA and DMR radio parameters were read in their ETSI documents. Entries marked † are general engineering knowledge, **not** checked against a document here.

## Architecture and radio

| | GSM | GSM-R | TETRA (V+D) | DMR Tier III | FRMCS |
|---|---|---|---|---|---|
| Standard | 3GPP | 3GPP Release 1999 selection, plus EIRENE | ETSI EN 300 392 | ETSI TS 102 361-1, -4 | 3GPP 5G and MCX, ETSI TS 103 764 and following |
| Designed for | Public telephony† | Railway operation | Professional mobile radio† | Professional mobile radio† | Railway operation |
| Access | FDMA/TDMA, 8 slots | Same as GSM | FDMA/TDMA, 4 slots | FDMA/TDMA, 2 slots | OFDMA |
| Channel | 200 kHz | 200 kHz | 25 kHz | 12.5 kHz | 5 MHz in band n100; band n101 is 10 MHz wide |
| Slot duration | 0.577 ms | 0.577 ms | 14.17 ms | 30 ms | 0.5 or 1 ms† |
| Modulation | GMSK, BT 0.3 | GMSK; 8-PSK with EDGE | π/4-DQPSK (other modulations exist, up to 150 kHz [EN-30039202, 4.5.1, 5.3]) | 4FSK, deviation ±0.648 and ±1.944 kHz | Adaptive, OFDM† |
| Gross rate per carrier | 270.8 kbit/s | 270.8 kbit/s | 36 kbit/s | 9.6 kbit/s | Many Mbit/s† |
| Bandwidth per slot (channel) | 25 kHz | 25 kHz | 6.25 kHz | 6.25 kHz | Not comparable |
| Core | Circuit, plus GPRS | Same, with GCR and railway functions | Switching and management infrastructure† | IP-based site network, vendor-specific† | 5G core with a service stratum |

## Services

| | GSM | GSM-R | TETRA | DMR Tier III | FRMCS |
|---|---|---|---|---|---|
| Group call | Only as an ASCI option | Mandatory (VGCS) | Native, central service† | Native | Mission critical service |
| Direct mode without network | No | No longer: the direct mode section is marked deleted [EIRENE-FRS, 4.2] | Yes† | Yes (Tier I/II modes)† | Studied; not verified |
| Priority and pre-emption | Optional | Mandatory, 5 railway levels | Yes† | Emergency pre-emption | QoS and service priority |
| Functional addressing | No | Mandatory | Through applications† | Through applications† | Service stratum identities |
| Location dependent addressing | No | Mandatory | Through applications† | Through applications† | Application level |
| Train control bearer | No | ETCS circuit and packet mode | Not an ETCS bearer in the specifications reviewed | No | ETCS over IP |
| Talker control | Not applicable | Uplink granted by the anchor MSC | Granted by the infrastructure† | Depends on the method: a channel per press of the button, or one channel for the whole call [TS-10236104, 4.11] | Floor control server |

## Reliability and interoperability

| | GSM | GSM-R | TETRA | DMR Tier III | FRMCS |
|---|---|---|---|---|---|
| Specified end-to-end QoS | Not in GSM itself | Yes, for ETCS | Not reviewed | Not reviewed | Yes, stage 1 [TS-122289] |
| Speed target | RA250 test profile at 900 MHz | 500 km/h | Not reviewed | Not reviewed | 500 km/h |
| International roaming | Commercial roaming† | Mandatory between railways | Possible, less common† | Not a design goal† | Intended†; not addressed in UIC SRS v1.0.0 |
| Multi-vendor radio interface | Yes | Yes | Yes, with a certification process† | Yes in the standard; vendor features differ† | Intended; not yet proven |

## Engineering differences that matter most

**Channel sharing.** GSM spends 25 kHz per full-rate voice channel (half rate: 12.5 kHz), TETRA and DMR 6.25 kHz. What GSM-R gets in return is short slots and an equaliser that copes with multipath. A constant-rate data channel is *not* a difference: TETRA offers up to 7.2 kbit/s in one slot [EN-30039202, 8.3.1.3].

**Symbol duration.** A GSM symbol lasts 3.7 µs, a TETRA symbol 55.6 µs, a DMR symbol 208 µs. The same echo of 5 µs spreads over more than one GSM symbol but is nearly invisible to DMR. GSM needs an equaliser; the narrowband systems mostly do not. Narrowband systems in turn suffer more from Doppler within a symbol, since the symbol is longer. `DERIVED`

| | GSM | TETRA | DMR |
|---|---|---|---|
| Symbol rate | 270.8 ksym/s | 18 ksym/s | 4.8 ksym/s |
| Echo of 5 µs, in symbols | 1.35 | 0.09 | 0.024 |
| Doppler of 428.5 Hz (500 km/h at 925 MHz), phase per symbol | 0.57° | 8.6° | 32° |

**Where the group call lives.** In TETRA and DMR it is a radio-level service with fast access. In GSM-R it was added to a telephone system, which explains the anchor MSC, the dedicated channel at call start and the separate dispatcher lines. In FRMCS it moves to application servers.

**A note for DMR and P25 specialists.** Do not map concepts one to one. The GSM BCCH and CCCH resemble a control channel, but every cell carrier 0 transmits continuously, paging and access are separate logical channels in time, and a moving mobile is handed over by the network during a call.

Sources: [TS-100908], [TS-100959], [EIRENE-SRS], [EN-30039202, 4.5], [TS-10236101], [TS-10236104], [TS-103793], [TS-138104], [TS-122289].
