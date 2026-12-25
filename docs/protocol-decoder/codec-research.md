# Speech codecs

## What GSM-R uses

| Codec | Evidence here | In the module |
|---|---|---|
| Full rate, 13 kbit/s | [TS-100961, 1.7 (Table 1.1)] | Works through libgsm |
| Half rate | Named in Phase 1 as possible for group calls | Not supported |
| Enhanced full rate | Not reviewed | Not supported |
| AMR | Not suitable for group and broadcast calls [EIRENE-SRS, 2.3.2] | Not supported |

Which codecs existing railway networks use was not investigated.

## Full rate in short

A frame covers 20 ms: 160 samples in, 260 bits out. The bits are 76 parameters: 8 for the filter of the whole frame, and 17 for each of four sub-frames (lag and gain of the long-term prediction, grid position, block amplitude, 13 pulses).

The octet format of the module is the one of libgsm: four signature bits and the 260 bits in the order of Table 1.1, 33 octets. On the air GSM uses another order with classes of protection. The module has no part for that.

## The tested library

| Item | Value |
|---|---|
| Library | libgsm by Jutta Degener and Carsten Bormann, Technische Universität Berlin |
| Upstream version | 1.0.22; the shared library itself is named `libgsm.so.1.0.19` |
| Package | Ubuntu `libgsm1` 1.0.22-1build1, amd64 |
| SHA-256 of the file | `c2cba796fbc32dc5aa8c26a41819a51cb5f446eb441420751500dc68f9d9a87c` |
| Connection | `ctypes`, functions `gsm_create`, `gsm_destroy`, `gsm_encode`, `gsm_decode` |

Results hold for this build. Another build, for example for Windows, has to pass the same sequences before anything is claimed about it.

## Homing

*Homing* puts a codec into a defined state, so that tests can start from there. It is optional in the standard, and libgsm does not have it. The class `FullRate(homing=True)` adds it around the library [TS-100961, 4.2-4.4 and 6 (test sequences)]:

| Direction | Trigger | Effect |
|---|---|---|
| Encoder | A frame of 160 samples of value 8, compared without the lowest three bits | The frame is encoded normally, then the state is reset |
| Decoder, not in the home state | All 76 parameters equal the homing frame | The frame is decoded normally, then the state is reset |
| Decoder, already in the home state | The filter parameters and the first sub-frame equal the homing frame | The output is forced to 160 samples of value 8, and the state is reset |

Reset means a new state object of the library. With `homing=False`, the default, the library behaves unchanged; then homing frames are ordinary speech and the sequences with homing differ in some frames.

## Official test sequences

ETSI publishes them in the archive of TS 100 961. `tools/decoder/codec_vectors.py` reads the archive and compares every frame bit by bit. Input, parameters and output are given separately, so encoder and decoder are tested alone.

| Sequences | Decoder, equal frames | Encoder, equal frames |
|---|---:|---:|
| Linear samples: SEQ01 to SEQ05, SEQ01H to SEQ06H, HOMING01 | 5,680 of 5,680 | 5,453 of 5,453 |
| A-law samples, the same set | 5,680 of 5,680 | 5,453 of 5,453 |
| µ-law samples, the same set | 5,680 of 5,680 | 5,453 of 5,453 |

| Sequences for finding the frame position | Result |
|---|---|
| SEQSYNC with SYNC000 to SYNC159, in all three sample formats | 150 of 160 equal. SYNC150 to SYNC159 in the archive are copies of SYNC050 to SYNC059, although the standard says that all 160 differ (DISC-58) |
| BITSYNC | Only the first of 13 bit positions gives the homing frame, as intended. The archive has no expected output for it |

- In sequences with homing the first frame is left out, because the state before it is not defined.
- Every sequence of the archive has been used. The A-law and µ-law sets are packed as self-extracting DOS programs. They were read as ZIP data and not run.
- The conversion between linear and companded samples (G.711) is part of the test tool only.

The archive is not in the repository, because its licence for redistribution was not established. Its digest is in the catalogue. The repository test uses the one frame that the text of the standard prints as Tables 4.1 a and b. It is skipped where libgsm is missing.

## FFmpeg

FFmpeg 6.1.1-3ubuntu5 has a decoder of its own for full rate, named `gsm`. It has no homing. Equal frames against the same linear sequences:

| Sequence | Equal | Sequence with homing | Equal |
|---|---:|---|---:|
| SEQ01 | 101 of 584 | SEQ01H | 96 of 585 |
| SEQ02 | 945 of 947 | SEQ02H | 940 of 948 |
| SEQ03 | 673 of 673 | SEQ03H | 672 of 674 |
| SEQ04 | 226 of 520 | SEQ04H | 225 of 521 |
| SEQ05 | 0 of 64 | SEQ05H | 0 of 65 |
| | | HOMING01 | 38 of 99 |

Together 3,916 of 5,680. The sequences without homing differ too, so the missing homing is not the only cause. The cause was not investigated, and how large the differences are was not measured. FFmpeg may be fine for listening. It is not a reference.

## Not supported

- Half rate, enhanced full rate, AMR.
- Replacement of lost frames, voice activity detection, comfort noise and discontinuous transmission.
- The order of bits on the radio channel and the frame formats between network elements.
- The packing with two frames in 65 octets that some Windows programs use.
- A-law and µ-law as input or output of the module.

The codec is never guessed. A fixture must state it, and `identify` then looks for contradictions such as a wrong signature or length.

## Distribution for Windows

This is a reading of the licence texts, not legal advice.

| Component | Licence text says | For a Windows installer |
|---|---|---|
| libgsm | "Any use of this software is permitted provided that this notice is not removed". No warranty. The authors ask to be told about uses, "as a matter of courtesy" | Ship the unmodified `COPYRIGHT` file with the library and list it among the third-party notices. The text does not mention copying or changing in separate words; if that matters, ask a lawyer or the authors |
| FFmpeg | Depends on the build: LGPL or GPL | Not shipped, so no duty |
| ETSI sequences | Not established | Do not ship them. A user can download the archive and run the tool |

Patents on the 1990 codec were not researched. The project offers no Windows build of the library and none was tested. Steps for S6, if it wants the codec: build version 1.0.22 from the source at `quut.com/gsm` as `gsm.dll`, run `codec_vectors.py` on Windows, ship the notice. Without the library the module reports `CodecUnavailable`, and everything except the codec works.

## Libraries compared

| Library | Assessment |
|---|---|
| libgsm | Chosen. Small, permissive licence, bit exact, in the common Linux distributions |
| FFmpeg | Not chosen: large, and not bit exact here |
| Python `audioop` | No full rate codec, and removed from Python 3.13 |
| Own implementation | Not needed. TS 100 961 and the sequences would allow one if libgsm cannot be shipped |

## Audio used in the laboratory

Only official sequences, sound generated by `lab_speech`, and files that the owner supplies.
