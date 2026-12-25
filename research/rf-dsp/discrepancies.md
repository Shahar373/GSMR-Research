# S2 discrepancy register

| ID | Subject | Statement A | Statement B | Position taken |
|---|---|---|---|---|
| S2-D-01 | Occupied bandwidth of MSK | SM.328-12, Table 10: B·T = 1.28 at 99 %, 2.81 at 99.8 % | Closed-form spectrum: 1.182 and 2.067. Murota & Hirade: 1.20 at 99 % | Closed form. The 90 % and 95 % entries (0.80, 0.94) are also 3 % high, whereas all GMSK rows agree. The cause is unknown; reported, not resolved |
| S2-D-02 | Meaning of 0.68 in GMSK error rate | Often quoted as theory for BT 0.25 or even 0.3 | Murota & Hirade: fit to measured hardware at BT 0.25 (0.85 for MSK) | Measurement. Ideal value at BT 0.25 is 0.84, at BT 0.3 0.89 |
| S2-D-03 | Coherence time | 1/f_d, 0.423/f_d, 9/(16πf_d) in common use | P.1407-8 requires a correlation level | 50 % correlation, always named |
| S2-D-04 | Hata lower frequency limit | Abstract of Hata's paper: 100 MHz | Secondary sources: 150 MHz | 150 MHz, the stricter |
| S2-D-05 | COST 231-Hata for GSM-R | Used at 900 MHz in some railway literature | Range 1500–2000 MHz | Not used |
| S2-D-06 | Two-ray break distance | Classical 4h_t h_r/λ | TR 38.901 RMa: 2πh_BS h_UT f/c, a factor 1.57 longer | Both, each in its own model |
| S2-D-07 | Tunnel constant K for a rectangle | P.2040-4: 4.34 | Exact 10/ln 10 = 4.3429 | Published value in code; 0.07 % difference documented |
| S2-D-08 | Value 4.67 dB in He et al., TAP 2013 | Can be misread as shadowing, as an early commit on another branch did (since corrected) | The paper gives it as standard deviation of the K-factor | K-factor |
| S2-D-09 | Free-space constant | P.525-5: 32.4 | Exact 32.448 | Exact in code, rounded form available |
| S2-D-10 | Railway fits in Wang et al. 2016, Table III | Eq. (1): intercept A with distance in metres | A = 71.83 dB equals free-space loss at 100 m, so the literal formula gives 193 dB at 2 km | A belongs to a 100 m reference distance. Inferred from the number; the original papers were not opened |
