# Source holdings and missing documents

Three things are kept apart here:

| Term | Meaning |
|---|---|
| **Owner-held** | The project owner reported on 2026-12-25 having a local copy. S3 has not seen that file |
| **Inspected** | S3 opened a public copy and read the parts named. Nothing is claimed about other parts |
| **Verified** | A clause is cited in the [evidence register](../../requirements/protocols/evidence-register.md) and its phrase was found there |

Being owner-held never makes a statement verified. Only inspection does.

## Owner-held documents

A public copy of the same edition was found for each of the seven, so all seven could be inspected in part.

| Document | Edition | Owner-held | What S3 read | Clauses cited in the register |
|---|---|---|---|---|
| [F 12 T 6003](https://www.era.europa.eu/system/files/2023-09/index076_-_morane_f12t6003_v4.pdf) | 4 | Reported | Whole document (9 pages) | 4 |
| [E 12 T 6001](https://www.era.europa.eu/system/files/2023-09/index072_-_morane_e12t6001_v51.pdf) | 5.1 | Reported | Clauses 1 to 4.2.1 and 6.1.1 | 3, 6.1.1 |
| [EIRENE FRS](https://www.era.europa.eu/system/files/2023-09/index032_-_EIRENE_FRS_v810.pdf) | 8.1.0 | Reported | Cited clauses | 2.5.2, 3.4.2, 14.1.3, 10.4.5, 13.2.1, 3.5.6, 2.4.6, 13.1.4, 11.2.1.1, 3.4.1, 13.2.2.7, 4.2.1, 4.2.2, 4.2.4 |
| [O-3001-1 Cab Radio](https://www.era.europa.eu/sites/default/files/2026-01/index59_o-3001-1_cab%20radio_2.0.0_cl.pdf) | 2.0.0 | Reported | Purpose and contents list | 1.1 |
| [O-3001-4 Network](https://www.era.europa.eu/sites/default/files/2026-01/index62_o-3001-4_network_2.0.0_cl.pdf) | 2.0.0 | Reported | Clauses 1 to 3.1.1 in part, 5.1 | 5.1 |
| [O-3001-3 SIM](https://www.era.europa.eu/system/files/2022-11/o-3001-3_sim_1.1.0.pdf) | 1.1.0 | Reported | Purpose, references and contents list | 1.1, 1.3 |
| [FRMCS SRS AT-7800](https://uic.org/media-files/spip/documents/uic_frmcs_srs_at-7800_v2.1_0.pdf) | 2.1.0 | Reported | Clauses 4.4, 9, 10.1 in part, 24.2.6 | 10.1.5.1, 24.2.6.3.2, 24.2.6.3.0, 4.4.2, 10.1.4.2 |

To confirm that a local file is the edition inspected here, compare its SHA-256 with this list. A different value does not mean a
wrong document: publishers re-issue files. It means the comparison has to be made by content.

| Document | SHA-256 of the copy S3 read |
|---|---|
| F 12 T 6003 v4 | `48562bac2f539c98aea8be24593642bf76c21e3f15c961abfd5791a6dcbbf3ce` |
| E 12 T 6001 v5.1 | `076c6b715667b9140c13db8ddd992e2960819b5234f30de7f29ab55860db9540` |
| EIRENE FRS v8.1.0 | `36bfc0a025356b074a9486ca1b192d6388f4f33d325359461d1fb778cf5b2f4c` |
| O-3001-1 Cab Radio v2.0.0 | `117c0a33165e773cd9f7d0ff598981772550a6b5b5f190260b8c852a7d4ea340` |
| O-3001-4 Network v2.0.0 | `0a239681d959bd8be33b0add6e332e329b9866e7049f1074cc7d06c00a204882` |
| O-3001-3 SIM v1.1.0 | `53d5e46cae21fcaa4b0c6a336398a47e1f55fc25893ebc0187cdbd0145e147ff` |
| FRMCS SRS AT-7800 v2.1.0 | `7308bfacea3fd5b197469b40ebef548d90d15c5942167c3a043bfc55a66f9bb8` |

Two related documents were found on the way: O-3001-5 v1.0.0, the cross reference table, and
[O-3001-3 v2.0.0](https://www.era.europa.eu/sites/default/files/2026-01/index61_o-3001-3_sim_2.0.0_cl.pdf). **The owner-held SIM specification v1.1.0 is not the newest edition**: it refers to
EIRENE SRS 16.0.0, while v2.0.0 refers to 16.1.0 (PDA-REL-013).

## Still missing

| Document | State | Effect |
|---|---|---|
| CCS TSI legal text, Regulation (EU) 2023/1695 | Not obtained | Legal force is known only from the ERA page (PDA-REL-005) |
| EN 50159 | Not obtained; commercial standard | No mapping of EuroRadio to its threat list (PDA-SEC-009) |

## Changes to this register

| Date | Change |
|---|---|
| 2026-12-25 | F 12 T 6003 v4 and FRMCS SRS v2.1.0 moved from missing to inspected in part. Earlier downloads had returned error pages |
| 2026-12-25 | E 12 T 6001 v5.1 had been catalogued as text held, but no clause had been read or cited. Now read in part |
| 2026-12-25 | O-3001-1, O-3001-3, O-3001-4 and O-3001-5 added |

The foundation session keeps its own list in
[inaccessible-specs.md](../../docs/00-foundation/inaccessible-specs.md). It was not changed; the differences are in the
[handoff](../../docs/protocols/14-integration-handoff.md).
