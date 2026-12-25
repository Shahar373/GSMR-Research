# Layer 2: the data link

Layer 2 moves frames between two directly connected entities. It does not know what a call is. "Layer 2" is also not one protocol
in GSM (PDA-L2-014):

| Protocol | Carries | End points | Repeats lost frames? |
|---|---|---|---|
| LAPDm | Layer 3 signalling and SMS | Mobile and base station | Yes, in acknowledged mode |
| RLP | Non-transparent circuit data (PDA-L2-012) | Mobile and interworking function | Yes |
| RLC/MAC | Packet blocks, shared medium (PDA-L2-013) | Mobile and BSS | Yes, in acknowledged mode |
| LLC | Packet frames (PDA-L2-011) | Mobile and SGSN | Yes, in acknowledged mode |

Transparent circuit data uses none of them: errors reach the application. That is why EuroRadio brings its own link and transport
protocols (PDA-ETC-004).

## LAPDm and its relatives

LAPDm follows the principles and terminology of the ISDN and HDLC family (PDA-L2-001). The "m" stands for mobile.

| Property | HDLC / LAPD | LAPDm | Reason |
|---|---|---|---|
| Frame boundaries | Flag pattern | Given by the physical layer (PDA-L2-006) | The radio block is already a fixed container |
| Error detection | Frame check sequence | Left to channel coding | Radio coding already detects errors, and octets are scarce |
| Frame length | Variable | Fixed container, a length indicator and fill bits | Same reason |
| Random access | Not needed | Contention resolution at link set-up (PDA-L2-008) | Two mobiles may choose the same access burst |
| Window | Several frames possible | A parameter k, range 1 to 7 (PDA-L2-009) | Signalling is dialogue, so k is 1 for the standard SAPIs |

The "Reason" column is explanation and not part of the standard.

## Service access points

One physical connection can hold several logical data links, told apart by the service access point identifier (SAPI).

| SAPI | Use | Priority |
|---|---|---|
| 0 | RR, MM and CM signalling | Highest on SDCCH (PDA-L2-018) |
| 3 | SMS, established in acknowledged mode when needed (PDA-L2-010) | Lower |

The separation keeps a long text message from blocking a call control message. A SAPI says *which data link*; the protocol
discriminator in layer 3 says *which protocol*. They are often confused.

## Two modes

| | Unacknowledged | Acknowledged (multiple frame) |
|---|---|---|
| Frames | UI | SABM, UA, I, RR, RNR, REJ, DISC, DM |
| Sequence numbers | No | Yes |
| Error recovery | None (PDA-L2-004) | Repetition, then a report upwards |
| Segmentation | Not offered (PDA-L2-003) | Yes, marked by the M bit (PDA-L2-007) |
| Used on | BCCH, PCH, AGCH only this mode (PDA-L2-015); also DCCH | SDCCH, SACCH, FACCH |

The random access channel uses neither, because it does not use LAPDm at all (PDA-L2-002).

## Error handling

LAPDm corrects what it can and reports the rest to layer 3 (PDA-L2-005). Recovering is then layer 3's job (PDA-L2-016). For
example, after the permitted number of unanswered set-up attempts, layer 3 receives a release indication (PDA-L2-017).

The design principle is that each layer repairs only its own faults and never hides a failure. The fictional link in the
[laboratory](10-protocol-lab-methodology.md) shows the same principle with its own invented rules.

## State machine architecture

Conceptual view of an acknowledged link, simplified from the specification's own states:

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Establishing: layer 3 asks, SABM sent
    Establishing --> Established: UA received
    Establishing --> Idle: attempts exhausted, report upwards
    Established --> Established: I frame sent and acknowledged
    Established --> Recovery: acknowledgement timer expires
    Recovery --> Established: peer answers
    Recovery --> Idle: attempts exhausted, report upwards
    Established --> Releasing: layer 3 asks, DISC sent
    Releasing --> Idle: UA or DM, or attempts exhausted
```

### Fictional exchange

The names and content are invented. A layer 3 message "PLEASE OPEN THE EAST GATE" is longer than one frame.

```mermaid
sequenceDiagram
    participant M as Mobile "Bluebell"
    participant B as Base station "Meadow"
    M->>B: SABM (link set-up)
    B-->>M: UA
    M->>B: I, number 0, more follows: "PLEASE OPEN "
    B-->>M: RR, expecting 1
    M--xB: I, number 1, last part: "THE EAST GATE" (lost)
    Note over M: Timer expires
    M->>B: I, number 1 repeated, asks for an answer
    B-->>M: RR, expecting 2
    Note over B: Reassembled message goes to layer 3
```

Three separate pieces of information are visible here:

| Kind | In the example | Layer that reads it |
|---|---|---|
| Transport information | Frame type, number, "more follows" | 2 |
| Signalling information | The request to open a gate | 3 |
| Application information | Why the gate must open | User, not present in either layer |

## GSM and GSM-R

LAPDm itself is not changed for railways. The GSM-R profile changes what runs above it, for example more use of unacknowledged
frames on shared downlinks: a group call has many listeners, and they cannot all acknowledge.

## Common misunderstandings

- *"LAPDm guarantees delivery."* It guarantees order and detects loss while the link lives. A broken link ends in a report.
- *"LAPDm runs between the mobile and the MSC."* It ends at the base station.
- *"SAPI 3 means SMS is always acknowledged end to end."* Only the radio hop is covered. SMS has its own relay acknowledgements.
- *"Rel-19 LAPDm is new."* The principles are unchanged. The anchors for this document are in the Rel-19 text, the Rel-4 and R98
  versions are in the catalogue.
