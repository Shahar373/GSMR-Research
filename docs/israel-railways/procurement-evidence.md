# Procurement evidence: Funkwerk and Israel Railways

Second research pass, 25 December 2026. This page keeps apart claims that are easy to merge.

## The separate claims

| # | Claim | Status | Confidence | Evidence |
|---|---|---|---|---|
| A | Funkwerk products appear in an ISR procurement document | `CONFIRMED` | High | ISR-E065, ISR-E066, ISR-E067 |
| B | Those products are voice cab radio parts (panel, control unit, handset) | `CONFIRMED` | High | FW-E023, FW-E025, FW-E011 |
| C | ISR's TRAXX locomotives carry this radio | `PROBABLE` | Medium | ISR-E068 with A and B |
| D | Funkwerk has supplied GSM-R related products that are used in Israel | `PROBABLE` | Medium | FW-E001, FW-E002, ISR-E065 |
| E | Funkwerk supplied ISR **directly** with its onboard voice cab radios | `INSUFFICIENT_EVIDENCE` | Low | FW-E003, ISR-E054 |
| F | Other ISR fleets carry a Funkwerk radio | `INSUFFICIENT_EVIDENCE` | Low | ISR-E074 |
| G | ISR drivers talk over GSM-R with it today | `UNKNOWN` | Low | ISR-E017, ISR-E054 |

D and E are different claims. A country name in a reference list supports D. It does not say whether the customer was ISR, a locomotive builder or another company.

```mermaid
flowchart TB
    A["Listed as spare part<br/>CONFIRMED"] --> C["Fitted in TRAXX<br/>PROBABLE"]
    C --> G["Used for voice over GSM-R<br/>UNKNOWN"]
    D["Funkwerk products used in Israel<br/>PROBABLE"] -.-> E["Direct supply to ISR<br/>INSUFFICIENT_EVIDENCE"]
    C -.-> D
```

## Tender 42246: the key document

"Supply of Spare Parts for ISR's Electric Locomotives (TRAXX) Fleet". Notice published on 7 July 2026; final submission date 9 September 2026 (ISR-E069). The notice says that the documents are open for review and download. No award was found.

Appendix A5, PDF page 24, basket "Electronics, controlers & modules" [sic]:

| OEM as printed | Part number | Description as printed | Funkwerk's own name for the number |
|---|---|---|---|
| HOERMANN | 1428.101-00013 | DISPLAY COLOUR MMIC | Bedienteil MMIC-1 (FW-E023) |
| HOERMANN | 1428.210-00406 | CONTROL UNIT CR26 | CR26-110/1/G/MTIL/UIC/SW3/IO (FW-E025) |
| HOERMANN | 1428.210-00142 | CONTROL UNIT GPS/MT5E/UIC/SW2/2IGS | not in the article list |
| HOERMANN | 1454.040-01800 | HANDSET HA 2002 | Handset HA 2002 (FW-E025) |

**What it shows**

- Three of the four numbers match Funkwerk's list of 28 April 2026. Two independent documents agree.
- A panel and a handset belong to a voice radio. An ETCS data radio has no panel (STD-E003).
- Parts must be original or approved by the manufacturer of the fleet (ISR-E068).

**What it does not show**

- How many units are installed. The quantities are "for evaluation purposes only".
- That every locomotive has the same set. Two control unit variants are listed.
- Who sold the radios, when, or under which contract.
- Whether voice over GSM-R is in service.

The same page also lists a GSM-R antenna and a "MOUDULE GSM-R" [sic] under Alstom numbers (ISR-E028). Their maker and purpose are not stated.

## How the radio may have arrived

ISR's locomotive tender of 2014 asked for VHF radios, with provision for GSM-R (ISR-E070). A Swiss TRAXX type is registered with MESA 26 as its GSM-R voice radio (FW-E028), so the builder and this radio family have been combined elsewhere. Supply through the locomotive builder is therefore a reasonable `HYPOTHESIS`. No document confirms it.

The driving trailers ordered at the end of 2017 have a desk made identical to the TRAXX desk (ISR-E074). They are the best candidates for the same panel, but the source speaks of the desk and not of the radio.

## Tender 11605 (GSM-R network)

| Item | Finding |
|---|---|
| Tender documents | Not readable: the ISR page refuses automated access (HTTP 403). Not bypassed. |
| Search-index summary of the page | Published 23 June 2016; questions until 4 September 2016; submission postponed to 16 March 2017. Confidence low: summary only, page not opened. |
| Conflict | Globes gives 31 January 2017 as the deadline (ISR-E013). A later postponement would explain both. |
| Cab radios in scope? | `UNKNOWN`. Globes mentions "communications hardware" for employees without details (ISR-E059). |

## Annual reports that were missing

| Report | Result |
|---|---|
| 2014 | **Found.** ERTMS with GSMR: budget NIS 2,230 million, phase A 2019, phase B 2022 (ISR-E073), pp. 40-41 |
| 2020 | **Not found.** Six likely addresses on gov.il returned 404. |
| 2022 | **Found**, dated 20 March 2023. Budget NIS 2,117 million, about NIS 1,364 million remaining, end of 2024 (ISR-E072), p. 40 |

The report for 2022 changes one earlier reading. In November 2022 an ISR executive described the GSM-R rollout as complete (ISR-E036). The report says that staff sanctions during 2022 affected the acceptance tests of the GSMR network (ISR-E071), p. 100. Rollout and acceptance were therefore not the same event. The acceptance date is still unknown.

None of these reports names a cab radio or Funkwerk.

## Other procurement leads

| Lead | Result |
|---|---|
| Funkwerk reference lists | Israel is named as a country, without customer or quantity (FW-E001) (FW-E002). The order tables name no Israeli customer (FW-E003), pp. 12-20. |
| Funkwerk press releases and annual reports | Two searches; no Israeli order found |
| Mer group, May 2025, about NIS 96 million | Public cellular coverage in tunnels and stations (ISR-E075). **Not** a cab radio contract. |
| Motorola, 2019 | Push-to-talk over cellular (ISR-E053). Not GSM-R. |
| Siemens trainsets | No public document found that names a radio |
| Sale listing of a German workshop | Reported to show the same article number as an MMIC (FW-E030). Page not opened; not used. |

## Access limits

Restrictions were respected. Not opened: ISR's tender pages, some trade press pages, and web.archive.org, which this environment's network policy blocks. The reports for 2014 and 2022 were served openly by the stock exchange file server and read; the same server refused some later requests. No external party was contacted.
