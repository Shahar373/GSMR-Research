# 6. Mathematical derivations

Results quoted elsewhere, derived from stated premises. Q(x) = ½ erfc(x/√2). Each entry names the test that checks it.

## 6.1 Free-space loss

An isotropic source of power P spreads it over 4πd². An isotropic antenna has effective aperture λ²/4π. The received fraction is

$$\frac{P_r}{P_t}=\frac{1}{4\pi d^2}\cdot\frac{\lambda^2}{4\pi}=\left(\frac{\lambda}{4\pi d}\right)^2$$

and its negative in decibels is 20 log₁₀(4πd/λ). In units of km and MHz the constant is 20 log₁₀(4π·10⁹/c) = 32.448. *Test:* `test_fspl_matches_p525_rounded_form`.

## 6.2 MSK minimum tone spacing

Two tones of frequency difference Δ with the same start phase have correlation over T

$$\rho=\frac1T\int_0^T\cos(2\pi\Delta t)\,dt=\frac{\sin 2\pi\Delta T}{2\pi\Delta T}$$

which first vanishes at Δ = 1/(2T). Since Δ = h/T for binary symbols ±1 with deviation h/(2T), h = ½. With unknown phase the condition becomes sinc(ΔT) = 0, so Δ = 1/T: non-coherent orthogonal FSK needs twice the spacing. *Test:* `test_msk_frequency_is_plus_minus_quarter_rate`.

## 6.3 Gaussian frequency pulse

A Gaussian low-pass H(f) = exp(−(ln2/2)(f/B)²) is 3 dB down at f = B. Its impulse response is Gaussian with standard deviation

$$\delta=\frac{\sqrt{\ln2}}{2\pi B}$$

Convolving it with a rectangular pulse of height 1/(2T) and width T gives

$$g(t)=\frac1{2T}\left[Q\!\left(\frac{t-T/2}{\delta}\right)-Q\!\left(\frac{t+T/2}{\delta}\right)\right]$$

The area is ½ for every B, so the final phase step stays πh. The pulse is infinite; the laboratory truncates it to ⌈1/BT⌉+1 symbols and restores the area. *Test:* `test_gaussian_pulse_tends_to_msk_and_has_stated_bandwidth`.

## 6.4 CPM distance and union bound

For two constant-envelope signals of energy Eb per bit over n symbols

$$D^2=\int|s_1-s_2|^2dt=2E_b\cdot\frac1T\int_0^{nT}[1-\cos\Delta\varphi(t)]\,dt\equiv2E_b\,d^2$$

in the convention where antipodal signals have D² = 4Eb, d² = 2. The pairwise error probability is Q(√(d²Eb/N0)).

Δφ depends only on the difference sequence γ_i = a_i − b_i ∈ {−2,0,2}: Δφ = 2πh Σγ_i q(t−iT). Paths merge when the accumulated difference is a multiple of 2π; for h = ½, when Σγ_i is a multiple of 4. The shortest merging differences have two non-zero entries. For MSK their distance is 2, equal to BPSK.

A difference sequence with w non-zero entries occurs with probability 2^(−w) and causes w bit errors, so

$$P_b\le\sum_\gamma w_\gamma2^{-w_\gamma}Q\!\left(\sqrt{d_\gamma^2E_b/N_0}\right)$$

*Tests:* `test_cpm_distance_references`, `test_cpm_detector`.

**CPM spectrum.** For independent equiprobable data the autocorrelation at lag τ, averaged over one symbol of t, is

$$R(\tau)=\frac1T\int_0^T\prod_i\cos\big(2\pi h[q(t+\tau-iT)-q(t-iT)]\big)dt$$

Beyond the pulse length every extra symbol multiplies R by cos πh, which is zero for h = ½. The transform is then over a finite interval and the spectrum is exact up to sampling. *Test:* `test_exact_cpm_spectrum_equals_msk_closed_form`.

## 6.5 Doppler shift and its rate

Phase of a wave from a source at distance r(t) is −2πr/λ, so f_D = −(1/λ) dr/dt. With s the distance still to go along the track and lateral distance d, r = √(s²+d²) and ds/dt = −v:

$$f_D=\frac{v}{\lambda}\frac{s}{\sqrt{s^2+d^2}},\qquad\frac{df_D}{dt}=-\frac{v^2}{\lambda}\frac{d^2}{(s^2+d^2)^{3/2}}$$

The magnitude of the rate peaks at s = 0 with v²/(λd). *Test:* `test_flyby_is_the_derivative_of_range`.

## 6.6 Two-ray model

For horizontal distance x much larger than the heights the path difference is

$$\Delta=\sqrt{x^2+(h_t+h_r)^2}-\sqrt{x^2+(h_t-h_r)^2}\approx\frac{2h_th_r}{x}$$

At grazing incidence Γ → −1 for both polarizations, so the field is the free-space field times |1 − e^(−jkΔ)| = 2|sin(kΔ/2)|.

- Peaks where kΔ/2 = π/2 + nπ. The last one is at x = 4h_t h_r/λ.
- For small argument the factor is kΔ = 4πh_t h_r/(λx), and

$$\frac{P_r}{P_t}=\left(\frac{\lambda}{4\pi x}\right)^2\left(\frac{4\pi h_th_r}{\lambda x}\right)^2=\frac{h_t^2h_r^2}{x^4}$$

The wavelength cancels. The factor equals one, and loss equals free space, at kΔ/2 = π/6, or x = 12h_t h_r/λ, three break distances. *Tests:* `test_two_ray_limits`, `test_two_ray_extrema`.

## 6.7 Knife edge

