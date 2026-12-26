# S2 discrepancy register

| ID | Subject | Statement A | Statement B | Position taken |
|---|---|---|---|---|
| S2-D-01 | Occupied bandwidth of MSK | SM.328-12, Table 10: B·T = 0.80, 0.94, 1.28, 2.81 at 90, 95, 99, 99.8 % | Closed-form spectrum: 0.777, 0.911, 1.182, 2.067. Murota & Hirade: 1.20 at 99 % | Closed form. Likely cause: a simulation with 4 samples per symbol gives 0.80, 0.94, 1.27, 2.82 through aliasing and leaves the GMSK rows correct. The Recommendation says only that 10 000 random data values were used, so **the cause is inferred, not confirmed** |
| S2-D-02 | Meaning of 0.68 in GMSK error rate | Often quoted as theory for BT 0.25 or even 0.3 | Murota & Hirade: fit to measured hardware at BT 0.25 (0.85 for MSK) | Measurement. Ideal value at BT 0.25 is 0.84, at BT 0.3 0.89 |
| S2-D-03 | Coherence time | 1/f_d, 0.423/f_d, 9/(16πf_d) in common use | P.1407-8 requires a correlation level | 50 % correlation, always named |
| S2-D-04 | Hata frequency range | Lower limit 100 MHz in the abstract of Hata's paper (abstract only) against 150 MHz in TR 43.030 | Upper limit 1000 MHz (TR 43.030, Annex B.1), 1500 MHz (TR 43.030, clause 3.4.1) or 2 GHz (P.529-3) | **Unresolved.** Code accepts 150–1500 MHz; experiments use 1 GHz. 900 MHz is inside every version |
| S2-D-05 | COST 231-Hata for GSM-R | Used at 900 MHz in some railway literature | Range 1500–2000 MHz | Not used |
| S2-D-06 | Two-ray break distance | Classical 4h_t h_r/λ | TR 38.901 RMa: 2πh_BS h_UT f/c, a factor 1.57 longer | Both, each in its own model |
| S2-D-07 | Tunnel constant K for a rectangle | P.2040-4: 4.34 | Exact 10/ln 10 = 4.3429 | Published value in code; 0.07 % difference documented |
| S2-D-08 | Value 4.67 dB in He et al., TAP 2013 | Can be misread as shadowing, as an early commit on another branch did (since corrected) | The paper gives it as standard deviation of the K-factor | K-factor |
| S2-D-09 | Free-space constant | P.525-5: 32.4 | Exact 32.448 | Exact in code, rounded form available |
| S2-D-10 | Railway fits in Wang et al. 2016, Table III | Eq. (1): intercept A with distance in metres, giving 193 dB at 2 km for row [56] | A = 71.83 dB is free-space loss at 100 m; A = 85.5 dB would need 483 m | **Unresolved.** 100 m is a strong inference, 483 m a weak one. No original paper could be opened; the rows are quoted, not used |
| S2-D-11 | Scope of the tunnel formula | P.2040-4 names tunnels among waveguide structures | Its only comparison with measurement is an empty pedestrian corridor, and it fails there when people are present | Usable for trends in an empty bore. **Validity for a railway tunnel is open** |
| S2-D-12 | 3GPP release used as evidence | S2 cites Release 17 for modulation constants and channel models | ADR-0003: newer 3GPP text is not evidence for GSM-R | S2 uses them for generic radio facts only and claims nothing about GSM-R requirements. **Re-anchoring to Release 1999 is a decision for the integration owner** |
| S2-D-13 | Errors of 15 and 20 dB in He et al., TAP 2013 | S2 until this review: found in the cutting | The paper: Hata and Winner, from earlier papers on the same line | The paper. Corrected in four places; S1 was right |
