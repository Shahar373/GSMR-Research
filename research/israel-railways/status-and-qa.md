# Research plan, status and quality review

Session S4, December 2026. Two passes; the second one corrected an error of the first (see the end of this page).

## Plan and status

| Work package | Deliverables | Status |
|---|---|---|
| A. History | [01](../../docs/israel-railways/01-history.md), [02](../../docs/israel-railways/02-project-timeline.md), timeline.csv | Done |
| B. Suppliers, procurement | [03](../../docs/israel-railways/03-suppliers.md), [04](../../docs/israel-railways/04-procurement.md), [evidence](../../docs/israel-railways/procurement-evidence.md), CSV files | Done; TRAXX radio parts identified, contract not found |
| C. Funkwerk products | [01](../../docs/funkwerk/01-product-family.md) to [05](../../docs/funkwerk/05-product-comparison.md), product-catalog.csv | Done |
| D. Visual identification | [Guide](../../docs/israel-railways/visual-identification-guide.md), [MMIC or MMIS](../../docs/israel-railways/mmic-vs-mmis.md), [comparison](../../docs/israel-railways/funkwerk-product-comparison.md), visual-evidence.csv, mobile-radio-candidates.csv | Reference side done; **the photograph did not arrive, so it was not examined** |
| E. Driver interface | [07](../../docs/funkwerk/07-driver-interface.md), [08](../../docs/funkwerk/08-functional-requirements.md), feature-matrix.csv | Done |
| F. GSM-R and ETCS | [05](../../docs/israel-railways/05-gsmr-overview.md), [06](../../docs/israel-railways/06-etcs-relationship.md), [07](../../docs/israel-railways/07-future-migration.md) | Done |
| G. Standards versus products | [README](../../requirements/israel-railways/README.md), CSV | Done |
| Hebrew report | [report-he.md](../../docs/israel-railways/report-he.md) | Done |

## Research coverage matrix

This table shows what was searched. It does not claim that all relevant documents were reviewed.

| Source category | Coverage | Result |
|---|---|---|
| ISR annual reports | 2014-2019, 2021-2025 read by keyword search | Strong; 2020 missing |
| ISR quarterly reports | 2022, 2024, 2025 and 2026 | Good; other years missing |
| ISR tenders | 42246: parts lists read again in the second pass; 11605: index summary only | Partial; key tender not accessible |
| ISR procurement presentations | One, from 2024 | Partial |
| State Comptroller | Reports of 2017, 2019 and 2025 searched | One relevant report |
| Ministry of Transport | Web search | No document used |
| Ministry of Communications | Seen through press | Original notice not found |
| Government Companies Authority | Only as host of ISR reports | No separate document found |
| Knesset | Web search | Nothing relevant found |
| Network vendors | Nokia through an interview; Motorola site blocked | Partial |
| Funkwerk | Product pages, booklets, three brochure editions, reference lists, article list, interview | Strong |
| Other cab radio vendors | Portfolio pages of two vendors | Light; used only as alternatives |
| Standards | EIRENE FRS and SRS, relevant chapters; UIC FRMCS page | Good for this scope |
| Trade press | English and German | Good; some titles blocked |
| Conference and academic work | One technical article | Light |
| Languages | Hebrew, English, German; manual search also in Polish, Czech, French, Italian | See the [search register](../../docs/israel-railways/manual-search-register.md) |

Long reports were searched by keyword and the relevant pages were read. They were not read from cover to cover.

## Evidence confidence

```mermaid
flowchart TB
    H["HIGH<br/>GSM-R network and its suppliers<br/>ETCS contracts, ETCS L2 in use<br/>MMIC is a panel<br/>MMIC-1 and CR26 are TRAXX spare parts"]
    M["MEDIUM<br/>MESA 26 with MMIC-1 fitted in TRAXX<br/>Funkwerk products used in Israel<br/>GSM-R intended for voice<br/>NextCom subcontract"]
    L["LOW<br/>Panel seen by the owner is an MMIC<br/>LTE-R plan still alive"]
    N["NOT ESTABLISHED<br/>Cab radio contract<br/>Radio in fleets other than TRAXX<br/>Voice over GSM-R in service<br/>FRMCS plan"]
    H --- M --- L --- N
```

## Critical review

The review was done by the same session that wrote the documents. An independent reviewer should repeat it.

| Check | Result |
|---|---|
| Quotations against downloaded sources | 100 of the 130 entries have a stored quotation. 99 matched automatically. One (ISR-E010) was checked on the page image because the text layer is unreliable. The other 30 are tables, photographs and negative findings. |
| Broken links | See the link check below. Relative links are checked by the validator. |
| Duplicate sources | No duplicate URLs. Repeated press releases share an `independence_group`. |
| Missing dates | Undated pages are marked `n.d.` |
| Claims without evidence | IDs checked by [validate.py](validate.py). General textbook statements carry no ID. |
| Product identification | Claims rated one by one in [claim-register.csv](claim-register.csv) |
| Announcement versus deployment | Stage table in the timeline document |
| Supplier versus integrator | Motorola's integrator label is marked DERIVED |
| Generic versus Israeli | Separate columns throughout |
| Voice versus ETCS | EIRENE rule 16.4.1 used as the test |
| Outdated information | INDUSI status and forecasts are dated |
| Translation | Hebrew quotations kept in the original |
| Contradictions | Thirteen, listed in [open-questions.md](open-questions.md) |

### Link check, 25 December 2026, second pass

All 118 source links were requested.

- **103 answered normally.**
- **6 were never readable** and are marked in [sources.csv](sources.csv): the ISR tender page, an International Railway Journal article, a Funkwerk press release, two dead Funkwerk PDF links and a sale listing. They are not counted as reviewed.
- **9 were read earlier but refused this check:** six news articles (TheMarker, mako), one company site, and the ISR reports for 2014 and 2022 on the stock exchange file server, which answers irregularly.

### Diagrams

All Mermaid diagrams were rendered in a browser; the script reports errors. The new ones were also looked at.

### Corrections made during the work

- Figures from the reports for 2015-2018 were read from page images after the text layer was found to garble digits. The remaining cost in the 2018 report was corrected this way.
- The long-standing Hitachi signalling agreement and the 2018 ETCS trackside agreement were at first merged. They are now separate.
- The assumption "MMIC means MESA 26" was dropped after the 2009 brochure was found.
- **Second pass, main correction.** The first version said that ISR's tender 42246 does not mention Funkwerk and that no document names the panel. That was wrong: the tender uses the former name "HOERMANN" and lists an MMIC, a CR26 and a handset (ISR-E065) (ISR-E066) (ISR-E067). The first search looked for "Funkwerk" only. All affected pages were changed.
- One source link (S-NW-TELN15) had been recorded with a wrong ending and reported as dead. The page exists; the link is fixed.