The path over an edge at height h is longer by h²/2·(1/d₁+1/d₂); its phase is (π/2)ν². Integrating Huygens sources above the edge gives the Fresnel integral F(ν). At ν = 0 exactly half the wavefront remains, so the field halves: 6.02 dB. Setting the excess path to nλ/2 gives h = F_n and ν = √(2n). *Tests:* `test_knife_edge_reference_points`, `test_nu_and_fresnel_zone_agree`.

## 6.8 Thin conducting film

A film thinner than its skin depth carries a surface current J = E/R_s without changing E across it. In the transmission-line picture it is a shunt resistance R_s across a line of impedance Z₀. The parallel combination loads the wave:

$$\tau=\frac{2(R_s\|Z_0)}{(R_s\|Z_0)+Z_0}=\frac{2R_s}{2R_s+Z_0}=\frac{1}{1+Z_0/2R_s}$$

*Test:* `test_thin_film_against_transfer_matrix`, which solves the full layered-medium problem and agrees within 0.01 dB.

## 6.9 Coherence bandwidth

**Exponential profile.** The transform of e^(−τ/σ)/σ is 1/(1+j2πfσ), with magnitude c at

$$B_c=\frac{\sqrt{c^{-2}-1}}{2\pi\sigma}$$

0.276/σ for c = 0.5 and 0.077/σ for c = 0.9.

**Two equal paths** spaced t: |C| = |cos(πft)|, so B₀.₅ = 1/(3t) with σ_τ = t/2, or 0.167/σ_τ.

**Lower bound.** The profile normalised to one is a probability density with standard deviation σ_τ. For any distribution |C(f)| ≥ cos(2πfσ_τ) while the argument is below π/2, with equality for two equal paths. So B_c ≥ arccos(c)/(2πσ_τ). The bound is known from Fleury (1996) **(textbook, not opened)**. *Test:* `test_coherence_bandwidth_respects_the_lower_bound`.

## 6.10 Doppler error floor

Differential detection of BPSK uses z = r₁r₀*. In Rayleigh fading r₀ and r₁ are zero-mean Gaussian with variance γ+1 (noise normalised) and covariance ργ, ρ = J₀(2πf_dT). For such a quadratic form the probability of the wrong sign is

$$P=\frac12\left(1-\frac{\rho\gamma}{1+\gamma}\right)=\frac{1+\gamma(1-\rho)}{2(1+\gamma)}\xrightarrow{\gamma\to\infty}\frac{1-\rho}{2}$$

With J₀(x) ≈ 1−x²/4 the floor is (πf_dT)²/2. *Tests:* `test_fading_floor_and_frame_error_rate`, experiment E05.

## 6.11 BPSK in fading and diversity

Averaging Q(√(2g)) over an exponential distribution of mean γ, by parts, gives ½(1−√(γ/(1+γ))). Expanding for large γ gives 1/(4γ).

For Rician and Nakagami channels use Craig's form Q(x) = (1/π)∫₀^{π/2} exp(−x²/2sin²θ)dθ. The average becomes one integral over the moment generating function of the SNR, computed numerically.

**Maximal ratio.** Weighting each branch by its conjugate gain and adding makes the SNRs add. The sum of L exponentials is Gamma distributed:

$$P(\textstyle\sum\gamma_i<x\bar\gamma)=1-e^{-x}\sum_{k=0}^{L-1}\frac{x^k}{k!}\approx\frac{x^L}{L!}$$

The exponent L is the diversity order. Selection gives (1−e^(−x))^L ≈ x^L: same order, worse by L!. *Tests:* `test_formulas_agree_where_they_must`, `test_outage_formulas`.

## 6.12 Level crossings

For a Rayleigh process the envelope and its derivative are independent at one instant, the latter Gaussian with variance π²f_d²Ω. Rice's formula N = ∫₀^∞ ṙ p(R,ṙ)dṙ gives

$$N_\rho=\sqrt{2\pi}f_d\,\rho e^{-\rho^2},\qquad\bar t=\frac{P(r<R)}{N_\rho}=\frac{e^{\rho^2}-1}{\sqrt{2\pi}f_d\,\rho}$$

with ρ = R/√Ω. *Test:* `test_crossing_rate_and_fade_duration`.

## 6.13 Quantisation noise

A uniform error over one step Δ has variance Δ²/12. A full-scale sine of amplitude A = 2^(N−1)Δ has power A²/2, so

$$SQNR=\frac{A^2/2}{\Delta^2/12}=\frac32\,2^{2N}$$

or 6.02N + 1.76 dB. At 2 bits the error is not uniform and the laboratory finds 1 dB less.

## 6.14 Least-squares estimation error

ĥ − h = (AᴴA)⁻¹Aᴴn has covariance σ²(AᴴA)⁻¹. The trace is smallest, for fixed pilot energy, when AᴴA is proportional to the identity: N·I for unit-power pilots. Then the error is σ²L/N. *Test:* `test_ls_estimate_is_exact_without_noise_and_unbiased_with_it`.

## 6.15 Coverage

At relative distance x the mean level exceeds the edge level by −10n log₁₀x. The local probability is Φ((m−10n log₁₀x)/σ). Weight 2x dx gives the disc average, which has a closed form with error functions; weight dx gives the track average, integrated numerically. *Tests:* `test_disc_coverage_against_integration`, `test_track_coverage_against_monte_carlo`.

## 6.16 Confidence of an error count

With n independent trials and k errors the exact (Clopper-Pearson) limits solve P(K ≥ k | p_low) = P(K ≤ k | p_high) = 2.5 %. For small p the relative half-width is about 1.96/√k: ±62 % for 10 errors, ±20 % for 100. With zero errors the 95 % upper limit of a two-sided interval is 3.7/n (one-sided 3.0/n). *Tests:* `test_clopper_pearson_inverts_the_binomial_tails`, `test_intervals_at_the_edges`.
