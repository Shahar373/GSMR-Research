# 3. Which channels each service uses

Question RQ-3-02. The tables follow the normal case. Failure cases belong to Phase 5.

## Telephony

**Generic.** A call from the mobile [TS-101503, 3.3.1.1], [TS-100933, 11.3.8]:

| Step | Channel | Direction |
|---|---|---|
| 1. Read system information | BCCH | D |
| 2. Ask for a channel | RACH | U |
| 3. Receive a channel | AGCH | D |
| 4. Service request, authentication, encryption, call data | SDCCH with SACCH | D, U |
| 5. Move to the traffic channel | Order on SDCCH; confirmation on FACCH | D, U |
| 6. Talk | TCH; measurements on SACCH | D, U |
| 7. Handover, release | FACCH | D, U |

For a call to the mobile, paging on the PCH comes before step 2. The network may assign a traffic channel in step 3 already [TS-101503, 3.3.1.1.3.1]; steps 4 and 5 then run on its FACCH. This shortens the set-up.

## Group call: the person who starts it

**ASCI** on generic channels.

| Step | Channel | Note |
|---|---|---|
| 1. Request and call data | RACH, AGCH, SDCCH | As in telephony. An immediate set-up message puts everything into the first message |
| 2. Talk at once | An **ordinary dedicated TCH** | Connected to the conference bridge [TS-100933, 7.2] |
| 3. Network sets up one group channel per cell | Between network elements | |
| 4. Others are called | NCH, and FACCH for people in calls | |
| 5. Talker releases the button | FACCH | The network then moves the caller to the group channel |
| 6. Listen like everybody else | Group TCH, downlink only | Group receive mode |

**Railway:** normal and fast set-up, and the second version of the immediate set-up message with the caller's functional number, are required for interoperability; so is the release of the caller's own channel after the first speech [TS-103169, 4]. The mobile uses that message only if the network sets a bit in the Control Channel Description, and the network must set it if it supports the feature [EIRENE-SRS, 13.4.7].

## Group call: a listener

| Step | Channel | Note |
|---|---|---|
| 1. Learn that a new call exists | NCH; in a call: FACCH or SACCH | [Chapter 4](04-notification.md) |
| 2. Go to the described channel | None sent | The mobile **transmits nothing** |
| 3. Listen | Group TCH, D | Group receive mode |
| 4. Follow events | FACCH and SACCH, D | [Chapter 5](05-group-channel.md) |
| 5. End | Release message on FACCH, D | No answer |

Without a channel description, step 2 becomes a full channel request on the RACH.

## Group call: a listener who wants to talk

| Step | Channel | Note |
|---|---|---|
| 1. Is the uplink free? | FACCH, D | The last "free" must be less than 480 ms old |
| 2. Ask | Access bursts on the **uplink of the group channel** | Not the RACH |
| 3. Receive permission | FACCH, D | |
| 4. Identify | FACCH, U | From here on in group transmit mode |
| 5. Talk | Group TCH, U | Or a dedicated TCH, if the network chooses so |
| 6. Stop | FACCH, U | Back to listening |

## Dispatcher

**ASCI**. A dispatcher uses no group channel at all. Each one listed in the group call register gets an ordinary two-way connection to the conference bridge, by fixed line or as a normal mobile call [TS-100933, 7.2]. A dispatcher can therefore talk over the current talker. Consequences on the radio: the talker's receiver, normally muted against the own echo, must be opened by an indication on the channel [TS-100933, 7.2]. The rules for this have been rewritten twice by listed changes (43.068-0014, -0072, -0131).

## Broadcast call

Like a group call without the steps for talking: only the originator uses the uplink.

## Circuit-switched data and ETCS

**Generic** channels, **Railway** service. As telephony up to step 5; then TCH/F4.8 instead of a speech channel, held for the whole session. The dedicated channel carries its own SACCH and FACCH. The quality limits are in the [data chapter](../01-architecture/04-data-and-etcs-architecture.md). A signalling message on the FACCH replaces data; the data coding has to repair the loss.

An ETCS radio must announce that it wants no group call notifications [EIRENE-SRS, 16.3.9]. The NCH does not concern it.

## Packet data

| Step | Channel | Note |
|---|---|---|
| 1. Request | RACH, or PRACH if the cell has packet control channels | |
| 2. Assignment | AGCH, or PAGCH | |
| 3. Transfer | PDTCH, with PACCH for acknowledgements | Blocks are assigned one by one; nobody owns the slot |
| 4. Keep the timing | PTCCH | |

**Generic.** For ETCS in packet mode, TS 103 328 requires the features that keep a transfer open for a while, so that not every message needs a new request (extended uplink, delayed downlink release) [TS-103328, 5.1.10].

## Short messages, supplementary service codes and location update

SDCCH without a traffic channel, or SACCH and FACCH during a call. **Generic**; a detailed description belongs to Phase 5.

## Comparison

| | Telephony | Group talker | Group listener | ETCS circuit data | Packet data |
|---|---|---|---|---|---|
| Own radio channel | Yes | At the start; later shared | No | Yes | No, blocks |
| Uplink used | Always | While talking | Never | Always | On request |
| Known to the network by name | Yes | Yes | **No** | Yes | Yes |
| Cell change decided by | Network | Network | **The mobile** | Network | The mobile, with help from the network |
| Notified or paged on | PCH | NCH | NCH | PCH | PCH or PPCH |

The two bold entries explain most of the special rules in the next chapters: a network cannot manage people whom it does not know.

Next: [notification](04-notification.md).
