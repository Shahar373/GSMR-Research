# Research plan, status and quality review

Session S4, December 2026.

## Plan and status

| Work package | Deliverables | Status |
|---|---|---|
| A. History | [01](../../docs/israel-railways/01-history.md), [02](../../docs/israel-railways/02-project-timeline.md), timeline.csv | Done |
| B. Suppliers, procurement | [03](../../docs/israel-railways/03-suppliers.md), [04](../../docs/israel-railways/04-procurement.md), two CSV files | Done; cab radio supplier not found |
| C. Funkwerk products | [01](../../docs/funkwerk/01-product-family.md) to [05](../../docs/funkwerk/05-product-comparison.md), product-catalog.csv | Done |
| D. Visual identification | [06](../../docs/funkwerk/06-visual-identification.md), visual-evidence.csv | Framework done; **identification pending an image** |
| E. Driver interface | [07](../../docs/funkwerk/07-driver-interface.md), [08](../../docs/funkwerk/08-functional-requirements.md), feature-matrix.csv | Done |
| F. GSM-R and ETCS | [05](../../docs/israel-railways/05-gsmr-overview.md), [06](../../docs/israel-railways/06-etcs-relationship.md), [07](../../docs/israel-railways/07-future-migration.md) | Done |
| G. Standards versus products | [README](../../requirements/israel-railways/README.md), CSV | Done |
| Hebrew report | [report-he.md](../../docs/israel-railways/report-he.md) | Done |

## Research coverage matrix

This table shows what was searched. It does not claim that all relevant documents were reviewed.

| Source category | Coverage | Result |
|---|---|---|
| ISR annual reports | 2015-2019, 2021, 2023-2025 read by keyword search | Strong; 2014, 2020 and 2022 missing |
| ISR quarterly reports | 2022, 2024, 2025 and 2026 | Good; other years missing |
| ISR tenders | 42246 read; 11605 title only | Partial; key tender not accessible |
| ISR procurement presentations | One, from 2024 | Partial |
| State Comptroller | Reports of 2017, 2019 and 2025 searched | One relevant report |
| Ministry of Transport | Web search | No document used |
| Ministry of Communications | Seen through press | Original notice not found |
| Government Companies Authority | Only as host of ISR reports | No separate document found |
| Knesset | Web search | Nothing relevant found |
| Network vendors | Nokia through an interview; Motorola site blocked | Partial |
| Funkwerk | Product pages, booklets, brochures, reference lists, interview | Strong |
| Other cab radio vendors | Portfolio pages of two vendors | Light; used only as alternatives |
| Standards | EIRENE FRS and SRS, relevant chapters; UIC FRMCS page | Good for this scope |
| Trade press | English and German | Good; some titles blocked |
| Conference and academic work | One technical article | Light |
| Languages | Hebrew, English, German | All three used |

Long reports were searched by keyword and the relevant pages were read. They were not read from cover to cover.

## Evidence confidence

```mermaid
flowchart TB
    H["HIGH<br/>GSM-R network and its suppliers<br/>ETCS contracts, ETCS L2 in use<br/>MMIC is a panel"]
    M["MEDIUM<br/>Funkwerk has some business in Israel<br/>GSM-R intended for voice<br/>NextCom subcontract"]
    L["LOW<br/>Panel in the video is an MMIC<br/>LTE-R plan still alive"]
    N["NOT ESTABLISHED<br/>Cab radio supplier<br/>MESA 26 in Israel<br/>FRMCS plan"]
    H --- M --- L --- N
```

## Critical review

The review was done by the same session that wrote the documents. An independent reviewer should repeat it.

| Check | Result |
|---|---|
| Quotations against downloaded sources | Every stored quotation (81) was compared automatically. 18 of the 99 entries have no quotation: tables, photographs and negative findings. One (ISR-E010) was checked on the page image because the text layer is unreliable. |
| Broken links | See the link check below. Relative links are checked by the validator. |
| Duplicate sources | No duplicate URLs. Repeated press releases share an `independence_group`. |
| Missing dates | Undated pages are marked `n.d.` |
| Claims without evidence | IDs checked by [validate.py](validate.py). General textbook statements carry no ID. |
| Product identification | Lowered to `POSSIBLE_MATCH`; family `INSUFFICIENT_EVIDENCE` |
| Announcement versus deployment | Stage table in the timeline document |
| Supplier versus integrator | Motorola's integrator label is marked DERIVED |
| Generic versus Israeli | Separate columns throughout |
| Voice versus ETCS | EIRENE rule 16.4.1 used as the test |
| Outdated information | INDUSI status and forecasts are dated |
| Translation | Hebrew quotations kept in the original |
| Contradictions | Eleven, listed in [open-questions.md](open-questions.md) |

### Link check, 25 December 2026

All 97 source links were requested.

- **85 answered normally.**
- **5 were never readable** and are marked so in [sources.csv](sources.csv): the ISR tender page, an International Railway Journal article, a Funkwerk press release and two dead Funkwerk PDF links. They are not counted as reviewed.
- **7 were read earlier but refused or failed in this check:** five TheMarker articles, one mako article (it answered on a second try) and one Telecom News article (now 404).

### Diagrams

All 12 Mermaid diagrams were rendered in a browser and looked at.

### Corrections made during the work

- Figures from the reports for 2015-2018 were read from page images after the text layer was found to garble digits. The remaining cost in the 2018 report was corrected this way.
- The long-standing Hitachi signalling agreement and the 2018 ETCS trackside agreement were at first merged. They are now separate.
- The assumption "MMIC means MESA 26" was dropped after the 2009 brochure was found.
