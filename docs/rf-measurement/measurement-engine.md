# How the measurement engine works

Scope: general-purpose spectrum measurement, proposed in [ADR-0007](../decisions/ADR-0007-receive-only-rf-measurement.md). The code is in [`apps/rf`](../../apps/rf/README.md).

## Structure

```text
engine process                                                      application process
SDRplay API thread -> callback -> ring buffer -> analysis thread -> pipe -> RfClient -> window
                      copy only   4 M samples    FFT, measurements         newest frame only
```

- The callback copies samples and returns. It never waits, allocates no buffers of its own and does no analysis.
- The ring buffer has a fixed size. When it is full, the new block is dropped, counted and marked, so that no transform crosses the gap.
- If the analysis is slower than the samples, it leaves out the oldest ones and counts them as *skipped*. The display stays current.
- The engine is a process of its own. A window that hangs cannot delay the callback, and a crash inside the vendor library cannot close the window.
- Every change of frequency, rate, filter or manual gain marks the position in the stream. Averages and peak hold start again there. Samples during the change of the tuner are discarded and counted.
- If the device disappears, or no samples arrive for two seconds, the state becomes `RECONNECTING`. The engine looks for the same serial number every two seconds.

## SDRplay adapter

- Interface: SDRplay API **3.15**, through its public functions (`sdrplay_api_Open`, `LockDeviceApi`, `GetDevices`, `SelectDevice`, `GetDeviceParams`, `Init`, `Update`, `Uninit`, `ReleaseDevice`, `Close`). Source: [API specification 3.15](https://sdrplay.com/wp-content/uploads/2026/04/SDRplay_API_Specification_v3.15.pdf), read on 2026-12-25. The layouts of its structures were compared with the official header, compiled for 64 bits: all sizes and offsets agree, and a test keeps the numbers.
- Another API version is refused, because its structures may differ. `--allow-untested-api` overrides this at the user's own risk.
- The library is loaded only on request, by absolute path: from the folder that the SDRplay installer registers, otherwise from its standard folder.
- The bias-T is switched off at every start and there is no control for it.
- The RSP1B is configured through the RSP1A structures, as the specification says. The RSP1A uses the same path but is not a target.

| Control | Values | Source |
|---|---|---|
| Centre frequency | 1 kHz to 2 GHz | [RSP1B data sheet](https://www.sdrplay.com/wp-content/uploads/2026/06/RSP1B_Datasheet.pdf) |
| Sample rate | 62.5 kS/s to 10 MS/s, below 2 MS/s by decimation in the API | specification |
| Filter | 200, 300, 600, 1536, 5000, 6000, 7000, 8000 kHz, limited by the rate | specification |
| LNA state | 0 to 6, 8 or 9, depending on the frequency | specification, gain tables |
| IF gain reduction | 20 to 59 dB | specification |
| AGC | off, 5, 50, 100 Hz, with a target level | specification |
| Notch filters, frequency correction | AM/FM, DAB, ppm | specification |

## Measurements

| Quantity | Method |
|---|---|
| Level | dBFS. A complex tone with an amplitude of 32768 in the 16-bit samples of the API is 0 dBFS |
| Averaging | exponential over frames, on power |
| Peak | highest bin, corrected with a parabola through three levels in dB; no level correction for the flat-top window |
| Noise floor | from the 25 % quantile of the bins in the inner 80 % of the filter bandwidth, corrected for the distribution after averaging |
| Total and band power | sum of bin powers divided by the noise bandwidth of the window |
| Occupied bandwidth | the range that leaves 0.5 % of the power on each side, after subtracting the noise. Not given when no signal stands clear of the noise |

**No absolute calibration.** The gain of the receiver depends on frequency, gain setting, temperature and the individual device. `System gain` is the number that the API reports. It is not a calibration, and the program shows no dBm.

## Verification

All results are from software with synthetic signals. **No physical RSP1B was available.**

Largest errors in 21 positions of a tone between two bins, at 50 dB above the total noise:

| Window | Frequency, in bins | Level |
|---|---|---|
| Hann | 0.02 | 0.32 dB |
| Blackman-Harris (default) | 0.004 | 0.04 dB |
| Flat top | 0.14 | 0.01 dB |

The tests also cover the transform against its definition, the noise floor (within 0.6 dB, 1 dB with more than half of the band occupied), occupied bandwidth (within 2 % and 1 kHz), and the complete path through the binding: enumeration, failures at each step of the start, changes of every control, lost samples, full buffer, overload, disconnect, reconnect, a killed engine, a window that stands still for three seconds, memory and shutdown.

## Software performance

Measured on 2026-12-25 with `apps/rf/tools/soak.py`, FFT size 4096, overlap 50 %, 25 frames per second. The samples come from the stand-in library, which runs inside the engine process, so its own work is included in the processor load. **USB, the real driver and the owner's computer are not part of these numbers.**

| | Windows Server 2025, 2 MS/s | Windows Server 2025, 10 MS/s | Linux, 10 MS/s |
|---|---|---|---|
| Duration | 10 min | 10 min | 20 min |
| Samples received | 1.20 billion | 5.99 billion | 12.0 billion |
| Lost | 0 | 0 | 0 |
| Left out of the analysis | 0.03 % | 0.004 % | 0 |
| Highest use of the buffer | 1.6 % | 9.1 % | 14.8 % |
| Callback, mean and highest | 23 µs, 8.5 ms | 7 µs, 3.8 ms | 6 µs, 5.4 ms |
| Work per frame, mean and highest 95 % value | 8.3, 12.7 ms | 21.0, 28.1 ms | 13.1, 21.5 ms |
| Latency from the last sample to the finished frame, mean and highest | 11.7, 42.6 ms | 11.0, 33.9 ms | 3.9, 62.2 ms |
| Engine, share of one logical processor | 36 % | 92 % | 62 % |
| Highest engine memory | 56 MB | 66 MB | 72 MB |

The Windows machines are shared virtual machines of GitHub. The Linux machine ran tests and builds at the same time.

What only the hardware can show is in the [checklist](hardware-checklist-he.md). The assumptions behind it:

1. how the API numbers samples when it decimates (the adapter learns the unit from the stream);
2. whether the flags for a changed frequency and gain arrive as documented (otherwise the adapter waits 0.3 s);
3. that the samples of the API use the full 16-bit scale at the overload limit;
4. how the real service behaves when the cable is pulled and connected again;
5. the sustained rate of USB and driver on the owner's computer.
