# Visual identification guide

For a photograph supplied by the project owner. It covers two devices: the panel (upper) and a second radio (lower).

## State on 25 December 2026

The owner reports a photograph from an ISR vehicle that shows two separate radio control devices. **Only the text of the message arrived, not the image.** No key was counted, no shape was measured, and no match is claimed (FW-V007).

| Device | Status before | Status now | Confidence | Reason |
|---|---|---|---|---|
| Upper: MMIC family | `POSSIBLE_MATCH` | `POSSIBLE_MATCH` | Low | The image was not examined. New documents show that the MMIC-1 is a TRAXX spare part, which makes the idea more plausible but does not identify this panel. |
| Upper: MMIC-1 rather than MMIC-3 | not rated | `INSUFFICIENT_EVIDENCE` | Low | Not separable by eye |
| Upper: MMIS | alternative | `POSSIBLE_MATCH` | Low | Not excluded until the upper right keys are seen |
| Radio behind the panel: MESA 26 | `INSUFFICIENT_EVIDENCE` | `INSUFFICIENT_EVIDENCE` | Low | A panel does not prove the central unit |
| Lower device: make and model | not rated | `UNKNOWN` | Low | The image was not examined |

## Upper device: decision tree

```mermaid
flowchart TD
    A["Sharp image of the whole front"] --> B{"14 numbered keys on the frame?<br/>4 beside and 10 below the display"}
    B -- no --> B1{"Touch display with<br/>round keys at the left?"}
    B1 -- yes --> B2["MMIT or MMIL<br/>MMIC contradicted"]
    B1 -- no --> B3["Another maker, an ETCS display<br/>or another device"]
    B -- yes --> C{"Keys at the upper right?"}
    C -- "R only" --> D["MMIS: PROBABLE<br/>MMIC contradicted"]
    C -- "M and R side by side" --> E{"MMIC printed at<br/>the upper right?"}
    C -- "not visible" --> F["MMIC or MMIS<br/>POSSIBLE_MATCH for both"]
    E -- yes --> G["MMIC family: CONFIRMED"]
    E -- no --> H["MMIC family: PROBABLE"]
    G --> I{"Vehicle type known?"}
    H --> I
    I -- "TRAXX" --> J["MMIC-1: PROBABLE<br/>CR26 / MESA 26: PROBABLE<br/>from the parts list, not from the image"]
    I -- "other or unknown" --> K["MMIC-1 or MMIC-3: INSUFFICIENT_EVIDENCE<br/>MESA 26: INSUFFICIENT_EVIDENCE"]
```

No branch leads from the image alone to a radio family, a central unit, a network connection or a service.

## Upper device: checklist

| Check | MMIC reference | MMIS reference |
|---|---|---|
| Two keys side by side at the upper right | M left, R right | One key, R |
| Four function keys at the left | One column, short tick beside each | One column, no ticks |
| Four keys beside the display | 11, 12, 13, 14 from the top | Same |
| Ten keys below the display | 1 to 9, then 0 | Same |
| Three keys at the right | Up, down, E | Same |
| Emergency key | Octagon in a notch of the key field | Same |
| Round element | Above the M key, right of the display | Not visible there |
| Logo | Wordmark and curved lines, lower right | "gsm-R mmi" lettering, lower left |
| Screws | Two at the left edge, two at the right edge | Same |
| Front proportion | 296 : 116 = 2.55 | Same |
| Total keys | 24 | 23 |

A proportion can be measured only in a nearly frontal image, or after correcting the perspective. MMIT is 2.14 (296 : 138), MMIL 1.47 and MMIIB 1.52.

## Upper device: competing hypotheses

| Hypothesis | For | Against | What decides |
|---|---|---|---|
| MMIC-1 | TRAXX parts list (ISR-E065) (FW-E023) | Vehicle type unknown | Upper right keys, name, vehicle type |
| MMIC-3 | Same front | Not in the ISR list | Nothing visible; documents only |
| MMIS | Nearly the same front | Not in the ISR list | Upper right keys |
| Panel of another maker | Same European key symbols are allowed | Exact Funkwerk layout would be a coincidence | Logo, layout |
| ETCS display | Also on the desk | Not compared with a reference image in this study | Layout |

