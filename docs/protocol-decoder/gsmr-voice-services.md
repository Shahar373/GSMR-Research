# Voice services of GSM-R in the laboratory module

The services themselves are described in [Voice services](../01-architecture/03-voice-services.md). This page says what the module `railproto.voice` does with them. All calls are synthetic, all sound is generated or supplied by the owner, and nothing reconstructs a real conversation.

## Services

| Service | Who talks | In the module |
|---|---|---|
| Point-to-point | Both at the same time | State ACTIVE |
| Group call, VGCS | One at a time; the talker changes | States TALKING and LISTENING, one talker enforced for the parties of a scenario |
| Broadcast, VBS | Only the originator | A listener can never become the talker |
| Multi-party | All | Treated like point-to-point |

The states are a display model of this project. The protocol states of GSM 04.08, 04.68 and 04.69 were not reviewed here, and no signalling message is parsed. One simplification: in a real network a dispatcher in a group call can have a separate line into the bridge and talk at the same time as a mobile. The scenarios do not show this.

## Numbers

A national EIRENE number is a call type, then the identity of a train, engine, coach, team, controller or group area, then a function code or group ID [EIRENE-SRS, 9 (tables)]. The International Code of three digits goes in front of it.

| Example | Meaning |
|---|---|
| `2 12345 01` | Leading driver of train 12345 |
| `50 00001 299` | Emergency call to trains in area 00001 |
| `1200` | Primary controller responsible for the present location |

`parse` returns each part with its position, meaning and clause. Reserved codes are named as reserved and are not errors, since a later edition or a national plan may assign them. The digits alone do not show whether an International Code is present, so the caller has to say it.

**Functional addressing** maps such a number to the subscriber who registered it; the module interprets the number and does not simulate the register. **Location dependent addressing** needs at least the serving cell and a short code [EIRENE-SRS, 11.7]; `route` shows this with an invented table.

**Presentation of functional numbers** uses the user-user information element during call set-up [EIRENE-SRS, 11.5]. `voice.uuie` reads it as [TS-102610, 4 and 5] defines it: a list of tags, each with a length and content.

| Tag | Content | In the module |
|---|---|---|
| 5 | Functional number, two digits per octet, F fills an odd number | Read and written |
| 2, 3, 4 | Confirmation of a high priority call, with sectors for eREC | Read. Tag 2 has another layout if the network sends it, so the sender is an input |
| 9 | Functional number with text | Read; the text is shown if it uses plain characters |
| 11, 12 | Alarm of the driver safety device; alert of a controller | Read |
| 6, 7, 8, 10 | Location for addressing; plain text | Length only, content shown as undefined |

The compressed number of the initiator of an emergency call (five octets) is expanded to twelve digits as in clause 6. The two assumptions of phase 1 about lengths and the filler are confirmed by the text of 5.1. The MORANE document H 22 T 0001 was still not available, see [missing specifications](missing-specifications.md).

## Priorities

[EIRENE-SRS, 10] defines five levels. A call may pre-empt calls of lower priority only.

| Level | Use | Answered automatically |
|---|---|---|
| 0 | Railway emergency | Yes |
| 1 | Control-command, safety | Not applicable |
| 2 | Public emergency, high priority group calls | Yes |
| 3 | Railway operation | Yes in cab radios, elsewhere optional |
| 4 | Railway information and everything else | No |

The scenario check uses this rule: a party that enters a second call must have left the first one, and the message says whether pre-emption would have allowed it.

## Scenarios

| Name | Shows |
|---|---|
| `emergency` | A driver talks to a controller; an emergency call pre-empts the call, the controller takes over the talking, and the cab radio sends the confirmation to 1612 |
| `shunting` | Three members with changing talkers |
| `broadcast` | An announcement in two trains |

Times in the scenarios are chosen for display. They are not set-up time requirements or measurements.

## Audio

`lab_speech` makes a sound with vowels, a hiss and pauses. It contains no words and imitates no person. `--wav` accepts a file of the owner (mono, 16 bits, 8 kHz). The page shows both versions, before and after the codec, with playback, waveform, spectrogram and levels.

| Measurement | Checked with | Not claimed |
|---|---|---|
| RMS and peak level | A tone of known amplitude | Loudness as heard |
| Spectrogram | The same tone: right frequency, right level | |
| Segmental SNR | A signal with an error of exactly −20 dB | Listening quality; PESQ and POLQA are not implemented |

For the built-in sound the full rate codec gives a segmental SNR of 14.5 dB. This is a property of this artificial sound and says nothing about speech in a network.
