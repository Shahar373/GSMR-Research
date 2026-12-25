# Visual identification

## Status: PENDING

No video, frame or photograph was supplied to this session. No visual comparison with the Israeli panel was made. This page provides the method and the reference features. Data: [visual-evidence.csv](../../research/funkwerk/visual-evidence.csv).

## Current conclusions

| Hypothesis from the owner | Conclusion | Confidence | Reason |
|---|---|---|---|
| The panel is an MMIC | `POSSIBLE_MATCH` | Low | Owner statement only (FW-V005); the MMIS is almost identical |
| The panel belongs to a MESA family | `POSSIBLE_MATCH` | Low | Follows from the first; supported slightly by Funkwerk's country listing (FW-E001) |
| The system is MESA 26 | `INSUFFICIENT_EVIDENCE` | Low | The MMIC is documented for MESA 23 as well (FW-E005) |
| The radio unit model | `INSUFFICIENT_EVIDENCE` | None | The unit is not visible on the desk |
| The installed configuration | `INSUFFICIENT_EVIDENCE` | None | No document found |
| GSM-R capability | Plausible | Medium | GSM-R exists at ISR (ISR-E036), but ISR cabs also had VHF and PTT radios (ISR-E055) |

The owner's earlier rating, "relatively high confidence" for the MMIC, could not be reproduced. It is lowered until an image is available.

## Reference features from official photographs

| Feature | MMIC (FW-V001) | MMIS (FW-V002) | MMIT (FW-V003) | MMIL (FW-V004) |
|---|---|---|---|---|
| Red key | Octagonal, top left | Octagonal, top left | Round, in a light surround | Round, in a light surround |
| Function keys | Four square keys in a column | Four square keys in a column | Round keys in a zig-zag | Round keys in a zig-zag |
| Numbered softkeys on the frame | 11-14 at left, 1-0 below | 11-14 at left, 1-0 below | None | None |
| **Keys at top right** | **M and R side by side** | **R only** | None | None |
| **Printed text** | **"MMIC" top right, Funkwerk logo bottom right** | **"gsm-R mmi" bottom left** | "MMIT", logo | Logo |
| Display | Taller, about 5:3 | Wide and flat | Touch | Tall 10" touch |

## Decision steps

```mermaid
flowchart TD
    A["Clear, near-frontal image"] --> B{"Numbered softkeys<br/>on the frame?"}
    B -- no --> C["Not MMIC or MMIS.<br/>Check MMIT, MMIL, MMIIB, other makers, ETCS display"]
    B -- yes --> D{"M key beside R?"}
    D -- yes --> E{"'MMIC' label readable?"}
    D -- no --> F["MMIS more likely.<br/>MMIC hypothesis contradicted"]
    E -- yes --> G["Panel: CONFIRMED_MODEL (MMIC)<br/>Family: still MESA 23 or 26"]
    E -- no --> H["Panel: PROBABLE_MODEL (MMIC)"]
```

Even the best result identifies the **panel**. It does not identify the radio unit, the family or the active functions. MMIC-1 and MMIC-3 cannot be told apart, because Funkwerk publishes no difference.

## Alternative explanations to rule out

1. MMIS of MESA 23.
2. A cab radio from another maker, such as Siemens or Leonardo (FW-E022).
3. The ETCS display or another driver display.
4. A VHF or push-to-talk radio panel (ISR-E055).
5. A customer-specific front with different labels.

## What the owner should supply

- One or two still frames, as frontal and sharp as possible, showing the whole panel.
- Crop or blur everything on the screen: train numbers, names, identifiers and messages. They are not needed.
- Blur people and any serial numbers.
- Vehicle type, if it is already public knowledge. No location is needed.

Do not commit the images to this public repository. Do not enter a cab or touch equipment to obtain them.

## Official photographs

- [MMIC](https://funkwerk.com/wp-content/uploads/2025/11/header-MMIC-2560px-1.jpg)
- [MMIT](https://funkwerk.com/wp-content/uploads/2025/11/header-MMIT-2560px-1.jpg)
- [MMIL](https://funkwerk.com/wp-content/uploads/2025/11/header-MMIIL-2560px-1.jpg)
- [MMIS data sheet with photograph](https://funkwerk.com/wp-content/uploads/2025/11/funkwerk-datenblatt-MMIS-EN-1.pdf)

These images are Funkwerk's. They are linked, not copied.
