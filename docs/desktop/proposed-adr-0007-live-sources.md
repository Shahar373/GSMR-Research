# Proposed ADR-0008: live sources in the desktop application

**Status:** proposed, 2026-12-25. Not in force. [ADR-0002](../decisions/ADR-0002-synthetic-only.md) and the rules in `CLAUDE.md` apply until the owner accepts this record. After acceptance it moves to `docs/decisions/`.

The number was free on all branches of the repository on 2026-12-25. Numbers 0005 and 0006 are used on the branches of sessions S2 and S7.

## Context

The owner asked for one application with four modes: LIVE RF, LAB LIVE, REPLAY and SIMULATION. LIVE RF means general spectrum, waterfall and signal quality from radio hardware. LAB LIVE means messages that a laboratory generates.

## Review of the existing decisions

| Record | State | Effect on the four modes |
|---|---|---|
| ADR-0001, documentation first | accepted | None. The application still shows verified statements apart from fiction. |
| ADR-0002, synthetic only | accepted | Point 4 excludes any interface to SDR hardware, so **LIVE RF conflicts**. Point 1 limits tools to input they generate themselves or published vectors, so **LAB LIVE needs a clarification**. Points 2, 3 and 5 are not touched. |
| ADR-0003, release baseline | accepted | None |
| ADR-0004, Python and NumPy | accepted | None. A driver would be an optional dependency of the application only. |
| ADR-0005, optional scientific packages (S2 branch) | see that branch | None |
| ADR-0006, offline application decoder (S7 branch) | proposed | Defines `LAB_GENERATED` for offline fixtures. Part A uses the same word in the same sense. |

`CLAUDE.md` also excludes "a live SDR interface" and external radio hardware in the current phase. Part B needs a change there as well.

## Part A: laboratory feeds

1. A tool may read messages that another laboratory program writes at that moment, if the feed declares origin `LAB_GENERATED`, producer, session and authorisation.
2. Only formats with a registered parser are accepted. At present this is the fictional DEMO-TLV, which cannot represent a real message.
3. A parser for a real application format, such as the ETCS decoder of S7, can be registered only after ADR-0006 is accepted, and keeps the limits of that record.
4. No network input, no capture files, no origin for recorded traffic.

**In the code now:** points 1, 2 and 4. The owner asked for this mode, and the accepted content is fictional demo frames only.

## Part B: spectrum measurements

1. The application may contain drivers for general receive-only devices. A driver returns power spectra and nothing else. Samples do not leave the driver.
2. No demodulation, synchronisation, burst detection, decoding or identification of a network, for any signal.
3. No storage. Neither samples nor spectra are written to disk, and the export does not contain them.
4. No transmission. A device that can transmit is opened for reception only.
5. Tuning is limited to a list of ranges in the repository. The UIC band and the bands of public mobile networks are not on it. A change of the list needs the owner's review.
6. No documents or presets that help to receive a real network.
7. Measurements never appear as events, and no event is derived from them.

**In the code now:** the interface, the mode and the display, tested with a fake device. There is **no driver**: the list of devices is empty, and a test fails if one is added. LIVE RF therefore says that it is not available and stays empty.

## Alternatives

- *Driver now.* This would override ADR-0002, which reserves the change for the owner's separate review.
- *No LIVE RF mode at all.* Later the mode would have to be added to an application that was not designed for it, with a risk of mixing measurements and simulation.
- *Show simulated spectra in LIVE RF until a driver exists.* Rejected: it would present simulation as measurement.

## What the owner has to decide

1. Accept Part A as written?
2. Accept Part B, reject it, or accept it with other limits? If accepted: which device family, and which ranges on the list?

Not examined: the law on radio reception in any country, driver licences, and the accuracy of any device. These come before a driver is written.
