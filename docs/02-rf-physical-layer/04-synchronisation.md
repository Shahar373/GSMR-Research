# 4. Synchronisation

## What has to be synchronised

| Step | Signal | Result |
|---|---|---|
| 1. Frequency | FCCH tone at +67.7 kHz | Corrects the local oscillator |
| 2. Time and frame | SCH burst | Slot timing, frame number, cell colour code |
| 3. Distance | Access burst measured by the BTS | Timing advance |
| 4. Tracking | Training sequence of every burst | Small corrections |

The SCH carries a reduced frame number in the parts T1, T2 and T3', from which T3 = 10 T3' + 1 follows. The full number is [TS-100912, 4]

$$FN = 51\,\big((T3 - T2) \bmod 26\big) + T3 + 51\cdot 26\cdot T1$$

which works because 26 and 51 share no factor and $51 \equiv -1 \pmod{26}$.

## Frequency accuracy

| Item | Limit | At 925 MHz |
|---|---|---|
| BTS | 0.05 ppm (0.1 ppm for pico) [TS-100912, 5.1] | 46 Hz |
| MS relative to the received BTS signal | 0.1 ppm [TS-100912, 6.1] | 92.5 Hz |
| Doppler at 500 km/h | 0.463 ppm | 428.5 Hz |

A fast train's Doppler shift is almost five times the oscillator tolerance. Two effects follow. `DERIVED`

- The mobile locks to a carrier that is already shifted by 0.463 ppm and transmits accordingly; the uplink path adds the same shift again. At 880 MHz the BTS sees up to $2 \times 407 \approx 815$ Hz at 500 km/h.
- When the train passes a mast, the line-of-sight shift jumps from $+f_d$ to $-f_d$. At handover the old and the new cell can differ by $2f_d \approx 857$ Hz too.

The model:

$$f_{rx} = f_0\,(1 + \epsilon_{BTS} - \epsilon_{MS}) + \frac{v}{c} f_0 \cos\theta(t)$$

## Timing advance

The mobile transmits 468.75 − TA symbols after the received frame start [TS-100912, 5.8]. One step corresponds to

$$\Delta d = \frac{c\,T_s}{2} = 553.5\ \text{m}, \qquad d_{max} = 63 \times 553.5\ \text{m} = 34.9\ \text{km}$$

Speed changes it slowly: at 500 km/h one step passes every **3.98 s**, while the SACCH can update TA every 0.48 s. The standard requires the control loop to work up to 500 km/h, with an assessment error below 1/2 symbol plus 1/4 symbol for motion [TS-100912, 5.6.3].

So **timing advance is not a limit for railways**, and cell radius is set by field strength and capacity instead. `DERIVED`

## Error budget over one burst

A residual frequency error $\Delta f$ rotates the phase during a slot by $360°\,\Delta f\,T_{slot}$:

| Error | Rotation in one slot |
|---|---|
| 92.5 Hz (MS tolerance) | 19° |
| 428.5 Hz (500 km/h) | 89° |

19° hardly matters to a receiver. 89° does, so a receiver for high-speed lines must estimate and track the frequency offset. The standard does not say how. `DERIVED`

## Time accuracy between cells

Handover types depend on what the mobile knows about the new cell's timing: **synchronised**, **pseudo-synchronised**, **pre-synchronised** or **non-synchronised** [TS-100912]. A non-synchronised handover must first measure the distance with access bursts, which costs time. EIRENE notes about 150 ms for a synchronised handover [EIRENE-SRS, 3.3.5].
