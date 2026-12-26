# RF, DSP and propagation research (S2)

Theory, models and a reproducible synthetic laboratory for railway mobile radio. Everything here is generic: random payloads, invented system parameters, no hardware, no real sites, no standardised synchronisation sequences and no live signals.

## Reading order

| Document | Answers |
|---|---|
| [Hebrew executive summary](executive-summary-he.md) | The whole work in two pages, in Hebrew |
| [01 Modulation and signal theory](01-modulation-and-signal-theory.md) | Why mobile systems use the modulations they use, and what GMSK trades away |
| [02 Propagation models](02-propagation-models.md) | Each model: equation, variables, range, measurements needed, limits, railway use |
| [03 Propagation comparison and railway environments](03-propagation-comparison.md) | Which model may be used where; open line, viaduct, cutting, tunnel, station, carriage |
| [04 High-speed mobility](04-high-speed-mobility.md) | What 0 to 400 km/h changes, with tables for ten speeds |
| [05 Receiver performance](05-receiver-performance.md) | From thermal noise to error rate, with impairments, equalisation and diversity |
| [06 Mathematical derivations](06-derivations.md) | Step-by-step derivations of the results used above |
| [07 Visual experiment catalog](07-visual-catalog.md) | Forty figures with assumptions and status (generated) |
| [08 Laboratory and validation](08-laboratory-and-validation.md) | How to run it, what was tested, sample counts and confidence intervals |
| [09 Handoff](09-handoff.md) | For the integration session |
| [10 Limitations and future experiments](10-limitations-and-future-work.md) | What this work does not show, and what to do next |
| [11 Scientific quality review](11-scientific-quality-review.md) | Seven critical points rechecked, with what is still unresolved |

Related: [source catalog](../../research/rf-dsp/source-catalog.md), [discrepancies](../../research/rf-dsp/discrepancies.md), [research status](../../research/rf-dsp/research-status.md), [requirements](../../requirements/rf-dsp/requirements.md), [laboratory code](../../simulations/rf-dsp/README.md).

## How statements are marked

| Mark | Meaning |
|---|---|
| **[source, clause]** | Verified: the full text was opened and the clause compared |
| **(derived)** | Worked out here from stated premises; steps in [06](06-derivations.md) or a test |
| **(textbook)** | Standard result reproduced from general knowledge; the book was not opened for this project |
| **(judgement)** | Engineering opinion, open to challenge |

Laboratory results also carry one of `ANALYTICALLY_VERIFIED`, `SIMULATION_VERIFIED`, `REFERENCE_VERIFIED` or `NOT_VALIDATED`. Every one of them is also `HARDWARE_NOT_TESTED`. **Agreement between a simulation and a formula shows that the code implements the model. It says nothing about how a real railway radio link performs.**

## Main findings

1. **GMSK trades a small distance loss for a large drop in leakage.** At BT = 0.3, compared with MSK, the 99 % bandwidth falls from 1.18 to 0.91 symbol rates, power leaking 1.5 symbol rates away drops by 25 dB, and the cost in noise performance is 0.49 dB with ideal sequence detection. The constant envelope survives a saturated amplifier unchanged, whereas filtered QPSK loses 46 dB of spectral containment in the same test. [01](01-modulation-and-signal-theory.md)
2. **No opened standard offers a path-loss model for railways at 900 MHz.** Research fits exist at 930 MHz for viaducts and cuttings, with exponents of 3.7 to 4.3, but each describes the lines it was measured on. Hata covers the frequency and not the environment; for one high-speed line, errors of 15 dB (Hata) and 20 dB (Winner) are reported at second hand. COST 231-Hata, often quoted for railways, starts at 1500 MHz. [03](03-propagation-comparison.md)
3. **"Coherence time" is not one number.** Common definitions differ by a factor of 5.6, almost as much as the difference between 80 and 400 km/h. State the definition. [04](04-high-speed-mobility.md)
4. **Speed hurts slow signalling more than fast signalling.** The irreducible error floor from Doppler falls roughly with the square of the symbol rate: at 400 km/h and 1 GHz it is 11 % at 2.4 ksym/s and 0.007 % at 100 ksym/s. [04](04-high-speed-mobility.md)
5. **Deep fades, not average level, set the margin.** In Rayleigh fading 0.1 % error rate needs 24 dB mean Eb/N0 against 6.8 dB without fading. A second antenna recovers more than half of that gap. [05](05-receiver-performance.md)
6. **Published numbers deserve checking.** The MSK row of a current ITU-R table is too high, most likely because of undersampling. The constant 0.68 in the common GMSK error formula is a fit to one piece of hardware, not theory. [Discrepancies](../../research/rf-dsp/discrepancies.md)
