# Voice cab radio and ETCS data-only radio

## The rule that settles most confusion

EIRENE says: "There shall be no MMI on the ETCS data only radio. (M)" (STD-E003). A radio panel with keys, a handset and a loudspeaker therefore belongs to a **voice** radio. An ETCS data radio has no driver panel.

This does not turn every screen into a voice panel. The ETCS driver display is a separate device, and in some trains the radio is operated through a second ETCS display (FW-E021).

```mermaid
flowchart TB
    N(("GSM-R network"))
    N --- V["Voice cab radio<br/>MESA 26: CR26x + panel"]
    N --- D["ETCS data-only radio<br/>RIU-ETCS 5E with EDOR 5E"]
    V --- DR["Driver<br/>panel, handset, loudspeaker"]
    D --- EV["ETCS computer<br/>no radio panel"]
```

## Comparison

| | Voice cab radio | ETCS data-only radio |
|---|---|---|
| EIRENE chapter | FRS 5 | FRS 16 |
| User | Driver | ETCS computer |
| Panel | Yes (STD-E002) | Not allowed (STD-E003) |
| Typical service | Calls, group calls, emergency call, text | Data connection for train control |
| Functional addressing, group calls | Yes | Limited function set only |
| Redundancy | One radio is common; more are possible | At least two terminations (STD-E004) |
| Funkwerk product | CR26, CR26S, CR26P, MTRS1 | EDOR 5E in RIU-ETCS 5E |
| Radio module | MT5E | MT5E |

Funkwerk states that Level 2 trains need at least two data radio subsystems "independent of the GSM-R voice communication system" (FW-E014).

The same MT5E module serves both kinds of equipment (FW-E015). The module does not decide the function; the unit around it does.

## For readers from DMR or P25

Think of two separate subscriber units on one network. One is a mobile with a control head. The other is a modem that talks only to a computer. They share the air interface, but not the user, the software or the approval process.

## Israel

- Data use of GSM-R for ERTMS is confirmed (ISR-E042).
- Use of GSM-R for voice was planned, with VHF as backup (ISR-E017).
- Voice: a Funkwerk panel, CR26 and handset are listed as TRAXX spare parts (ISR-E065) (ISR-E066) (ISR-E067). Whether they are used for voice over GSM-R is unknown.
- ETCS data: the make of the radio is not established (ISR-E054).
- The GSM-R module in the TRAXX spare-parts tender could belong to either kind (ISR-E028).
