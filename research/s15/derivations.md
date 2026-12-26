# S15 derivations

Each section starts from the definition and ends at the function in [`s15ref`](s15ref/) that evaluates it. Units are SI. The results are textbook physics and statistics unless marked otherwise; they were worked out here, not quoted. No standard was opened for this document. "Test" names the check in [`tests/`](tests/).

Symbols: c speed of light, λ wavelength, k wavenumber 2π/λ, v speed, γ mean Eb/N0 as a ratio, Q(x) Gaussian tail probability, J₀ and I₀ Bessel functions.

## 1. Doppler shift

A wave of frequency f arrives along a path of length r(t). Its phase is −2πr/λ, so the received frequency is shifted by

$$f_d(t)=-\frac{1}{\lambda}\frac{dr}{dt}$$

With α the angle between the velocity and the direction to the source, dr/dt = −v cos α, hence

$$f_d=\frac{v}{\lambda}\cos\alpha,\qquad \lambda=\frac{c}{f}$$

The shift is positive while approaching. Its largest magnitude v/λ occurs at α = 0 and 180°. Unit check: (m/s)/m = 1/s.

*Worked case:* 500 km/h = 138.889 m/s at 925 MHz. λ = 299792458/925000000 = 0.324100 m; f_d = 428.537 Hz.

**Passing a mast.** With r = √(s² + d²), s the distance still to go and d the lateral distance:

$$f_d=\frac{v}{\lambda}\frac{s}{r},\qquad \frac{df_d}{dt}=-\frac{v^2}{\lambda}\frac{d^2}{r^3}$$

The rate peaks at −v²/(λd) beside the mast.

**Relativity.** For a moving receiver the exact ratio is Γ(1 + β cos α), with β = v/c, Γ = (1−β²)^(−1/2) and the angle in the frame of the source. Expanded, the term beyond β cos α is β²/2 for every angle. At 500 km/h this is 1.1·10⁻¹³ of the carrier, or 0.0001 Hz.

**Two-way offset.** A terminal that locks to the shifted downlink transmits with the same error; the uplink adds the shift again: 2v/λ.

**Coherence time.** With waves from all directions in the plane, the average of exp(j2πf_dτ cos α) over α is J₀(2πf_dτ). The coherence time at correlation ρ is the first τ with J₀ = ρ. For ρ = 0.5 this is 0.2421/f_d.

→ `mobility.py`. *Tests:* whole-number arithmetic, angle convention, comparison with a numerical derivative of the distance.

## 2. Path loss

**Free space.** Power P spreads over 4πd². An isotropic antenna collects it with the area λ²/4π:

$$L=\left(\frac{4\pi d}{\lambda}\right)^2$$

**Reflection.** Only the field components along the surface matter. They behave as on a transmission line with impedance Z = 1/k_z for an electric field parallel to the surface and Z = k_z/ε otherwise. With grazing angle ψ, k_z ∝ sin ψ above and √(ε − cos²ψ) below:

$$R=\frac{Z_2-Z_1}{Z_2+Z_1},\qquad \varepsilon=\varepsilon_r-\frac{j\sigma}{2\pi f\varepsilon_0}$$

For vertical polarisation two-ray models count the sign in the magnetic field, which reverses R.

**Two rays.** The fields of both paths add. Their length difference is written as 4h_t h_r/(r₁+r₂), because subtracting two nearly equal lengths loses digits. For grazing incidence R → −1, and the loss tends to d⁴/(h_t h_r)². The last maximum lies near 4h_t h_r/λ.

**Knife edge.** Of the Kirchhoff integral over the plane only the part above the edge remains. Relative to the full plane:

$$\frac{E}{E_0}=\frac{1+j}{2}\int_\nu^\infty e^{-j\pi t^2/2}\,dt$$

The integral is evaluated through the Fresnel integrals. At ν = 0 exactly half the field remains: 6.02 dB.

**Fresnel zone.** The radius is where the detour √(d₁²+h²) + √(d₂²+h²) − d₁ − d₂ equals n half wavelengths. The reference solves this without the usual parabolic approximation.

**Thin film.** A sheet of resistance R_s in free space is a shunt on a matched line of impedance Z₀. The voltage divider gives a loss of 20 log₁₀(1 + Z₀/2R_s).

**Tunnel, smooth walls (S15 route).** The fundamental mode between walls a distance a apart consists of two plane waves at the grazing angle sin φ = λ/2a. One wave meets a wall every a/tan φ metres. Each reflection keeps |R|² of the power. The sum over both wall pairs is

$$L=-10\log_{10}|R_a|^2\,\frac{\tan\varphi_a}{a}-10\log_{10}|R_b|^2\,\frac{\tan\varphi_b}{b}\quad\text{dB/m}$$

For horizontal polarisation the side walls see the vertical coefficient and floor and roof the horizontal one. The laboratory solves the waveguide equations instead. Both agree within 1 % at 1 GHz and above.

