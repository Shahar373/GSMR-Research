# S2 source catalog

**Opened** means the full text was read at the clauses named. **Not opened** means only an abstract, a search excerpt or general knowledge was available; such sources never carry the mark [source, clause] in the documents. Access date 2026-12-25. No copies are stored here.

## Standards and recommendations, opened

| Tag | Title | Clauses used | Used for |
|---|---|---|---|
| P.341-7 (08/2019) | ITU-R, The concept of transmission loss for radio links | Definitions | Loss terminology |
| P.372-18 (09/2026) | ITU-R, Radio noise | Reference temperature; man-made noise and its frequency range | Noise |
| P.525-5 (11/2024) | ITU-R, Calculation of free-space attenuation | Eq. (6) | Free space |
| P.526-16 (11/2025) | ITU-R, Propagation by diffraction | Eqs. (26), (30), (31); clearance | Knife edge |
| P.529-3 (10/1999, superseded) | ITU-R, Prediction methods for the terrestrial land mobile service | Eq. (1) and its ranges | Hata frequency limit |
| P.530-19 (09/2025) | ITU-R, Terrestrial line-of-sight systems | Fresnel radius, clearance | Fresnel zones |
| P.1057-7 (08/2022) | ITU-R, Probability distributions | Rayleigh, Nakagami-Rice, Nakagami-m, log-normal | Fading |
| P.1407-8 (09/2021) | ITU-R, Multipath propagation and its characteristics | Delay spread, correlation bandwidth and time, crossings | Multipath |
| P.1411-13 (09/2025) | ITU-R, Short-range outdoor propagation | §9.1, Tables 35 and 36 | High-speed-train statistics |
| P.1546-6 (08/2019) | ITU-R, Point-to-area predictions | Scope and range; Annex 8, eq. (49) | Comparison; Hata formula |
| P.2040-4 (09/2025) | ITU-R, Building materials and structures | §2.2.3, eqs. (45)–(50), Table 1, Table 3 | Tunnel, wall constants |
| P.2109-2 (08/2023) | ITU-R, Building entry loss | Scope | Why it does not apply to trains |
| SM.328-12 (09/2025) | ITU-R, Spectra and bandwidth of emissions | Occupied bandwidth; Table 10 | Bandwidth check |
| TS 45.004 v17.0.0 | 3GPP / ETSI TS 145 004, Modulation | Clause 2 | GMSK parameters |
| TS 45.005 v17.0.0 | 3GPP / ETSI TS 145 005, Radio transmission and reception | Annex C; reference interference ratios | Profiles, context |
| TS 36.104 v17.6.0 | 3GPP / ETSI TS 136 104, LTE base station | Annex B.3 | High-speed Doppler profile |
| TR 25.943 v17.0.0 | 3GPP / ETSI TR 125 943, Deployment aspects | Channel models | Profile families |
| TR 43.030 v17.0.0 | 3GPP / ETSI TR 143 030, Radio network planning aspects | Clauses 3.4.1, 3.4.2; Annex B.1, B.2 | Hata and COST 231-Hata formulas and ranges |
| TR 38.901 v17.0.0 | 3GPP / ETSI TR 138 901, Channel model 0.5–100 GHz | Table 7.4.1-1, 7.4.2, 7.5 (RMa) | Rural macro |

ITU texts: `https://www.itu.int/rec/`. ETSI texts: `https://www.etsi.org/deliver/`.

## Papers and reports, opened

| Tag | Reference | Used for |
|---|---|---|
| Murota & Hirade 1981 | K. Murota, K. Hirade, "GMSK Modulation for Digital Mobile Radio Telephony", IEEE Trans. Commun. COM-29(7), 1044–1050 | Table I, distance, the factor 0.68 |
| Zheng & Xiao 2003 | Y. R. Zheng, C. Xiao, "Simulation Models With Correct Statistical Properties for Rayleigh Fading Channels", IEEE Trans. Commun. 51(6), 920–928 | Fading generator |
| Zhou et al. 2013 | C. Zhou et al., "Attenuation Constants of Radio Waves in Lossy-Walled Rectangular Waveguides", PIER 142, 75–105 | Characteristic equations; measurements at 455–5800 MHz |
| He et al., TAP 2013 | R. He et al., "Short-Term Fading Behavior in High-Speed Railway Cutting Scenario", IEEE Trans. Antennas Propag. 61(4), 2209 ff. | Cutting, 930 MHz |
| He et al., WCNC 2013 | R. He et al., "Measurement Based Channel Modeling with Directional Antennas for High-Speed Railways", IEEE WCNC 2013 | Shadowing and decorrelation, 930 MHz |
| Zhang et al. 2017 | B. Zhang et al., "Measurement-Based Multiple-Scattering Model of Small-Scale Fading in High-Speed Railway Cutting Scenarios", IEEE AWPL 16, 1427–1430, doi 10.1109/LAWP.2016.2626303 | Abstract and set-up only; context |
| Wang et al. 2016 | C.-X. Wang et al., "Channel Measurements and Models for High-Speed Train Communication Systems: A Survey", IEEE Commun. Surveys Tuts. 18(2), 974 ff. | Classification of environments; Table III, railway path-loss fits |
| Liu et al., tunnel survey | Survey of tunnel channel models, arXiv 1612.09534 | Near and far region, list of measurements |
| DfT/Arup | Mobile Connectivity: radio frequency propagation characteristics of rolling stock, UK Department for Transport | Vehicle loss |
| NIST TN 1546 (2008) | NIST Technical Note on public-safety radio propagation, including underground tunnels | Read in part; background only |

## Not opened

| Reference | Why it matters | How it is used |
|---|---|---|
| M. Hata 1980, IEEE Trans. Veh. Technol. VT-29(3), 317–325 | Original formula | Formula checked against the reprints in TR 43.030 and P.1546-6 |
| COST 231 final report | Extension to 1500–2000 MHz | Range taken from TR 43.030; not implemented |
| COST 207 final report | Origin of the GSM profiles | Named only |
| A. Emslie, R. Lagace, P. Strong 1975, IEEE Trans. Antennas Propag. 23(2), 192–205 | Origin of the waveguide theory | Replaced by P.2040-4 and Zhou et al. |
| R. He et al. 2011, IEEE AWPL 10, 808–812 | Viaduct K-factor and path-loss fit, 930 MHz | Two values from the abstract, marked |
| The other papers behind Table III of Wang et al. 2016 | Railway path-loss fits at 930 MHz | Quoted through the survey only |
| B. Ai et al. 2014, IEEE Trans. Intell. Transp. Syst. 15(5), 2143–2158, doi 10.1109/TITS.2014.2310771 | Railway radio overview | Not used for values |
| R. Clarke 1968; W. Jakes 1974 | Mobile fading | Standard results, re-derived or tested |
| J. Proakis; J. Anderson, T. Aulin, C.-E. Sundberg; M. Simon, M.-S. Alouini | Error rates, CPM, fading | Marked (textbook); formulas tested numerically |
| B. Fleury 1996 | Coherence bandwidth bound | Bound re-derived and tested |
| M. Gudmundson 1991 | Shadowing correlation | Exponential form, marked (textbook) |

## Limits of this catalog

- The most recent ITU-R versions available on the access date were used. GSM-R networks may refer to older editions.
- The 3GPP texts are Release 17. They are cited for channel models and modulation constants, not as evidence of what GSM-R requires.
- All railway measurements at 900 MHz that could be opened come from one research group and one line family. That is thin evidence for general statements.
