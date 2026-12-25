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

## Test sequences

ETSI publishes them in the archive of TS 100 961. Input, parameters and output are given separately, so encoder and decoder can be tested alone. `tools/decoder/codec_vectors.py` reads the archive and compares frame by frame, bit by bit.

| Implementation | Decoder, equal frames | Encoder, equal frames |
|---|---|---|
| libgsm (Ubuntu package 1.0.22) with the homing function of this module | 5,680 of 5,680 | 5,453 of 5,453 |
| FFmpeg 6.1.1, own decoder `gsm` | 3,916 of 5,680 | No encoder of its own tested |

- The numbers cover all sequences named SEQ and HOMING. The sequences for finding the frame position and those with A-law and µ-law were not run.
- In the sequences with homing frames the first frame is left out, because the state before it is not defined.
- libgsm has no homing function. Without it five sequences and the test sequence HOMING01 fail in some frames. The function is optional in the standard; it was added here in a few lines from [TS-100961, 4.2-4.4 and 6 (test sequences)].
- FFmpeg differs in many frames. For listening this may not matter. It is not bit exact and is therefore not used as a reference.

The archive is not in the repository, because its licence for redistribution was not established. The digest is in the catalogue. What the repository test does contain is the one frame that the text of the standard prints as Tables 4.1 a and b: 160 samples of value 8 must give exactly these 76 parameters. The test runs if libgsm is installed.

## Libraries

| Library | Assessment |
|---|---|
| libgsm | Chosen. Small, permissive licence, bit exact, in the common Linux distributions. On Windows the library must be supplied separately |
| FFmpeg | Not chosen: large, and not bit exact here |
| Python `audioop` | No full rate codec, and removed from Python 3.13 |
| Own implementation | Not needed. TS 100 961 and the sequences would allow one if libgsm cannot be shipped |

The codec is never guessed. A fixture must state it, and `identify` then looks for contradictions such as a wrong signature or a wrong length.