**Tunnel, rough walls (open, S15-D-10).** A wall with Gaussian height deviation h gives the reflected ray a phase deviation of 2kh sin φ. The mean field drops by exp(−(2kh sin φ)²/2), the mirrored power by exp(−(2kh sin φ)²). With sin φ = λ/2a the exponent is 4π²h²/a². With λ/2a² reflections per metre:

$$L=\frac{10}{\ln 10}\,2\pi^2h^2\lambda\left(\frac1{a^4}+\frac1{b^4}\right)$$

The laboratory's formula, quoted there from P.2040-4, has no factor 2. The reflection rate cannot be the reason, since it gives the correct smooth-wall loss. The difference may lie in the definition of h or in how much scattered power stays in the mode. The original source could not be opened. **This derivation is a heuristic and does not show the published term to be wrong.**

→ `propagation.py`. Hata and rural macro are transcribed there, not derived.

## 3. Shadowing

**Margin.** P(X < m) = p for a normal X with deviation σ gives m = σΦ⁻¹(p).

**Coverage.** At the fraction x of the cell radius the level is 10n log₁₀(1/x) dB higher than at the edge. The local probability is Φ((m − 10n log₁₀x)/σ). Averaging with weight dx gives the coverage of a track, with weight 2x dx that of a disc. The reference substitutes u = ln x, which removes the singular slope at small x.

**Fitted exponent with correlated shadowing.** Least squares gives the slope as Σw_i y_i with w_i = (u_i − ū)/Σ(u_j − ū)² and u = 10 log₁₀ d. Its variance is

$$\operatorname{Var}=\sum_{i,j}w_iw_j\,\sigma^2e^{-|x_i-x_j|/D}$$

For equal steps the double sum collapses to one pass, because the correlation is a geometric sequence.

→ `propagation.py`. *Test:* direct double sum.

## 4. Fading

**Error rate.** The power u of a Rayleigh channel is exponential, that of a Rice channel follows (1+K)exp(−K−(1+K)u) I₀(2√(K(1+K)u)), and the sum over L combined branches is gamma distributed with shape L. The error rate is the mean of Q(√(2γu)). The reference integrates this directly; the laboratory uses closed forms and an angular integral.

**Differential detection without noise.** The channel gains of two symbols have the correlation ρ = J₀(2πf_dT). Given the first, the second is ρh₀ plus complex noise of variance 1 − ρ². A decision on the sign then fails with probability (1 − ρ)/2 on average.

**Crossings of a continuous envelope.** Envelope r and its slope are independent; the slope is Gaussian with variance (πf_d)²·E[r²]. The rate of downward crossings of the level R·r_rms is

$$N=\sqrt{2\pi}\,f_d\,R\,e^{-R^2}$$

The mean fade lasts (1 − e^{−R²})/N, because time share = rate × duration.

**Crossings counted on samples (S15).** A counter registers a crossing when one sample lies above and the next one below. With sampling interval T_s and P₂ the probability that both lie below:

$$N_s=\frac{(1-e^{-R^2})-P_2(\rho)}{T_s},\qquad \rho=J_0(2\pi f_dT_s)$$

Conditioned on a geometric index k with weight (1−ρ²)ρ^{2k}, both powers are independent gamma variables of shape k+1. So

$$P_2=(1-\rho^2)\sum_{k\ge0}\rho^{2k}\,\Gamma_{k+1}\!\left(\frac{R^2}{1-\rho^2}\right)^2$$

with Γ the gamma distribution function. N_s is always smaller than N and tends to it as T_s → 0.

**A finite sum of waves (S15).** For N equal waves with random phases E|h|⁴ = 2 − 1/N instead of 2. The first correction of the exponential density uses the Laguerre polynomial L₂(u) = 1 − 2u + u²/2:

$$p(u)\approx e^{-u}\left[1-\frac{L_2(u)}{2N}\right],\qquad P(|h|^2<x)\approx1-e^{-x}-\frac{x-x^2/2}{2N}e^{-x}$$

Deep fades are rarer by the fraction 1/2N. This is an expansion to first order in 1/N.

**K from moments.** With s = K/(K+1), E r⁴/(E r²)² = 2 − s².

→ `fading.py`

## 5. Multipath and equalisers

**Delay spread.** Mean τ̄ = Σpτ. The variance is written as Σ_{i<j} p_i p_j (τ_i−τ_j)², so nothing cancels.

**Coherence bandwidth.** C(f) = Σp_i exp(−j2πfτ_i). |C| cannot change faster than 2π·(rms spread) per hertz, so a step of (|C| − level)/slope never passes a crossing. The search is therefore exact, without a grid.

**Linear equaliser.** With the convolution matrix C (rows: symbols, columns: taps) and noise variance N₀, the mean square error for decision delay d is minimal for w = (CᵀC + N₀I)⁻¹Cᵀe_d, and

$$1-\mathrm{MMSE}(d)=\left[C(C^TC+N_0I)^{-1}C^T\right]_{dd}$$

**Why two delays tie.** For a symmetric channel, reversing the order of rows and of columns leaves C unchanged. Then the matrix above is unchanged by reversal of both indices, so the diagonal is symmetric: delay d is exactly as good as delay (n + 1) − d for 3 channel taps and n = 21. Unless the centre delay 11 wins, the maximum is attained twice. In rational arithmetic, with N₀ taken as the exact value of its floating-point number:

