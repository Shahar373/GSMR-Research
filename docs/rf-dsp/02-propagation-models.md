# 2. Propagation models

Every model below follows one template: formulation, variables, valid range, measurements needed before use, assumptions, limitations, railway applicability. The [comparison matrix](03-propagation-comparison.md) puts them side by side. Marks are explained in the [index](README.md#how-statements-are-marked). Worked numbers use the fictional laboratory link: 1 GHz, base antenna 30 m, train antenna 4 m, 5 km.

> **Rule for this document.** A model developed for another frequency, geometry or environment is not a railway model until measurements say so. The laboratory code refuses inputs outside a published range unless the caller explicitly asks for extrapolation.

## 2.0 Which loss?

Path loss figures disagree often because they mean different things. [P.341-7] defines *basic transmission loss* as the loss between isotropic, loss-free antennas at the real antenna positions. All loss values here are basic transmission loss, median unless stated. Antenna gain, feeder loss and penetration loss are separate items in the [link budget](05-receiver-performance.md#514-link-budget).

---

## 2.1 Free space

$$L_{bf} = 20\log_{10}\frac{4\pi d}{\lambda} = 32.4 + 20\log_{10} f_{MHz} + 20\log_{10} d_{km}\ \text{dB}$$

[P.525-5, eq. (6)] rounds the constant; the exact value is 32.448.

| Variable | Meaning | Unit |
|---|---|---|
| L_bf | free-space basic transmission loss | dB |
| d | distance between antennas | m or km |
| λ | wavelength | m |
| f | frequency | MHz |

| | |
|---|---|
| **Valid range** | Any frequency; far field of both antennas (d larger than 2D²/λ, D being the aperture) |
| **Measurements needed** | None |
| **Assumptions** | Vacuum, no object inside the main Fresnel zones |
| **Limitations** | A reference, not a prediction. Real loss may be lower (constructive reflection, tunnels) or far higher |
| **Railway applicability** | Good near a mast with clear sight; baseline for "excess loss" elsewhere |

**Example.** 1 GHz, 5 km: 106.4 dB. Doubling distance or frequency adds 6.02 dB. The frequency term comes from the shrinking aperture of an isotropic antenna, not from absorption.

## 2.2 Two-ray ground reflection

$$L = -20\log_{10}\left|\frac{\lambda}{4\pi}\left(\frac{1}{d_1}+\Gamma\frac{e^{-jk(d_2-d_1)}}{d_2}\right)\right|,\qquad d_{1,2}=\sqrt{d^2+(h_t\mp h_r)^2}$$

$$\Gamma_h=\frac{\sin\psi-\sqrt{\varepsilon-\cos^2\psi}}{\sin\psi+\sqrt{\varepsilon-\cos^2\psi}},\qquad \Gamma_v=\frac{\varepsilon\sin\psi-\sqrt{\varepsilon-\cos^2\psi}}{\varepsilon\sin\psi+\sqrt{\varepsilon-\cos^2\psi}},\qquad \varepsilon=\varepsilon_r-j\frac{\sigma}{2\pi f\varepsilon_0}$$

**(textbook; derivation in [06.6](06-derivations.md#66-two-ray-model))** Far away the loss tends to 40 log₁₀ d − 20 log₁₀(h_t h_r), independent of frequency.

| Variable | Meaning | Unit |
|---|---|---|
| d₁, d₂ | lengths of the direct and reflected ray | m |
| h_t, h_r | antenna heights above the reflecting plane | m |
| k | wavenumber 2π/λ | rad/m |
| Γ | reflection coefficient | none, complex |
| ψ | grazing angle, arctan((h_t+h_r)/d) | rad |
| ε_r, σ | relative permittivity and conductivity of the ground | none, S/m |

| | |
|---|---|
| **Valid range** | Roughness well below λ/(8 sin ψ) (Rayleigh criterion); distance short enough to ignore Earth curvature |
| **Measurements needed** | Heights above the *effective* reflecting surface; ground constants matter only near the mast or for vertical polarization |
| **Assumptions** | One flat, smooth, infinite plane; no other echoes |
| **Limitations** | Real nulls are filled by other paths. The last peak sits at d_b = 4h_t h_r/λ, but free-space loss is exceeded only from about 3 d_b |
| **Railway applicability** | Useful for *understanding* open line and viaducts: why level varies near the mast and why loss steepens later. On a viaduct the deck, not the ground, may be the reflector. Ballast, rails and catenary are not a smooth plane |

**Example.** d_b = 1.60 km. At 10 km the exact model gives 118.6 dB, the asymptote 118.4 dB, free space 112.4 dB. Deep nulls appear at 0.8 km and closer.

![Two-ray](../../simulations/rf-dsp/figures/png/fig25_two_ray.png)

## 2.3 Log-distance

$$L(d) = L(d_0) + 10\,n\log_{10}\frac{d}{d_0}$$

| Variable | Meaning | Unit |
|---|---|---|
| n | path loss exponent (2 in free space) | none |
| d₀ | reference distance | m |
| L(d₀) | loss at d₀, measured or fitted | dB |

| | |
|---|---|
| **Valid range** | Only the distances, frequency, antenna heights and environment of the data used to fit it, and d ≥ d₀ |
| **Measurements needed** | Level against distance over at least one decade, averaged over about 40 wavelengths to remove fast fading |
| **Assumptions** | One exponent describes the whole range |
| **Limitations** | n and L(d₀) are correlated in a fit. An exponent quoted without L(d₀) is useless. A break point needs two slopes |
| **Railway applicability** | Good for *describing* measured lines. Published fits at 930 MHz for viaducts and cuttings are listed in [3.2](03-propagation-comparison.md#railway-fits-at-930-mhz). Exponents may not be transferred between lines |

**A warning from the laboratory.** With 6 dB correlated shadowing (50 m), fitting one 4.8 km run gives n = 3.00 on average, but with a standard deviation of **0.27** between runs. A naive regression that treats samples as independent would claim 0.06. Published exponents from single short runs carry this uncertainty, usually unstated. `SIMULATION_VERIFIED`

## 2.4 Log-normal shadowing

$$L = \bar L(d) + X_\sigma,\qquad X_\sigma\sim N(0,\sigma^2)\ \text{in dB},\qquad R(\Delta x)=\sigma^2 e^{-|\Delta x|/d_c}$$

The log-normal law is described in [P.1057-7]. The exponential correlation is the usual Gudmundson form **(textbook)**.

| Variable | Meaning | Unit |
|---|---|---|
| σ | standard deviation of the local mean | dB |
| d_c | decorrelation distance (correlation 1/e) | m |

| | |
|---|---|
| **Valid range** | Describes variation of the *local mean*, after fast fading is averaged out |
| **Measurements needed** | σ and d_c for the environment; correlation between sites if handover or diversity is studied |
| **Assumptions** | Many independent multiplicative obstacles; stationary along the track |
| **Limitations** | On a railway, one bridge or cutting edge is a *deterministic*, repeatable event at a fixed place, not a random variable. σ absorbs the errors of the mean model, so a bad model produces a large σ |
| **Railway applicability** | Necessary, with measured values. 930 MHz railway data from 50 base stations with directional antennas: σ = 6.28 dB and d_c = 22 m close to the mast; 3.48 dB and 96 m beyond [He et al., WCNC 2013] |

3GPP uses σ = 4 dB (LOS before the break), 6 dB (after) and 8 dB (NLOS) for its rural macro cell [TR 38.901, Table 7.4.1-1].

## 2.5 Okumura-Hata

For a medium or small city:

$$L = 69.55+26.16\log f-13.82\log h_b-a(h_m)+(44.9-6.55\log h_b)\log d$$
$$a(h_m)=(1.1\log f-0.7)h_m-(1.56\log f-0.8)$$

Suburban: L − 2[log(f/28)]² − 5.4. Open: L − 4.78(log f)² + 18.33 log f − 40.94. All logarithms base 10.

Hata's paper was not opened. The formula, every coefficient above and the ranges of h_b, h_m and d are printed in [TR 43.030, Annex B.1]. [P.1546-6, Annex 8, eq. (49)] gives the urban case as field strength; converting it with 139.3 + 20 log f reproduces the constant within 0.1 dB **(derived)**. `REFERENCE_VERIFIED` against these two, not against the original.

**The upper frequency limit is not settled.**

| Source | Upper limit |
|---|---|
| [TR 43.030, Annex B.1] | 1000 MHz |
| [TR 43.030, clause 3.4.1], on the fit to Okumura's curves | 1500 MHz |
| [P.529-3, after eq. (1)] (superseded) | 2 GHz, for ranges up to 20 km |

The laboratory accepts 150 to 1500 MHz. Its experiments use 1 GHz, which all three allow. All agree that 900 MHz is inside.

| Variable | Meaning | Unit | Range |
|---|---|---|---|
| f | frequency | MHz | 150–1000 or 150–1500, see above |
| h_b | effective base antenna height | m | 30–200 |
| h_m | mobile antenna height | m | 1–10 |
| d | distance | km | 1–20 |

| | |
|---|---|
| **Measurements needed** | Local calibration of at least the constant term |
| **Assumptions** | Quasi-smooth terrain; base antenna above roof level; land use in one of a few classes |
| **Limitations** | An empirical fit to measurements around Tokyo in the 1960s. No terrain profile, no line of sight, no use below 1 km [TR 43.030, clause 3.4.2], which is where many railway handover and near-mast effects occur |
| **Railway applicability** | Frequency range fits. Environment does not: a railway has a cleared corridor, directional antennas along the track, cuttings and viaducts. For one high-speed line, coverage prediction errors of 15 dB are reported for Hata and 20 dB for Winner, at second hand from earlier measurements [He et al., TAP 2013, clause I] |

**Example.** At 5 km: urban 145.7 dB, suburban 135.5 dB, open 116.7 dB. The choice of *category* moves the answer by 29 dB, which is far more than any refinement within a category.

### COST 231-Hata

An extension for **1500–2000 MHz** [TR 43.030, Annex B.2]; the COST report itself was not opened. It is often used at 900 MHz in railway literature; that is outside its range. It is deliberately not implemented here.

## 2.6 3GPP rural macro (TR 38.901 RMa)

Line of sight, d₂D up to the break distance [TR 38.901, Table 7.4.1-1]:

$$PL_1=20\log\frac{40\pi d_{3D}f_c}{3}+\min(0.03h^{1.72},10)\log d_{3D}-\min(0.044h^{1.72},14.77)+0.002\log(h)\,d_{3D}$$

and beyond it PL₂ = PL₁(d_BP) + 40 log(d₃D/d_BP), with d_BP = 2π h_BS h_UT f_c/c.

| Variable | Meaning | Unit | Range |
|---|---|---|---|
| f_c | carrier (GHz in PL₁, Hz in d_BP) | GHz | 0.5–30 |
| d₂D, d₃D | ground and slant distance | m | 10 m–10 km (LOS), 5 km (NLOS) |
| h_BS | base height | m | 10–150 |
| h_UT | terminal height | m | 1–10 |
| h | average building height | m | 5–50 |

| | |
|---|---|
| **Measurements needed** | LOS or NLOS state along the track; the model's own LOS probability describes random rural users, not a train |
| **Assumptions** | Statistical population of rural drops |
| **Limitations** | Built to compare system designs, not to plan a site. Its break distance is π/2 times the two-ray value: a convention, not a contradiction |
| **Railway applicability** | The closest standardised open-line model that covers 900 MHz. Starting point only |

**Example.** At 5 km: 116.8 dB; break distance 2.51 km.

## 2.7 P.1546: point-to-area curves

Field strength curves for 30–4000 MHz and 1–1000 km, with corrections for time and location probability [P.1546-6]. Useful for interference between distant networks and for coordination; too coarse for a cell along a line. It needs effective antenna heights and, for good accuracy, terrain clearance angles. Not implemented.

![Path loss comparison](../../simulations/rf-dsp/figures/png/fig23_path_loss_vs_distance.png)

The spread between curves at one distance is the honest message of this figure: about 39 dB at 5 km.

---

## 2.8 Knife-edge diffraction

$$\nu=h\sqrt{\frac{2}{\lambda}\left(\frac1{d_1}+\frac1{d_2}\right)},\qquad J(\nu)=-20\log_{10}\frac{\sqrt{[1-C(\nu)-S(\nu)]^2+[C(\nu)-S(\nu)]^2}}{2}$$

$$J(\nu)\approx 6.9+20\log_{10}\left(\sqrt{(\nu-0.1)^2+1}+\nu-0.1\right),\quad \nu>-0.78$$

[P.526-16, eqs. (26), (30), (31)]

| Variable | Meaning | Unit |
|---|---|---|
| h | height of the edge above the direct line (negative: clearance) | m |
| d₁, d₂ | distances from the edge to the two ends | m |
| ν | diffraction parameter | none |
| C, S | Fresnel integrals | none |

| | |
|---|---|
| **Valid range** | d₁, d₂ and h much larger than λ; edge thin compared with the first Fresnel zone |
| **Measurements needed** | Terrain or obstacle profile |
| **Assumptions** | One absorbing half-plane, infinitely wide |
| **Limitations** | Rounded hills lose more; several edges need the methods of [P.526-16]. A bridge over the track is a slab with edges above *and* below |
| **Railway applicability** | Good for cutting rims, tunnel mouths, noise barriers, station roofs and embankment edges, when applied as an estimate |

**Example.** An edge 10 m above the line, 3.5 km from the mast and 0.5 km from the train, at 1 GHz: ν = 1.23, loss 15.3 dB. The approximation deviates from the exact form by at most 0.12 dB for ν between −0.7 and 10.

![Diffraction](../../simulations/rf-dsp/figures/png/fig26_diffraction_fresnel.png)

## 2.9 Fresnel zones

$$F_n=\sqrt{\frac{n\lambda d_1d_2}{d_1+d_2}},\qquad F_1=17.3\sqrt{\frac{d_{1,km}\,d_{2,km}}{f_{GHz}\,d_{km}}}\ \text{m}$$

[P.530-19] gives the engineering form. A path is normally treated as unobstructed when 0.6 F₁ is clear [P.526-16]. Zone boundary n corresponds to ν = √(2n) **(derived)**.

**Example.** 1 GHz, middle of 4 km: F₁ = 17.3 m, 0.6 F₁ = 10.4 m. At 400 MHz F₁ = 27.4 m. With a 4 m train antenna the ground *always* intrudes on the zone at these distances; optical line of sight does not mean free-space propagation.

---

## 2.10 Rayleigh fading

$$p(r)=\frac{2r}{\Omega}e^{-r^2/\Omega},\qquad P(r<R)=1-e^{-R^2/\Omega}$$

[P.1057-7, P.1407-8]

| Variable | Meaning | Unit |
|---|---|---|
| r | envelope | V or normalised |
| Ω | mean power E[r²] | V² or normalised |

| | |
|---|---|
| **Valid range** | Over distances where the local mean is constant, typically tens of wavelengths |
| **Measurements needed** | Envelope sampled at least every λ/4, normalised by the local mean |
| **Assumptions** | Many scattered waves of similar power, no dominant one; narrowband |
| **Limitations** | Says nothing about *time*; that needs a Doppler model (2.13) |
| **Railway applicability** | Worst case for planning. Typical of stations and obstructed sections, pessimistic with direct sight |

**Rule.** Fades deeper than x dB below the mean have probability close to 10^(−x/10): 9.5 % for 10 dB, 1.0 % for 20 dB, 0.1 % for 30 dB.

## 2.11 Rician fading

$$p(r)=\frac{2(K+1)r}{\Omega}\exp\!\left(-K-\frac{(K+1)r^2}{\Omega}\right)I_0\!\left(2r\sqrt{\frac{K(K+1)}{\Omega}}\right)$$

K is the ratio of direct to scattered power (linear); I₀ is the modified Bessel function of order zero. [P.1057-7]

| | |
|---|---|
| **Valid range** | As Rayleigh |
| **Measurements needed** | K and its distribution along the track, not one average |
| **Assumptions** | One steady component plus Rayleigh scatter |
| **Limitations** | K changes within hundreds of metres. In dB, K is a random variable |
| **Railway applicability** | The natural model for open line and viaduct |

| K (dB) | P(more than 10 dB below mean) | 1 % to 50 % fade depth (dB) |
|---|---|---|
| −∞ (Rayleigh) | 9.5 % | 18.4 |
| 0 | 7.3 % | 17.6 |
| 4 | 3.5 % | 14.3 |
| 7 | 0.96 % | 9.5 |
| 10 | 0.07 % | 6.0 |

**(derived)** Measured railway values: cutting at 930 MHz, mean K 1.52 dB with a standard deviation of **4.67 dB** (of K, not of shadowing), fade depth about 17 dB [He et al., TAP 2013]. The mean K alone predicts about 16.8 dB, consistent with that depth. For 2.35 GHz cutting and 1.89 and 2.65 GHz viaduct, median K was 4, 8 and 4 dB [P.1411-13, Table 36].

## 2.12 Nakagami-m

$$p(r)=\frac{2m^m r^{2m-1}}{\Gamma(m)\Omega^m}e^{-mr^2/\Omega},\qquad m\ge\tfrac12$$

[P.1057-7] m = 1 is Rayleigh, m = ½ is one-sided Gaussian (worse than Rayleigh). A Rician channel is often mapped by m ≈ (K+1)²/(2K+1).

| | |
|---|---|
| **Measurements needed** | m from the variance of power: m = Ω²/var(r²) |
| **Assumptions** | None physical: a flexible curve that fits many data sets and simplifies integrals |
| **Limitations** | **Do not use the Rician mapping for deep fades.** At low level Nakagami outage falls as x^m, Rician always as x. They diverge exactly where reliability is decided |
| **Railway applicability** | Descriptive fits. In the 930 MHz cutting, Rice fitted best in 68.4 % of segments and Nakagami in 28.6 % [He et al., TAP 2013] |

![Distributions](../../simulations/rf-dsp/figures/png/fig12_fading_distributions.png)

## 2.13 Clarke-Jakes Doppler model

$$R(\tau)=J_0(2\pi f_d\tau),\qquad S(f)=\frac{1}{\pi f_d\sqrt{1-(f/f_d)^2}},\ |f|<f_d,\qquad f_d=\frac{v}{\lambda}$$

[P.1407-8; TS 45.005, Annex C as the "CLASS" spectrum]

| Variable | Meaning | Unit |
|---|---|---|
| f_d | maximum Doppler shift | Hz |
| v | speed | m/s |
| τ | time lag | s |
| J₀ | Bessel function of order zero | none |

| | |
|---|---|
| **Valid range** | Over distances where scatterers do not change, a few metres to tens of metres on a railway |
| **Measurements needed** | Doppler spectrum or autocorrelation |
| **Assumptions** | Waves arrive uniformly from all horizontal directions; vertical omnidirectional antenna |
| **Limitations** | A train roof antenna sees a strongly directional field: a line near +f_d or −f_d plus weak scatter. Clarke's spectrum is then pessimistic about fading *rate* and wrong about the *mean offset* |
| **Railway applicability** | Worst case and test-bench standard. TS 45.005 adds a direct path at 0.7 f_d for its rural profile |

Two independent generators were built and compared: spectral shaping, and the Zheng-Xiao sum of sinusoids [Zheng & Xiao 2003]. Their correlation follows J₀ with rms errors of 0.005 and 0.021.

![Doppler correlation](../../simulations/rf-dsp/figures/png/fig14_doppler_correlation.png)

## 2.14 Multipath, delay spread and coherence bandwidth

$$h(t,\tau)=\sum_i a_i(t)\delta(\tau-\tau_i),\quad \bar\tau=\frac{\sum P_i\tau_i}{\sum P_i},\quad \sigma_\tau=\sqrt{\frac{\sum P_i\tau_i^2}{\sum P_i}-\bar\tau^2}$$

$$C(\Delta f)=\frac{\sum P_i e^{-j2\pi\Delta f\tau_i}}{\sum P_i},\qquad B_c:\ |C(B_c)|=c$$

[P.1407-8], which uses thresholds c of 0.5 and 0.9.

| Variable | Meaning | Unit |
|---|---|---|
| P_i, τ_i | mean power and delay of path i | none, s |
| σ_τ | rms delay spread | s |
| B_c | correlation (coherence) bandwidth at level c | Hz |

| | |
|---|---|
| **Valid range** | Wide-sense stationary, uncorrelated scattering; about 10 m of travel according to [TS 45.005, Annex C] |
| **Measurements needed** | Wideband sounding; a stated noise threshold, because σ_τ depends strongly on it |
| **Limitations** | σ_τ alone does **not** fix B_c. For an exponential profile B₀.₅ = 0.276/σ_τ and B₀.₉ = 0.077/σ_τ. The laboratory's hillside profile reaches 2.8/σ_τ |
| **Railway applicability** | Measured medians (95 %): viaduct 101 (210) ns at 2.65 GHz and 29 (120) ns at 1.89 GHz, cutting 38 (171) ns at 2.35 GHz [P.1411-13, Table 36]. Short on open line; hills and cities are the long cases |

**Lower bound.** Whatever the profile, B_c ≥ arccos(c)/(2πσ_τ), so at least 0.167/σ_τ for c = 0.5 **(derived, [06.9](06-derivations.md#69-coherence-bandwidth))**; checked on 20 random profiles.

![Impulse responses](../../simulations/rf-dsp/figures/png/fig29_impulse_responses.png)

### Tapped-delay-line profiles in standards

| Family | Purpose | Character |
|---|---|---|
| GSM RAx, HTx, TUx, EQx, TIx [TS 45.005, Annex C] | Receiver conformance for GSM; x is speed in km/h | Rural with direct path, hilly to about 20 µs, urban |
| 3GPP TU, RA, HT, 20 taps [TR 25.943] | UMTS deployment, derived from COST 259 | Finer delay resolution |
| 3GPP high-speed train [TS 36.104, Annex B.3] | LTE base station conformance | **No fading at all**: a pure Doppler trajectory at up to 350 km/h (open) and 300 km/h (tunnel) |

These profiles are conformance tools. Passing one does not mean that a particular line behaves like it. Tap tables are cited, not copied, and the laboratory uses invented profiles.

---

## 2.15 Tunnel as a lossy waveguide

At UHF a railway tunnel is many wavelengths wide and works as an oversized waveguide with lossy dielectric walls. For the fundamental mode in a rectangular section, horizontal polarization [P.2040-4, eqs. (45)–(50)]:

$$L=K\lambda^2\left\{\mathrm{Re}\!\left[\frac{\bar\varepsilon}{a^3\sqrt{\bar\varepsilon-1}}+\frac{1}{b^3\sqrt{\bar\varepsilon-1}}\right]-\frac{\lambda}{2\pi}\mathrm{Im}\!\left[\frac{|\bar\varepsilon|^2}{a^4(\bar\varepsilon-1)}+\frac{1}{b^4(\bar\varepsilon-1)}\right]\right\}\ \text{dB/m}$$

$$L_{rough}=K\pi^2\lambda h^2\left(\frac1{a^4}+\frac1{b^4}\right),\qquad L_{tilt}=\frac{K\pi^2\theta^2}{\lambda}$$

| Variable | Meaning | Unit |
|---|---|---|
| a, b | width and height | m |
| ε̄ | complex relative permittivity of the wall | none |
| h | rms wall roughness | m |
| θ | rms wall tilt | rad |
| K | shape factor: 4.34 rectangle, 5.09 circle, 5.13/5.09 arch (horizontal/vertical) | none |

| | |
|---|---|
| **Valid range** | λ much smaller than πa√(ε_r1−1)/ε_r1 and πb√(ε_r2−1) [eq. (47)]. The Recommendation reports agreement with measurement from 200 MHz to 12 GHz in **one empty underground pedestrian corridor**, 6.4 × 3.0 m [clause 2.2.3.2, Table 2]. It cites no railway tunnel |
| **Measurements needed** | Cross-section, wall material, level against distance with and without a train |
| **Assumptions** | Straight, empty, uniform; one material for the side walls and one for floor and roof; far enough in for only the fundamental mode to survive; Gaussian roughness and tilt terms, given for the rectangular section only |
| **Limitations** | No train, no curve, no niches, no junctions; coupling loss at the entrance is separate. By day, with **pedestrians** in the corridor, the same source calls the theory "not applicable" [clause 2.2.3.2]. A train obstructs far more |
| **Railway applicability** | Correct physics for the *trend* and for the choice of band and polarization. A train fills much of the section, and curves add loss; figures of several dB per 100 m appear in abstracts that could not be opened |

**Example.** 9 × 6 m, ε_r = 5.24, σ = 0.046 S/m, horizontal polarization, 5 cm roughness, 0.3° tilt:

| Frequency | Smooth walls | Roughness | Tilt | Total (dB/100 m) |
|---|---|---|---|---|
| 400 MHz | 1.35 | 0.007 | 0.16 | 1.51 |
| 900 MHz | 0.27 | 0.003 | 0.35 | 0.63 |
| 1 GHz | 0.22 | 0.003 | 0.39 | 0.62 |
| 2 GHz | 0.06 | 0.002 | 0.78 | 0.84 |

The wall constants are those of concrete in [P.2040-4, Table 3], which covers 1 to 100 GHz. The rows at 400 and 900 MHz therefore extrapolate the material data and hold σ constant.

Three consequences **(derived)**:

- Smooth-wall loss falls as 1/f² and 1/size³. A tunnel that is hopeless at 150 MHz may carry 900 MHz for kilometres.
- Tilt loss grows with f, so an optimum exists: 1.04 GHz for these invented values. The optimum moves with the *unknown* roughness and tilt, so the figure is an illustration.
- Polarization along the wider side loses less: 0.27 against 0.60 dB/100 m at 900 MHz.

The closed form was compared with the characteristic equation of [Zhou et al. 2013, eqs. (46)–(48)]: for loss-free wall material within 0.05 % at 1 GHz and above, once the rounded constant 4.34 is replaced by 4.3429; with the lossy walls of the example within 1 % at 1 GHz and 0.3 % at 2 GHz.

**Near zone.** Close to the transmitter many modes exist and the loss resembles free space with deep fluctuations. The laboratory uses w²/λ (270 m at 1 GHz, 9 m wide) as the break. Published formulas differ [Liu et al., tunnel survey]; the choice is `NOT_VALIDATED`.

**Cut-off.** The lowest cut-off of an ideal conducting guide 9 m wide is 16.7 MHz, far below any band of interest.

![Tunnel](../../simulations/rf-dsp/figures/png/fig27_tunnel.png)

**Leaky feeder.** Many tunnels use a radiating cable. Its budget is: feed level − longitudinal loss (dB/100 m) × length − coupling loss (dB, at 2 m, for 50 % or 95 % of positions). Both values come from the manufacturer's data sheet, and the result is more predictable than a free wave. **(judgement)**

---

## 2.16 Antenna polarization

Between two linear antennas rotated by α in a field with cross-polar discrimination X (linear):

$$L_{pol}=-10\log_{10}\left[\frac{X}{1+X}\cos^2\alpha+\frac{1}{1+X}\sin^2\alpha\right]\ \text{dB}$$

**(derived)**

| | |
|---|---|
| **Measurements needed** | X in the environment |
| **Assumptions** | The two polarizations fade independently, mean powers only |
| **Limitations** | Ignores antenna patterns; X itself varies |
| **Railway applicability** | Roof antennas are vertical and mounted on a large ground plane, so mismatch with vertical masts is small. A handheld terminal is tilted arbitrarily: expect 3 dB on average |

**Example.** 20° tilt in a pure field costs 0.5 dB, 45° costs 3.0 dB. Fully crossed antennas would lose everything in free space, but only 10.4 dB when X = 10 dB: scattering rescues the link. The same effect makes polarization diversity work.

## 2.17 Penetration loss and train carriages

**Thin conducting film** (metallised window) at normal incidence:

$$L=20\log_{10}\left(1+\frac{Z_0}{2R_s}\right)$$

**(derived, [06.8](06-derivations.md#68-thin-conducting-film))**

| Variable | Meaning | Unit |
|---|---|---|
| R_s | sheet resistance of the film | Ω per square |
| Z₀ | impedance of free space, 376.73 | Ω |

R_s = 3, 5, 10 Ω give 36.1, 31.7 and 25.9 dB, independent of frequency. This explains the 20–30 dB that measurements attribute to metallised glass, while plain glass loses less than 3 dB [DfT/Arup].

**Whole carriage.** Several paths act in parallel, so powers add and the *leakiest* wins:

$$L_{tot}=-10\log_{10}\sum_i a_i\,10^{-L_i/10},\qquad \sum a_i=1$$

**Example.** 30 % window area, 50 dB body: 7.2 dB with plain glass (2 dB), 32.2 dB with coated glass (27 dB). Leaving 1 % of the area uncoated at 2 dB brings it back to 21.6 dB. That is the principle behind laser-structured, frequency-selective windows.

| | |
|---|---|
| **Valid range** | Film much thinner than its skin depth; panels larger than λ |
| **Measurements needed** | Loss per carriage type and frequency, at many angles and seats |
| **Limitations** | Real loss varies with grazing incidence along the track, doors, gangways and passengers |
| **Railway applicability** | Reported vehicle loss in Britain: 3 to 28 dB across types and spot frequencies from 702.5 to 5500 MHz [DfT/Arup]. **A driver's radio with a roof antenna avoids this loss entirely; handheld terminals do not** |

Building entry loss models such as [P.2109-2] cover houses and offices from 80 MHz. They must not be used for trains.

![Penetration](../../simulations/rf-dsp/figures/png/fig28_penetration.png)

## 2.18 Noise environment

[P.372-18] gives man-made noise as F_am = c − d log f (MHz), for instance c = 76.8 and d = 27.7 in cities, but only for **0.3 to 250 MHz**. Extrapolating to 900 MHz is not supported by the Recommendation. Electric traction adds pantograph arcing, for which no opened source gave usable 900 MHz statistics. The noise at a train antenna is therefore an open measurement question, not a table value.
