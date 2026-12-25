# Protocol and data architecture (S3)

An architecture study of GSM and GSM-R protocols, railway services and railway data, based on public standards.

**Start here:** [Hebrew executive summary](11-executive-summary-he.md), or [Protocol architecture](01-protocol-architecture.md).

| # | Document | Deliverable |
|---|---|---|
| 00 | [Research plan](00-research-plan.md) | Plan |
| 01 | [Protocol architecture](01-protocol-architecture.md) | 1, 2 |
| 02 | [Logical channels](02-logical-channels.md) | 3 |
| 03 | [Layer 2: the data link](03-layer2-lapdm.md) | 4 |
| 04 | [Layer 3: the network layer](04-layer3-network-layer.md) | 5 |
| 05 | [System Information](05-system-information.md) | Study, part of 1 |
| 06 | [Evidence framework](06-evidence-framework.md) | 10 |
| 07 | [Railway services](07-railway-services.md) | 6 |
| 08 | [Railway data architecture](08-railway-data.md) | 7 |
| 09 | [Defensive security architecture](09-security-architecture.md) | 9 |
| 10 | [Laboratory and methodology](10-protocol-lab-methodology.md) | 11, 12 |
| 11 | [Hebrew executive summary](11-executive-summary-he.md) | 13 |
| 12 | [Open questions](12-open-questions.md) | 14 |
| 13 | [Limitations](13-limitations.md) | 15 |
| 14 | [Integration handoff](14-integration-handoff.md) | 16 |
| 15 | [Reconciliation with the foundation](15-foundation-reconciliation.md) | Follow-up |

The standards catalogue (8) is in [research/protocols](../../research/protocols/source-catalog.md), with
[release applicability](../../research/protocols/release-applicability.md), [source holdings](../../research/protocols/source-holdings.md) and the
[identifier map](../../research/protocols/source-id-map.md) to the foundation catalogue. The machine-readable evidence is in
[requirements/protocols](../../requirements/protocols/README.md).

## Notation

`PDA-LCH-007` is an entry in the [evidence register](../../requirements/protocols/evidence-register.md). Text without a tag is
explanation and not a requirement.

## Abbreviations

| Short | Meaning |
|---|---|
| ASCI | Advanced Speech Call Items: VGCS, VBS, eMLPP |
| ATO | Automatic train operation |
| BCC / GCC | Broadcast / group call control |
| BSC, BTS, MSC, HLR, VLR | Base station controller, base station, switching centre, home and visitor registers |
| EDOR | ETCS data only radio |
| eMLPP | Enhanced multi-level precedence and pre-emption |
| FRMCS | Future Railway Mobile Communication System |
| KMC | Key management centre |
| LDA | Location dependent addressing |
| MM / GMM | Mobility management, circuit / packet |
| RBC | Radio Block Centre |
| REC | Railway emergency call |
| RR | Radio resource management |
| SM | Session management |
| SS, USSD | Supplementary services, unstructured supplementary service data |
| UUS | User-to-user signalling |
| VBS / VGCS | Voice broadcast service / voice group call service |
