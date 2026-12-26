# 4. Notification: how people find the call

Questions RQ-3-03 and RQ-3-05.

## The paths

<!-- diagram: notification-paths.mmd -->
```mermaid
flowchart LR
    N["Network: new or running<br/>group call in the cell"]
    N --> NCH["NCH<br/>list of calls, repeated"]
    N --> F["FACCH of other calls<br/>in the cell"]
    N --> P["PCH: list number in paging messages.<br/>If it changed: read the NCH"]
    N --> S["SACCH: list number in system information 6.<br/>If it changed: read the NCH"]
    NCH --> I["Mobile in idle mode"]
    P --> I
    F --> G["Mobile in a group call<br/>or in its own call"]
    S --> G
```

| Path | What it carries | Label and status |
|---|---|---|
| NCH | Group call reference, priority, channel description of each running call | **ASCI**. Required |
| FACCH of other calls | One new call | **ASCI** option in 03.68. **Railway:** required [TS-103169, 4] |
| PCH, list number | "Something changed" | **ASCI**. Railway networks must always send it [TS-103169, 4] |
| PCH, whole notification | One call | **Release**: 44.018-0409 extends the baseline. **Railway:** not required |
| SACCH, list number | "Something changed" | **ASCI** |

Sources: [TS-101503, 3.3.3.1, 3.3.3.3, 3.4.15.1.2.4.1], [TS-100933, 11.3.1.3].

## Timing rules

- The first three notifications of a new call go before all repetitions and as soon as possible [TS-100933, 11.3.1.3].
- For calls above a priority chosen by the operator, the first ones may also be sent on all paging and access grant blocks. This helps only mobiles that do not sleep between paging blocks. **Option**
- Running calls are repeated on the NCH until the call ends, so that people who arrive later can join: **late entry**. Recommended period in GSM-R: below 1 s [TS-103169, 4].
- For priority 0, the railway emergency call, the notification is also repeated on the FACCH of all other calls, with no more than 5 s between two messages [TS-103169, 4]. In the 3GPP text this came with the listed changes 43.068-0008 and -0013. **Release**

A message block is sent once per 235 ms. The three first notifications in a single-block NCH therefore spread over about 0.5 s from first to last `DERIVED`. The mobile's own share in emergency call set-up must stay below 750 ms [EIRENE-SRS, 5.5.28].

## With and without a channel description (RQ-3-03)

A notification always names the call. It may also say where the call is: a carrier, a slot and, with hopping, the frequencies.

| | With description | Without description |
|---|---|---|
| What the mobile does | Tunes to the channel | Asks for its own connection on the RACH and sends a notification response [TS-101503, 3.3.3.2] |
| Number of transmissions per listener | None | A full channel request |
| Load in a cell with *n* members | One group channel | *n* requests on the RACH and *n* dedicated channels, at the same moment |
| Anonymity of listeners | Kept | Lost: each identifies itself |
| Cell change during the call | Read the NCH of the new cell and continue | Leave the call, go to idle mode, start again [TS-101503, 3.4.15.1.4.1] |
| Benefit | | The network sets up a group channel only where somebody answers |

So the mobile does not lose the *call*; it loses **time, and silence on the uplink**, exactly when many mobiles react at once. That is why the railway profile is strict:

- interoperability requires notifications with a description and does not require those without [TS-103169, 4];
- for the interoperable railway functions the *Notification Response* and *Uplink Reply* procedures shall not be used [EIRENE-SRS, 2.7.3]. For other group calls they are possible under conditions [EIRENE-SRS, 2.7.2, 2.7.4 to 2.7.8].

**The baseline gives two different answers for a listener who enters such a cell.** 03.22 says that the mobile reads the NCH, leaves group receive mode and asks for a connection [TS-100930, 5.2.3]. 04.18 says that the radio layer goes to idle mode and informs the upper layers, which *can* ask for one [TS-101503, 3.4.15.1.4.1]. The result is the same if the upper layers do so; the text does not oblige them ([DISC-29](../00-foundation/discrepancies.md)).

## Reduced monitoring: the list number

Reading the NCH in each multiframe costs battery. The network therefore counts new calls in a two-bit number, the **notification list number**, and repeats this number on the PCH and SACCH [TS-101503, 3.3.3.3].

1. On entering a cell, read the NCH until two messages in a row show the same number.
2. Stop reading.
3. When the number on the PCH or SACCH differs, start again at 1.
4. If a paging block is not received, or has no number, read the NCH again.

A second field, the one-bit **NLN status**, changes when the list changed for another reason, such as the end of a call or a new priority.

| Question | Answer | Label |
|---|---|---|
| Must the network send the number? | Yes [TS-103169, 4] | **Railway** |
| Must a mobile use it? | Baseline: the mechanism "may be used". After 44.018-0032 to -0034: a mobile that wants to save effort shall do it this way. The declared purpose of -0032 is the other side: support becomes mandatory **for the network** | **Release** |
| Should a railway mobile use it? | **No**: EIRENE says it should not be enabled, to shorten the set-up of emergency calls [EIRENE-SRS, 5.5.27, 7.3.11, 7A.3.9] | **Railway**, class O |

For the list number the two railway documents are compatible. One point is open: TS 103 169 also requires "DRX mode on CCCH" and "on SACCH" from the mobile and does not define the term. If it includes reduced monitoring, it contradicts EIRENE. The UIC test of call set-up times points the same way as EIRENE: reduced monitoring "shall not be enabled" in the network or the mobile during the measurement [UIC-O-2875, 3.1.2]; see [DISC-21](../00-foundation/discrepancies.md).

Because the number counts modulo 4, a mobile that misses exactly four new calls sees no change `DERIVED`. The rule in step 4 covers the case of bad reception. A mobile that stopped listening for a while, for instance after a loss of coverage, starts again at step 1.

## How a listener follows other events (RQ-3-05)

A listener has one receiver and is busy with the group channel.

| Event | How it reaches the listener | Obligation |
|---|---|---|
| Another group call begins | FACCH of the group channel | **Railway**: required [TS-103169, 4] |
| Another group call is already running | Periodic FACCH message, for priority 0 | **Railway**: required |
| An individual call for the listener | Paging message on the FACCH of the group channel | 03.68 calls it an implementation option. **Railway:** mandatory for network and mobile [TS-103169, 4] |
| The paging channel was reorganised | SYSTEM INFORMATION TYPE 6 on the SACCH | 03.68 says FACCH; corrected by 43.068-0016 ([DISC-23](../00-foundation/discrepancies.md)) |
| Something changed on the NCH | List number on the SACCH | **ASCI** |

A second receiver would make this easier, and 03.68 mentions one in two notes. The railway profile does not require it [TS-103169, 4]. That is the reason why the paths over the FACCH are mandatory there.

If a listener is paged and wants to answer, the radio layer must leave the group call and set up its own connection [TS-101503, 3.4.15.1.4.1]. Listening to a group and answering an individual call at the same time is not possible with one receiver.

Next: [the group channel](05-group-channel.md).