## Lower device: candidates

The list is open. It contains products whose official photograph or guide was read. Order is not a ranking. Data: [mobile-radio-candidates.csv](../../research/funkwerk/mobile-radio-candidates.csv).

| Candidate | Display | Knob | Keys on the front | Telling detail | Evidence |
|---|---|---|---|---|---|
| Motorola GM340 | None | Yes | 6 oval: P1, P2, 1-4 | Small lamps above the keys | OT-V001 |
| Motorola GM360 | One line, green | Yes | 10 oval in two rows | Name under the display | OT-V002 |
| Motorola GM380 | Four lines, green | Yes | 10 oval and a 15-key pad | Keypad at the right | OT-V003 |
| MOTOTRBO DM4000e, colour model | Colour | Yes | P1-P4 in a row, up/OK/down column | Rectangular case, round power key | OT-V004 |
| Motorola TLK 150 | Two lines | **No** | Vol and CH rockers, row below | Orange key, name under the power key | OT-V005 |
| Motorola MTM5400 | Large, colour | Yes | Round navigation key, 12-key pad | Orange key at the left | OT-V006 |
| Hytera MD785 | Colour | Yes | 4 below, round navigation key | "Hytera" at the upper right | OT-V007 |
| Tait TM8200 | Graphic | Volume control | 4 function, 2 scroll, 2 selection | Photograph not compared | OT-E001 |

Not covered yet: Kenwood, Icom, Sepura, Teltronic, and older Motorola models.

```mermaid
flowchart TD
    A["Front of the lower radio"] --> B{"Maker's name readable?"}
    B -- yes --> C["Compare only with that maker"]
    B -- no --> D["Keep all makers open"]
    C --> E{"Rotary knob?"}
    D --> E
    E -- no --> F["Vol and CH rockers: TLK 150 type"]
    E -- yes --> G{"Keys oval, housing rounded?"}
    G -- yes --> H["GM300 series type:<br/>no display 340, one line 360, keypad 380"]
    G -- no --> I{"Keypad on the front?"}
    I -- yes --> J["TETRA type such as MTM5400,<br/>or another keypad model"]
    I -- no --> K["DMR type: DM4000, MD785,<br/>or another maker"]
```

### What public documents say about other radios in ISR cabs

- In 2018 ISR's own VHF network used Motorola equipment (ISR-E003).
- Around January 2020 each locomotive had VHF for talking to control and a second system for talking to guards (ISR-E055).
- The second system moved from MIRS to push-to-talk over cellular (ISR-E056). Motorola was contracted for up to 3,000 devices in 2019 (ISR-E053). The report names no model.
- The locomotive tender of 2014 asked for VHF, with provision for GSM-R (ISR-E070).

These facts make a second radio in the cab unsurprising. They do not identify the device in the photograph, and none of them names a cab model.

## What an image can and cannot show

| Can be seen | Cannot be seen |
|---|---|
| Layout, shape, name on the front | Which central unit is behind the panel |
| That two devices exist | Whether they are connected to each other |
| Perhaps the maker | Protocol, network, frequency band |
| | Whether a function is enabled or used |

A Motorola logo would not prove VHF. The same maker sells analogue, DMR, TETRA and cellular radios with similar cases.

## What the owner is asked to provide

1. The photograph itself, attached again.
2. For the upper panel: the **upper right corner** with the M and R keys, the **lower left** and **lower right** corners, and the whole front as frontal as possible.
3. For the lower radio: the whole front, the maker's name, the text near the display or power key, the knob and the row of keys.
4. The vehicle type in words: TRAXX, driving trailer, Siemens trainset or diesel.
5. Roughly when the picture was taken (year).

Before sending: cover everything shown on screens, people, serial numbers and vehicle numbers. Use existing pictures only. Do not enter a cab, touch equipment or remove a panel for this. The image will not be committed to the repository; only a text description will.