| Eb/N0 (dB) | Best delays | Margin over the next best |
|---|---|---|
| 0 | 10 and 12 | 1.7·10⁻¹² |
| 2, 4, 6, 8 | 11 | larger |
| 10 | 10 and 12 | 4.0·10⁻⁶ |
| 12 | 10 and 12 | 5.9·10⁻⁶ |
| 14 | 11 | larger |

Rounding errors near 10⁻¹⁶ decide between equal values, but cannot bridge these margins. A tolerance of 10⁻¹² lies between the two.

**Exact error rate.** After the equaliser the decision variable is c_d s_d + Σ c_k s_k + noise, with c = h * w and real Gaussian noise of deviation σ = √(N₀/2)·|w|. The interference is a sum of independent two-point variables, whose characteristic function is a product of cosines. Inversion gives

$$P=\frac12-\frac1\pi\int_0^\infty\frac{\sin(c_dt)}{t}\prod_{k\ne d}\cos(c_kt)\,e^{-\sigma^2t^2/2}\,dt$$

**Which noise variance?** The equaliser above expects complex noise of variance N₀. BPSK decides on the real part, where only N₀/2 is present, and here channel and symbols are real. Designing with N₀/2 minimises the error that counts.

**Sequence detection.** Two sequences that differ by an error pattern e have the distance d² = |h * e|² and are confused with probability Q(√(2d²γ)). A pattern with w errors fits the data with probability 2^{−w}, in two signs. Summing w·2·2^{−w}·Q over all patterns gives an upper bound; the nearest pattern alone, counted as one error, gives a lower bound. Patterns up to 9 symbols were enumerated; at low Eb/N0 longer ones matter and the upper bound says nothing.

**Channel estimate from pilots.** The least-squares error is N₀·trace((PᵀP)⁻¹). The reference averages it over all pilot words of full rank.

→ `multipath.py`. *Tests:* enumeration of all interference patterns; rational arithmetic for the tie.

## 6. Modulation

**QPSK and 16-QAM.** Each axis is a one-dimensional decision. For 16-QAM the levels ±1, ±3 have a mean energy of 10 for both axes; the error probabilities follow from the distances to the thresholds 0 and ±2.

**π/4-DQPSK.** The phase of one noisy symbol serves as reference for the next. The error rate is the density of that phase, integrated against Q(√(2E_s/N₀)·cos(π/4 − θ)).

**Non-coherent FSK.** The envelope of the sent tone is Rician, those of the M−1 others Rayleigh. An error occurs when any of them is larger. Of the wrong symbols M/2 out of M−1 have a given bit wrong.

**MSK and GMSK.** The phase is π Σ a_i q(t − iT), with q rising from 0 to ½. The Gaussian filter is written with Q-functions and is not cut off.

- *Autocorrelation:* for independent data the mean is a product over symbols of cos(π[q(t+τ−iT) − q(t−iT)]).
- *Bandwidth:* the power within ±B/2 is 2∫R(τ) sin(πBτ)/(πτ) dτ. The spectrum is never sampled, so there is no aliasing.
- *Distance:* the squared distance over 2E_b is the integral of 1 − cos(phase difference) over the time in which two signals differ.

→ `modulation.py`. *Test:* MSK against its closed-form spectrum.

## 7. Noise and receiver figures

**Noise floor.** kT₀B in the source plus (F−1)kT₀B in the receiver: 10 log₁₀(kT₀B/1 mW) + NF. At 1 Hz and 290 K: −173.975 dBm.

**Quantiser.** Within one step the error q − sin a integrates over the phase in closed form. Summing over all steps gives the exact ratio for a full-scale sine. The usual 6.02N + 1.76 dB assumes uniform error.

**Phase noise.** E|e^{jφ} − 1|² = 2 − 2e^{−s²/2}. If the receiver first scales and rotates the points for the best fit, the ratio of error to signal becomes e^{s²} − 1. The two differ by a factor 1 + 3s²/8.

**Quantile as noise floor.** One periodogram bin of white noise is exponentially distributed; the mean of M independent ones is gamma distributed with shape M and mean 1. Its 25 % quantile u solves P(Gamma(M) < Mu) = 0.25. The floor read there is wrong by 10 log₁₀u. For M = 1, u = −ln 0.75 and the error is −5.41 dB. The share of noise bins above a threshold t over this floor is P(Gamma(M) > Mut).

**Interval of a counted rate.** The Clopper-Pearson limits are the two error probabilities at which the observed count lies exactly in the outer 2.5 % of the binomial distribution. Assumption: independent errors.

→ `noise.py`

## 8. Numerics

`numerics.py` implements Gauss-Legendre integration, bisection, J₀, I₀, the Fresnel integrals and the gamma and binomial distributions with `math.fsum`. Known values, identities and exact fractions test them. No random numbers are used, so the results repeat exactly apart from the last digits of the platform's math library.
