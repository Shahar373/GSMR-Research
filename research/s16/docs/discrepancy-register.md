# Discrepancy register, session S16

Generated from `register/discrepancies.json` by `python3 -m s16audit data`. Do not edit.

Identifiers are permanent. They belong to S16 and are not `DISC` numbers: the project register is outside the area of this session. [Proposed entries](audit-report.md#proposed-entries-for-the-project-register) are listed in the audit report.

| ID | Category | Severity | Title |
|---|---|---|---|
| [S16-001](#s16-001) | DECODER_DEFECT | MEDIUM | NID_OPERATIONAL = FFFF FFFF is accepted for X ≥ 2 |
| [S16-002](#s16-002) | MISSING_CHECK | LOW | Packets with equal identities in one telegram or message are not reported |
| [S16-003](#s16-003) | MISSING_CHECK | LOW | Forbidden combinations of packets are not reported |
| [S16-004](#s16-004) | MISSING_CHECK | LOW | Order of the predefined packets of a message is not reported |
| [S16-005](#s16-005) | MISSING_CHECK | INFO | Packets that no single sender may combine in message 24 are not reported |
| [S16-006](#s16-006) | MISSING_CHECK | LOW | Identities reserved for another medium are not reported |
| [S16-007](#s16-007) | INTERPRETATION | MEDIUM | Elements that only edition 2.3.0 defines for X = 1 are accepted without a hint |
| [S16-008](#s16-008) | INTERPRETATION | LOW | Optional packets of messages 33 and 37 for X = 1 follow edition 2.3.0 |
| [S16-009](#s16-009) | INTERPRETATION | LOW | Packet 2 from a train in a session of version 2.0 |
| [S16-010](#s16-010) | DECODER_DEFECT | LOW | NID_MN = 901999 has no label for X = 1 |
| [S16-011](#s16-011) | INTERPRETATION | LOW | Digits A to E of NID_MN and NID_RADIO are treated as spare values |
| [S16-012](#s16-012) | INTEGRATION | MEDIUM | The version of a radio session is not enough to choose the layout |
| [S16-013](#s16-013) | INTEGRATION | HIGH | The desktop application compares only the verdict |
| [S16-014](#s16-014) | INTEGRATION | HIGH | A schedule identifies a fixture by its position |
| [S16-015](#s16-015) | FIXTURE_DATA | MEDIUM | Eleven fixture ids occur twice |
| [S16-016](#s16-016) | FIXTURE_DATA | MEDIUM | Entries that are not accepted have no recorded expectation |
| [S16-017](#s16-017) | FIXTURE_DATA | MEDIUM | The label official covers octets and values that nobody published |
| [S16-018](#s16-018) | FIXTURE_DATA | LOW | The declared version of a telegram can differ from its M_VERSION |
| [S16-019](#s16-019) | FIXTURE_DATA | INFO | Train running numbers in the published rows with a wrong coding |
| [S16-020](#s16-020) | INTEGRATION | MEDIUM | The comparison of the decoder package stops at the first difference |
| [S16-021](#s16-021) | MISSING_CHECK | INFO | Rules about a packet are not reported after a wrong length |
| [S16-022](#s16-022) | INTERPRETATION | INFO | Q_MARQSTREASON = 0 is shown with a meaning that the documents do not print |
| [S16-023](#s16-023) | FIXTURE_DATA | LOW | Four laboratory examples name the variable of packet 137 wrongly |

| Category | Meaning |
|---|---|
| DECODER_DEFECT | The decoder deviates from a text that decides the case |
| MISSING_CHECK | A rule is broken and the decoder does not report it; the documents leave the reaction open |
| INTERPRETATION | The editions or clauses disagree, or the decoder decides what they leave open |
| FIXTURE_DATA | Property of the packaged files |
| INTEGRATION | Behaviour of the desktop application or of the interface it uses |

| Severity | Meaning |
|---|---|
| HIGH | wrong or hidden result in normal use |
| MEDIUM | wrong result for rare data, or a misleading record |
| LOW | missing hint or label |
| INFO | no action needed for the decoder |

## S16-001

**NID_OPERATIONAL = FFFF FFFF is accepted for X ≥ 2** (DECODER_DEFECT, MEDIUM)

- Basis: [SUBSET-026-V360, 7.5.1.92] and [SUBSET-026-V400, 7.5.1.92] print FFFF FFFF as spare; [SUBSET-026-V360, 3.16.1.1.1] makes a spare value invalid, [SUBSET-026-V400, 3.16.1.1.1] not compliant. For X = 1, [SUBSET-026-V360, 6.5.1.5.34.2] prints it as unknown.
- Expected: REJECTED, field not valid, for versions 2.0 to 3.0. ACCEPTED with the label unknown for 1.0 and 1.1.
- Observed: ACCEPTED with the label "no digits" for all versions from 2.0.
- Evidence: Probes for packet 5; packet 140 uses the same variable. No packaged fixture has this value in a version from 2.0.
- Recommendation: Add 4294967295 to the spare values of NID_OPERATIONAL in variables_v360.json; keep the entry in variables_x1.json.
- Case `value/2.1/R5/NID_OPERATIONAL=4294967295`: RADIO, version 2.1, 256 bits, `8808303F9472C006CAC001020002B41C3523D48496194A0EE240A035FFFFFFFF`
- Case `value/3.0/R5/NID_OPERATIONAL=4294967295`: RADIO, version 3.0, 248 bits, `8807D6FF592880005FC000E680069A93068324A365348180280D7FFFFFFFC0`

## S16-002

**Packets with equal identities in one telegram or message are not reported** (MISSING_CHECK, LOW)

- Basis: [SUBSET-026-V360, 8.4.1.4.2, .3, .5 and .9] and the same clauses of SUBSET-026-V400: repeated packets 65, 66, 88 and 6 must have different identities. The rule addresses the trackside; [SUBSET-026-V400, 3.16.1.1.1] leaves further checks open.
- Expected: A warning. The verdict stays open.
- Observed: ACCEPTED without an issue.
- Evidence: Probes same-identity for packets 6, 65, 66 and 88. No packaged fixture.
- Recommendation: Add a warning PACKET_IDENTITY_REPEATED.
- Case `rule/2.1/BALISE/same-identity-65`: BALISE, version 2.1, 200 bits, `A1022E3C0F6050502380E746060C0DA0A04701CE8C0C181BFF`
- Case `rule/2.1/RADIO/same-identity-88`: RADIO, version 2.1, 208 bits, `18069723306AC003C0EB081018727F26788B081018727F267880`
- Case `rule/3.0/BALISE/same-identity-6`: BALISE, version 3.0, 154 bits, `B0022E3C0F604190184700E40190184700E43FC0`

## S16-003

**Forbidden combinations of packets are not reported** (MISSING_CHECK, LOW)

- Basis: [SUBSET-026-V360, 6.5.1.7.5]: packet 203 needs packet 3. [SUBSET-026-V400, 6.5.2.4.4 and 6.5.2.4.5]: packet 245 needs or excludes packet 45, depending on Q_NETWORKTYPE.
- Expected: A warning. The verdict stays open. For balises the rule can only be judged for the whole group.
- Observed: ACCEPTED without an issue.
- Evidence: Probes. No packaged fixture.
- Recommendation: Add a warning for radio messages; do not judge a single telegram of a group.
- Case `rule/1.1/RADIO/203-alone`: RADIO, version 1.1, 288 bits, `18091723306AC003C0F96834F2D8A2D3A82E817270D74B802A3CDFD744205DF132C2DC60`
- Case `rule/2.3/RADIO/245-1-alone`: RADIO, version 2.3, 104 bits, `18035723306AC003C0FEA80650`
- Case `rule/2.3/RADIO/245-0-with-45`: RADIO, version 2.3, 152 bits, `1804D723306AC003C0E5A80BE01CC7FD500C80`

## S16-004

**Order of the predefined packets of a message is not reported** (MISSING_CHECK, LOW)

- Basis: [SUBSET-026-V360, 8.4.1.2] and [SUBSET-026-V400, 8.4.1.2]: elements are transmitted in the order of the message format.
- Expected: A warning. The verdict stays open.
- Observed: ACCEPTED without an issue, for instance message 129 with packet 11 before packet 0.
- Evidence: Probes order for messages 33, 37 and 129. No packaged fixture.
- Recommendation: Add a warning. The decoder already has PACKET_ORDER for the VBC marker.
- Case `message/2.1/129/order`: RADIO, version 2.1, 368 bits, `810B97D1B4830000AC42C1046000B4CCF8005430101BFC24922010508002CE00013B464194BE28B314D2F444CBD8`
- Case `message/2.1/37/order`: RADIO, version 2.1, 328 bits, `250A67417CE14003A06188329D2FE9C114831C67A3054DC13D5FF38796EC84446038744203092066D0`

## S16-005

**Packets that no single sender may combine in message 24 are not reported** (MISSING_CHECK, INFO)

- Basis: [SUBSET-026-V360, 8.4.4.4.1] lists packets of message 24 separately for RBC and RIU.
- Expected: A hint. The message does not state its sender.
- Observed: ACCEPTED without an issue.
- Evidence: Probes; one published message (SUBSET-076-6-3 v2.3.3, Subset-076-6-3-048_v233, step 546) mixes the lists if packet 76 is counted as an RBC packet.
- Recommendation: Optional.
- Case `rule/2.1/RADIO/senders-mixed`: RADIO, version 2.1, 216 bits, `1806D723306AC003C0E3681C00936A4142904C104F84793FC805C0`

## S16-006

**Identities reserved for another medium are not reported** (MISSING_CHECK, LOW)

- Basis: [SUBSET-026-V360, 7.5.1.90.2 and 7.5.1.99]: NID_LX and NID_TSR 0 to 126 are for transmission by balise, loop or radio infill, 127 and higher for RBC (NID_TSR 255: not revocable, all media). [SUBSET-026-V360, 7.5.1.85]: NID_BG 16383 is for linking information only.
- Expected: A hint. The verdict stays open.
- Observed: ACCEPTED without an issue. The decoder does not mention the ranges.
- Evidence: Two published messages with NID_LX = 0 from an RBC: Subset-076-6-3_3130700_06_v320 step 89 and Subset-076-6-3_3130700_06_v400_SV22 step 89. Probes for NID_TSR and NID_BG.
- Recommendation: Add an INFO issue. Do not reject: published sequences contain it.
- Case `value/2.1/T65/NID_TSR=127`: BALISE, version 2.1, 129 bits, `A102119F08DDD05023AFE7D78C5DBA7F80`
- Case `rule/2.1/BALISE/unknown-group`: BALISE, version 2.1, 58 bits, `A1022E3C1FFFFFC0`

## S16-007

**Elements that only edition 2.3.0 defines for X = 1 are accepted without a hint** (INTERPRETATION, MEDIUM)

- Basis: [SUBSET-026-V230, 7.4.2.21, 7.4.2.24, 8.6.17 and 8.7.16] define packet 70 with a loading gauge, packet 76, message 38 and message 159 without packet 3. [SUBSET-026-V360, 6.5.1.5.16]: the section for packet 76 "shall not apply"; 6.5.1.7.6 forbids the loading gauge; 6.5.1.6.6.5 requires packet 3.
- Expected: Both readings are defensible. A result should say that it rests on edition 2.3.0.
- Observed: ACCEPTED. The clause of the field names SUBSET-026-V230, but there is no issue.
- Evidence: 12 entries of the inventory; see the rule EDITION_CONFLICT in data/inventory.csv.
- Recommendation: Add an INFO issue that names both editions. Correct DISC-47: edition 3.6.0 does not only omit packet 76, clause 6.5.1.5.16 withdraws it.
- Related: DISC-47, DISC-48, DISC-49
- Case `message/1.1/159/missing`: RADIO, version 1.1, 80 bits, `9F029559534D80056A00`

## S16-008

**Optional packets of messages 33 and 37 for X = 1 follow edition 2.3.0** (INTERPRETATION, LOW)

- Basis: [SUBSET-026-V230, 8.4.4.4] lists packet 49 for messages 33 and 37 and all common optional packets for message 37. [SUBSET-026-V360, 6.5.1.6.6] has shorter lists.
- Expected: PACKET_NOT_LISTED under edition 3.6.0; nothing under 2.3.0.
- Observed: No issue. The choice is not recorded in the project register.
- Evidence: 24 probes, 12 for each of 1.0 and 1.1. No packaged fixture.
- Recommendation: Keep the wide lists, record the choice next to DISC-48.
- Case `message/1.1/33/with49`: RADIO, version 1.1, 264 bits, `2108411A9A1D80019250A5707A07BBAB2C20EC20B06318CC624998314056116120`
- Case `message/1.1/37/with3`: RADIO, version 1.1, 432 bits, `250DAE553DE0C00385B108098562062082B4B8F1046957D511713F5E3E4600682E915A016DA1990086710FECD0A01342241A8AD89D80`

## S16-009

**Packet 2 from a train in a session of version 2.0** (INTERPRETATION, LOW)

- Basis: [SUBSET-026-V400, 6.5.2.3.2.1 and 6.5.2.3.2.2]: the packet list for version 2.0 has no packet 2 from the train, message 159 has packet 3. [SUBSET-026-V360, 6.6.4.1.2 with note 6 of 6.6.3.4] replaces packet 2 by packet 3.
- Expected: Packet identifier without a definition: content not interpreted. REJECTED.
- Observed: REJECTED, but because packet 3 is missing. The content is interpreted with the layout of 7.4.3.3 and the packet is reported as not listed.
- Evidence: Subset-076-6-3_5170200_03_v400_SV21 step 66. This is a case of equal verdict and different fields in the packaged files.
- Recommendation: Remove packet 2 (train to track) from language 2.0, or record that its layout is shown for information.

## S16-010

**NID_MN = 901999 has no label for X = 1** (DECODER_DEFECT, LOW)

- Basis: [SUBSET-026-V400, 6.5.1.5.34.2] defines the value as FRMCS for X = 1. SUBSET-026-V360 does not have it.
- Expected: Label FRMCS.
- Observed: Digits 901999 without a label.
- Evidence: Subset-076-6-3_6060302_12_v400_SV30 step 46: equal verdict, different meaning.
- Recommendation: Add the value to variables_x1.json with the clause of edition 4.0.0.
- Case `value/1.1/T45/NID_MN=9443737`: BALISE, version 1.1, 105 bits, `91023E3F0AE94B5017C80CCCFF80`

## S16-011

**Digits A to E of NID_MN and NID_RADIO are treated as spare values** (INTERPRETATION, LOW)

- Basis: [SUBSET-026-V360, 7.5.1.91.1 and 7.5.1.95] print "Not Used" for A to E. [SUBSET-026-V360, 7.5.1.92] prints "Spare" for NID_OPERATIONAL, where [SUBSET-026-V230, 7.5.1.92] has "Not Used".
- Expected: Open: only spare values are invalid by [3.16.1.1.1].
- Observed: REJECTED with INVALID_VALUE.
- Evidence: Probes. In the inventory the question matters for NID_OPERATIONAL in edition 2.3.3: Subset-076-6-3-054_v233 step 545 has 000094D7.
- Recommendation: Keep the rejection, but give the reason "digit not used".

## S16-012

**The version of a radio session is not enough to choose the layout** (INTEGRATION, MEDIUM)

- Basis: [SUBSET-026-V400, 6.5.2.3.3, 6.5.2.3.4, 6.5.2.3.5 and 6.5.2.3.6]: a centre of version 2.2 or 2.3 uses the older layouts with a train that supports only an older Y, among them the 4-bit M_MODE and packets 72 and 76.
- Expected: The caller passes the effective version of the session, or both versions.
- Observed: decode() has one argument, described as the version agreed for the session. The converter of the fixtures computes the lower version; a caller that takes the version from message 32 gets a wrong layout.
- Evidence: Subset-076-6-3_3050600_01_v400_SV21 step 37 is declared as 2.2 and rejected. With 2.1, the version in its file name, every row agrees. The recorded cause names the layouts but not this rule.
- Recommendation: Document the argument as effective version. oracle.effective_version is a reference implementation with tests.
- Related: DISC-52

## S16-013

**The desktop application compares only the verdict** (INTEGRATION, HIGH)

- Basis: apps/desktop/gsmr_analyzer/ui/fixture_run.py, line 201, and schedule.py, line 48.
- Expected: A changed field, value, unit or issue is visible even if the verdict is unchanged.
- Observed: MATCH whenever the verdict string is equal.
- Evidence: Seeded faults in tests/test_s16_compare.py: each keeps the verdict and changes fields. MATCH would be shown for all of them.
- Recommendation: Use the outcome of s16audit.compare or the three digests; see docs/integration-contract.md.

## S16-014

**A schedule identifies a fixture by its position** (INTEGRATION, HIGH)

- Basis: apps/desktop/gsmr_analyzer/ui/schedule.py, line 45: the column sample is the position in the sorted list of all files.
- Expected: The same case is found after files are added, removed or renamed, and a changed input is noticed.
- Observed: Positions shift with every new file. The fixture id is compared as well, but 11 ids occur twice and an id does not cover the octets.
- Evidence: data/identity-index.json; tests/test_s16_identity.py inserts a file and shows the shift.
- Recommendation: Add the columns content_id and occurrence_id (scheme fx1); keep sample for display only.

## S16-015

**Eleven fixture ids occur twice** (FIXTURE_DATA, MEDIUM)

- Basis: decoder/fixtures: 1,077 entries, 1,066 ids.
- Expected: One entry for one published occurrence.
- Observed: Each pair has equal octets and rows. One copy, in official-differences.json, records an expected verdict; the other copy, in an excerpt, does not. Statistics count these cases twice.
- Evidence: data/identity-index.json, duplicate_ids. No id has two different contents.
- Recommendation: Merge entries by occurrence_id when loading, and keep the copy with the classification.

## S16-016

**Entries that are not accepted have no recorded expectation** (FIXTURE_DATA, MEDIUM)

- Basis: Excerpt files have no expect member.
- Expected: Every entry has an expected verdict with its origin, or is marked as unknown.
- Observed: 62 entries of the excerpts are rejected, not supported or contradict their rows, and neither the entry nor a register entry with the same id says so. The application shows no comparison for them.
- Evidence: tests/test_s16_inventory.py counts them. data/inventory.csv has an independent expectation for each entry: decided for 1,044, open for 33.
- Recommendation: Use the column expected_verdicts of data/inventory.csv as expectation; show open cases as open.

## S16-017

**The label official covers octets and values that nobody published** (FIXTURE_DATA, MEDIUM)

- Basis: SUBSET-076-6-3 prints names, lengths and values. It prints no octets and no verdict.
- Expected: Published values, inserted values and assembled octets can be told apart.
- Observed: All 1,039 entries are OFFICIAL_VECTOR. The octets were assembled by this project. 107 values replace a symbol of the source by 0, among them M_TRACTION, where 0 has a meaning of its own; 168 values were printed with another number of digits; 2 cells were empty.
- Evidence: data/report.json, published.values_not_published.
- Recommendation: Show the origin as "published rows, assembled octets" and mark inserted values in the field view.

## S16-018

**The declared version of a telegram can differ from its M_VERSION** (FIXTURE_DATA, LOW)

- Basis: Telegrams carry M_VERSION [SUBSET-026-V360, 8.4.2.1]. The decoder ignores the declared version for them.
- Expected: One version, or a member name that says what the declared version means.
- Observed: 24 telegram entries declare another version than their octets.
- Evidence: tests/test_s16_inventory.py.
- Recommendation: Drop system_version for BALISE and LOOP entries. The identity scheme fx1 ignores it there.

## S16-019

**Train running numbers in the published rows with a wrong coding** (FIXTURE_DATA, INFO)

- Basis: [SUBSET-026-V360, 7.5.1.92]: binary coded decimal, left adjusted, filled with F.
- Expected: 12345678 is coded as 12345678 (hexadecimal), 1234 as 1234FFFF.
- Observed: Rows contain the decimal number 12345678 = 00BC614E, and FFFF1234 in edition 3.2.0, which edition 4.0.0 prints as 1234FFFF for the same sequence 6060303_01.
- Evidence: Subset-076-6-3_6060400_01_v320 step 57, Subset-076-6-3_6060500_17_v400_SV30 step 91, Subset-076-6-3_6060505_07_v400_SV21 step 91, Subset-076-6-3_5040300_21_v400_SV21 step 90, Subset-076-6-3_6060303_01_v320 step 113.
- Recommendation: Classify them as PUBLISHED_SOURCE_INCONSISTENCY. The rejection by the decoder is right for the spare digits and defensible for FFFF1234.

## S16-020

**The comparison of the decoder package stops at the first difference** (INTEGRATION, MEDIUM)

- Basis: decoder/railproto/fixtures.py, function differences, line 116.
- Expected: All differences, with value, unit, meaning, validity and index.
- Observed: Name, length, raw value and position of the first differing row only. Values and units of the published fixtures are never compared, because the rows hold raw values.
- Evidence: tests/test_s16_compare.py: a wrong scale, unit, sign or label is not found by differences.
- Recommendation: Keep the function for rows; use s16audit.compare for regression.

## S16-021

**Rules about a packet are not reported after a wrong length** (MISSING_CHECK, INFO)

- Basis: The verdict is REJECTED in any case.
- Expected: PACKET_MEDIUM or PACKET_VERSION also for a packet with a wrong L_PACKET.
- Observed: Only the length fault is reported.
- Evidence: Probes length-1. One published message: Subset-076-6-3_3050300_19_v320 step 56.
- Recommendation: None needed. Consumers must not read a missing warning as a passed check.
- Case `packet/2.1/LOOP/3/length-1`: LOOP, version 2.1, 549 bits, `A19C0CA101A1FB060B09226E569B580A71ACA02E97BA31299AA62F9D258C119CCBB4B0E9D51686D442EF037238808BF285157AD229A547CF504C0BF6CE7E60EA21C5F9A7F8`

## S16-022

**Q_MARQSTREASON = 0 is shown with a meaning that the documents do not print** (INTERPRETATION, INFO)

- Basis: [SUBSET-026-V360, 7.5.1.118.3] prints a meaning for each bit and none for zero.
- Expected: Value without a printed meaning.
- Observed: Label "no reason given".
- Evidence: Subset-076-6-3_5180500_01_v320 step 174, Subset-076-6-3_4100103_07_v400_SV30 step 142.
- Recommendation: Mark the label as an explanation of this project.

## S16-023

**Four laboratory examples name the variable of packet 137 wrongly** (FIXTURE_DATA, LOW)

- Basis: [SUBSET-026-V360, 7.4.2.33]: packet 137 has the variable Q_SRSTOP. Q_STOPLX belongs to packet 88.
- Expected: Rows with Q_SRSTOP.
- Observed: The rows of lab-bad-length-short, lab-bad-length-long, lab-unknown-packet and lab-unknown-packet-newer say Q_STOPLX. Octets and decoder are right.
- Evidence: data/inventory.csv: three of the four are the only laboratory examples with published_status CONTRADICT; in lab-bad-length-short the row stands after the fault. No existing test compares the rows of these examples by name.
- Recommendation: Correct the name in tools/decoder/build_lab_fixtures.py and build the file again.
