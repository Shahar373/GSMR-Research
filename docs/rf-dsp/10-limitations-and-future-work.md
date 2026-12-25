# 10. Limitations and future experiments

## 10.1 Technical limitations

| ID | Limitation | Consequence |
|---|---|---|
| L-01 | No hardware and no measured signal were used | No statement about real equipment is possible |
| L-02 | Hata's paper, the COST 231 and COST 207 reports, Emslie et al. and several measurement papers could not be opened | Findings from them are second-hand and marked. Hata's formula was checked against 3GPP and ITU-R reprints |
| L-03 | The implemented mean path loss models are not railway models; published railway fits are quoted from a survey only and not implemented | Absolute coverage distances must not be derived from this work |
| L-04 | The tunnel is straight, empty and uniform, and the formula was checked by its source only in a pedestrian corridor | A train in the bore, curves and portals are missing, and these may dominate |
| L-05 | Clarke scattering is assumed for most mobility results | Pessimistic with a strong direct path; roof antennas see a directional field |
| L-06 | Fading is stationary within each run | Real stationarity distances are metres [P.1411-13, Table 35]: 3.4 to 5 m on a viaduct at 2.65 GHz, 0.51 m in a cutting at 2.35 GHz |
| L-07 | Detectors know timing, phase and channel | Results are upper bounds on performance |
| L-08 | No channel coding or interleaving | Frame reliability of a coded system cannot be inferred |
| L-09 | No interference waveforms, only power sums and leakage | Demodulator behaviour under a single strong neighbour is not shown |
| L-10 | Amplifier model has no memory and no phase distortion | Real regrowth differs, usually asymmetric |
| L-11 | Phase noise is a free-running oscillator | Overstates slow drift of a locked synthesiser |
| L-12 | Man-made and traction noise at 900 MHz has no opened source with usable statistics | Noise figures assume thermal noise only |
| L-13 | Cell-change model has two cells, one direction and no failure | Trends only |
| L-14 | The laboratory needs SciPy and Matplotlib | It is an optional part of the repository with its own environment ([ADR-0005](../decisions/ADR-0005-optional-scientific-dependencies.md)) |

## 10.2 Recommended future experiments

All are synthetic. None needs a radio.

| ID | Experiment | Question | Acceptance check | Effort |
|---|---|---|---|---|
| FX-01 | Channel held over a generic block, sequence detection, 0–500 km/h, several K | When does ageing, not noise, limit a coherent receiver? | Floor equals 1−J₀ prediction at K = 0 | Small |
| FX-02 | Generic convolutional code and interleaver over Doppler fading | At what speed does time interleaving start to work? | Uncoded case matches E05 | Small |
| FX-03 | Directional scattering (von Mises) and roof antenna pattern | How wrong is Clarke for open line? | Uniform case returns J₀ | Small |
| FX-04 | Chain of cells with correlated shadowing between sites | Overlap against speed and hysteresis | Analytic crossing without shadowing | Medium |
| FX-05 | Mode sum in a rectangular tunnel, near and far zone | Where is the break, and how deep are near-zone fades? | Fundamental mode at long range equals P.2040-4 | Medium |
| FX-06 | One constant-envelope interferer on CPM sequence detection | Is noise-like interference really pessimistic? | Many interferers converge to noise | Medium |
| FX-07 | Third-order products of two synthetic wideband signals | Blocking of a railway receiver by public bands | Two-tone formula | Small |
| FX-08 | Two antennas along the train, spacing 1–200 m | Gain in fading, shadowing and cell change | Zero and infinite correlation limits | Medium |
| FX-09 | Decision feedback and reduced-state detection | Cost of complexity | Full trellis as bound | Medium |
| FX-10 | Importance sampling for error rates below 10⁻⁶ | Reach railway-grade reliability numbers | Overlap with plain Monte Carlo | Medium |

## 10.3 Measurements that would settle open questions

Listed as research needs for the literature or a railway partner, not as tasks for this project.

- Rician K, shadowing and decorrelation at 900 MHz for viaduct, cutting, station and open line, from more than one line.
- Tunnel loss at 900 MHz with and without a train, straight and curved.
- Carriage loss at 900 MHz for current rolling stock as a distribution over seats and angles.
- Noise at a roof antenna under electric traction.
