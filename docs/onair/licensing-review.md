# Licensing review

**This is not legal advice.** It records what the licence texts and the upstream notices say, and which questions need a lawyer. Read at commit `d411bcf`.

## Upstream licence

| Item | Finding |
|---|---|
| OnAir source code | GPL-3.0-or-later ([LICENSE](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/LICENSE), [REUSE.toml](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/REUSE.toml)) |
| Added term under section 7(b) | A work that contains covered code must keep the notices and show "Based on OnAir by Kristijonas Adomaitis - https://on-air.dev" and a credit to the contributors ([ADDITIONAL-TERMS.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/ADDITIONAL-TERMS.md)) |
| Name and logo | Not licensed by the GPL. "Works with OnAir" in plain text is allowed; using the name or logo for one's own product needs permission ([TRADEMARKS.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/TRADEMARKS.md)) |
| Plugin header | Public domain, CC0-1.0 ([onair_plugin.h](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/sdk/include/onair_plugin.h#L15)) |
| Contributions | Under the same licence, with a sign-off, no transfer of copyright ([CONTRIBUTING.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/CONTRIBUTING.md#L34)) |
| Enforcement | The project says that it scans public code for copies, asks for correction first and then files takedown requests ([NOTICE.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/NOTICE.md)) |

`NOTICE.md` and `TRADEMARKS.md` begin with the remark "DRAFT for review by the owner's lawyer". They may change.

## Relevant dependencies

| Dependency | Licence according to OnAir | In the Windows package | Matters to us if |
|---|---|---|---|
| Dear ImGui | MIT | Compiled in | we redistribute OnAir |
| FFmpeg 8.0, reduced build | LGPL-2.1-or-later | Separate libraries | same; format patents are left to the user |
| codec2 | LGPL-2.1 | Separate library | same |
| Hamlib | LGPL-2.1-or-later | Usually loaded from the user's installation | same |
| OpenSSL 3 | Apache-2.0 | Linked in | same |
| Fonts (Inter, JetBrains Mono, Noto Sans CJK) | OFL-1.1 | Embedded | same |
| SDRplay API | Proprietary, redistribution forbidden | **Not included** | we must never ship it |
| Radio vendor libraries | Various | Mostly loaded from the user's installation | same |

Sources: [THIRD_PARTY.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/THIRD_PARTY.md), [LICENSE-NOTICES-BINARIES.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/LICENSE-NOTICES-BINARIES.md). The table repeats upstream statements. The contents of the release packages were not inspected.

## What each way of working means

| Way | Consequence | Assessment |
|---|---|---|
| **Fork** | Allowed. The fork stays GPL-3.0-or-later, keeps all notices and the attribution, states its changes, and needs another name and logo. We would also take over a very large code base | Not recommended |
| **Redistribute modified binaries** | As for a fork, and the complete corresponding source of exactly that build must be offered ([section 6](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/LICENSE#L245)), together with the duties of every bundled library | Not recommended |
| **Redistribute unmodified binaries** | Allowed under the name OnAir. The source and notice duties still apply. Section 5 allows separate programs side by side on one medium as an "aggregate" ([text](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/LICENSE#L235-L243)) | Not needed: link to the official download |
| **Copy source code into our repository** | The combined work must be distributed under GPL-3.0-or-later with the attribution. It would fix the licence of the whole application | **Do not do it.** This includes tables, field texts, tests and translated code |
| **Independent applications** | Two programs that share no code do not become one work because a user has both | No obligation expected |
| **File interchange** | Section 2 says that the output of a program is covered only if the output, by its content, is itself a covered work ([text](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/LICENSE#L159-L161)). A table of cell values contains no OnAir code | Low risk |
| **HTTP between separate programs** | No code is shared. Usually seen as separate works; close coupling can weaken the argument | Low risk, needs a check if ever chosen |
| **Plugin with only the C header** | Upstream states its intention that such a plugin is a separate work with a free choice of licence ([plugins.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/plugins.md#L178-L193)) | Helpful, but a statement of intention, not a judgment. Contributors besides the main author also hold copyright |
| **Plugin that uses other OnAir headers** | Upstream considers it a derivative work under the GPL | Avoid |

## Keeping the applications legally separate

1. No OnAir code, text, table, icon or screenshot in this repository. **This branch contains none**: it names files, column names and short quotations, and links to them.
2. Definitions of fields come from the standards, not from OnAir. That is also the evidence rule of this project.
3. If an importer is ever written, write it from the documented columns and invented examples. Do not translate the exporter.
4. In texts, write "works with files saved by OnAir". Do not suggest a partnership, and do not use the logo.
5. Do not ship OnAir or the SDRplay API with GSMR Analyzer.

A developer who has read the GPL source can still write independent code, but a record of what was used helps. This review is such a record: the author read the GSM-R screen, structures and exporter.

## Questions for further review

| No. | Question | Who | When |
|---|---|---|---|
| L1 | **This repository is public and has no licence file.** Without one, others get no clear right to use the work, and combining it with GPL code cannot even be assessed | Owner | Now; independent of OnAir |
| L2 | Which licence should GSMR Analyzer have? S6 already meets the LGPL duties for Qt separately | Owner | Before a public release |
| L3 | Is the added attribution term valid as written, in particular the requirement to list contributors? | Lawyer | Only if code were reused |
| L4 | Upstream names open points: a wrong licence header in codec2, the terms of a firmware image, parts with unknown licence. The list it refers to, `docs/LICENCE-OPEN-ITEMS.md`, is **missing at the reviewed commit** ([reference](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/THIRD_PARTY.md#L289)) | Lawyer | Only if OnAir were redistributed |
| L5 | Do the patent rules for video, audio and speech formats affect a redistributor? | Lawyer | Same |
| L6 | May data received from a railway network be stored or published at all, under national radio, communications and security law? A software licence does not answer this | Lawyer | Before any discussion of real data; excluded today by the project rules |

## Not verified

The explanations of the Free Software Foundation (GPL FAQ) could not be read: the server returned an error on each attempt. The assessments above rest on the licence text and on the upstream notices.
