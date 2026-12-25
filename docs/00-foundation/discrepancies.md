# Discrepancy register

Disagreements between sources are kept visible. "Position used" says what this repository assumes and why; it is not a claim that the other source is worthless.

| ID | Subject | Source A | Source B | Position used |
|---|---|---|---|---|
| DISC-01 | When GSM was chosen | Welte: GSM won "as it is already deployed in 1991/1992" | TR 45.050, clause 10: UIC decided in 1993 | **Withdrawn after review.** The slide dates the deployment, not the decision. 1993 is used |
| DISC-02 | Signatories of the MoU and the Agreement on Implementation | UIC material: 17 railways for the Agreement | A published academic text: 32 for the MoU, 18 for the Agreement | None. Both were seen only as secondary text, so no number is stated. Open: RQ-1-01 |
| DISC-03 | "Controller" and RBC | Welte defines a controller as "a person in a RBC" | ETCS documents: the RBC is a trackside computer; EIRENE: controllers use dispatcher terminals | ETCS and EIRENE. The slide is wrong |
| DISC-04 | Mapping of the notification channel | Welte: NCH "steals one SDCCH/8 like CBCH" | GSM 05.02, 6.5.1: NCH is on common control blocks reserved for access grants | GSM 05.02. Whether the slide describes one implementation is unknown |
| DISC-05 | Is VBS mandatory for interoperability? | SRS Table 2-1: M for the network | FRS 4.2.1: reception of broadcast voice is MI for cab radios | Both are correct for different subjects: network service and terminal function |
| DISC-06 | Where talkers request the uplink | Welte: "requests access via RACH" | GSM 03.68 and 05.03, 4.9: access bursts on the uplink of the group channel, coded like RACH bursts | GSM. The coding is the same, the channel is not |
| DISC-07 | Mandatory circuit data rates | SRS 16.1.0 Table 2-2: only 4.8 kbit/s MI; 2.4 and 9.6 optional | SUBSET-093 v2.3.0: 4.8 and 9.6 mandatory, 2.4 optional. Welte: all three required | SRS 16.1.0 as the newer document. SUBSET-093 v4.0.0 must be checked: RQ-7-01 |
| DISC-08 | Meaning of "R-GSM" | Welte and common usage: 876-880/921-925 | GSM 05.05: 876-915/921-960 | GSM 05.05. "UIC band" is used for the 4 MHz |
| DISC-09 | Railway channel range | TS 102 932-1 and part of TS 102 933-1 list ARFCN up to 974 | SRS 3.5.3 and the requirement tables of TS 102 933-1: 955 to 973 | 955 to 973. ARFCN 974 is centred on the band edge at 880.0 MHz |
| DISC-10 | FRMCS channel width in n100 | TS 103 793 V1.1.1: only 5 MHz | CEPT Report 90 and the amended ECC Decision (20)02 also provide 3 MHz conditions | Both reported. The ETSI profile may be extended: RQ-F-06 |
| DISC-11 | Is MSC pooling required? | Welte: "required for redundancy" | SRS 2.9: redundancy is optional; if implemented, it is based on RANflex | **Withdrawn after review.** Compatible: redundancy is optional, and the standard scheme uses pooling |
| DISC-12 | LLC forwarding between PCUs | Welte: inter-PCU forwarding mandatory | TS 103 328 Table 1: re-routing inside one network service entity mandatory, between entities optional | TS 103 328 |
| DISC-13 | Cross-reference for group call access bursts | GSM 05.03, 4.9 refers to 4.5 for RACH coding | The RACH clause in the same document is 4.6 | Editorial slip; 4.6 is meant |
| DISC-14 | Use of priority 4 | Welte: "classic 1:1 calls" | SRS Table 10-1: priority follows the function, and point-to-point calls occur at several levels | SRS |
| DISC-15 | EDOR speed and performance | FRS 4.1.4: 0 to 500 km/h | GSM 05.05: 900 MHz performance defined up to RA250 | Not a contradiction but a gap in specification: RQ-2-01 |
| DISC-16 | End of GSM-R | ITU-R M.2442-1: in service at least until 2025-2030 | UIC page: support until about 2035 | UIC as the more recent statement; both are forecasts |
| DISC-17 | Current EIRENE versions | Welte (2021): FRS 8.0 and SRS 16.0 | ERA list: 8.1.0 and 16.1.0 | ERA list. The slides are simply older |
| DISC-18 | India's GSM-R band | Welte: P-GSM | ITU-R M.2442-1 table: India not listed | Unknown |
| DISC-19 | Which cells transmit a group call | Welte: each BTS "with at least one participant" | GSM 03.68, 4.2.1.1: normally every cell of the group call area; establishment after responses is an alternative, which SRS 2.7.3 excludes for interoperable functions | GSM 03.68 and SRS |
| DISC-40 | Content of message 159 | SUBSET-026 v3.6.0, 8.6.17: packet 2 is mandatory | SUBSET-076-6-3 v3.2.0: 24 of 480 instances at version 2.1 have no packet 2 | SUBSET-026. The decoder reports PACKET_MISSING; the reason is unknown |
| DISC-41 | M_DUP = 3 | SUBSET-026 v3.6.0, 7.5: spare value | SUBSET-076-6-3: used in about 25 telegrams, some of them tests of plausibility | SUBSET-026. The telegrams are rejected, the value is shown |
| DISC-42 | Coding of NID_OPERATIONAL | SUBSET-026 v3.6.0, 7.5: one digit in each group of four bits | SUBSET-076-6-3: three times the decimal number "12345678 d" | SUBSET-026. The published value is converted as a number, which leads to digits outside 0-9 |
| DISC-43 | Lengths in published test messages | L_PACKET or L_MESSAGE as published | The published rows of the same message have another total length (27 messages) | Both kept. The decoder follows the length field, as a receiver would |
| DISC-44 | Common rules of telegrams and messages | SUBSET-026 v3.6.0, 8.4.1 and 7.5: at most one packet of a type apart from listed exceptions; defined values of Q_MEDIA | SUBSET-076-6-3: packet 0 or 49 repeated in 3 messages, Q_MEDIA = 0 in 4 loop messages | SUBSET-026. Reported as errors |
| DISC-45 | Data after the end of a telegram | SUBSET-026 v3.6.0: packet 255 ends the information | SUBSET-076-6-3: 4 telegrams have further variables after packet 255 | SUBSET-026. The rest is shown as not evaluated |
| DISC-46 | Example datagram in SUBSET-094 v3.1.0 | Hexadecimal datagram in 8.3.4.2 | Table 15 of the same clause gives other values | None. The example is not used as a vector |
