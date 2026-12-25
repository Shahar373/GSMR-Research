# Protocol decoder (session S7)

An offline decoder for the application data of ETCS, and a laboratory module for GSM-R voice services. It reads octets of telegrams and messages that a fixture declares, and returns every field with its position, value, unit, meaning and clause.

**It is not a receiver.** Nothing here turns a radio signal, a GSM channel or a protected EuroRadio message into the input of the decoder. A decoded message shows that the octets follow [SUBSET-026-V360, 7 and 8]. It does not show that ETCS data was received, that the message is authentic, or that a train would accept it.

## Results in short

| Question | Answer |
|---|---|
| What is decoded? | Balise telegrams, loop messages and radio messages of system versions 2.0 and 2.1: all 37 messages and 64 packet definitions |
| Against what was it checked? | 10,755 messages of the published test sequences. In 10,579 of them every published value was reproduced (203,584 values). The others are explained one by one in the [validation report](validation-report.md) |
| What rests only on fixtures made here? | Some variables of 17 packet definitions, and packet 44 to the trackside |
| Voice | EIRENE numbers, priorities, synthetic call time lines, self-made audio, and full rate speech that is bit exact with the ETSI sequences |
| What is refused? | System versions 1.x, 0.x and 3 or higher, national packets, all transport and security layers |

## Try it

Python 3 is enough for ETCS. The voice page also needs NumPy, and libgsm for the codec.

A published movement authority, from raw octets:

```bash
PYTHONPATH=decoder python3 -m railproto octets "03 08 00 00 00 00 02 00 00 41 e8 21 10 3f f8 41 c2 46 40 32 00 7d 20 a0 06 40 72 80 c7 fc 0a 07" --container RADIO --origin OFFICIAL_VECTOR --source SUBSET-076-6-3
```

All committed official vectors, as a tree in Hebrew or as JSON:

```bash
PYTHONPATH=decoder python3 -m railproto decode decoder/fixtures/subset-076-6-3-excerpt.json --lang he
```

```bash
PYTHONPATH=decoder python3 -m railproto decode decoder/fixtures/lab-etcs.json --json
```

The voice page with playback, waveforms, spectrograms and call time lines:

```bash
PYTHONPATH=decoder python3 -m railproto.voice voice.html
```

An EIRENE number:

```bash
PYTHONPATH=decoder python3 -m railproto.voice number 5000001299
```

Exit codes of the ETCS commands: 0 accepted, 1 rejected, 2 error, 3 not supported.

## Documents

| Document | Content |
|---|---|
| [Hebrew summary](executive-summary-he.md) | For readers in a hurry |
| [ETCS analysis](etcs-analysis.md) | Structure of the data, decisions in the decoder, editions |
| [Voice services](gsmr-voice-services.md) | What the voice module covers and on what evidence |
| [Codec research](codec-research.md) | Full rate speech, libraries, test sequences |
| [Capability matrix](capability-matrix.md) | Status of every definition, generated |
| [Validation report](validation-report.md) | Method, numbers, deviations in the published data |
| [Integration contract for S6](s6-integration-contract.md) | Interfaces and what the desktop application must change |
| [Missing specifications](missing-specifications.md) | What was not available, and what follows from it |
| [ADR-0006](../decisions/ADR-0006-offline-application-decoder.md) | The proposed change of ADR-0002; the owner decides |

## Code

| Path | Content |
|---|---|
| `decoder/railproto/etcs/` | Definitions, values, decoder, coverage |
| `decoder/railproto/` | Result types, fixtures, tree and JSON output, inspector interface, replay records |
| `decoder/railproto/voice/` | Numbers, calls, audio, codec binding, page |
| `decoder/fixtures/` | 189 published vectors (excerpt) and 30 laboratory fixtures |
| `tools/decoder/` | Conversion of the published collection, checks against the specification and the codec sequences, generators |
| `tests/decoder/` | All tests, offline |
