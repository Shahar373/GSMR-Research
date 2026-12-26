# OnAir: architecture review

Session S8. Read-only review of the public source code of OnAir SDR and of its documentation. OnAir was not built, installed or run, no radio was used, and nothing was changed upstream.

## What was reviewed

| Item | Value |
|---|---|
| Repository | [adswill/OnAir-SDR](https://github.com/adswill/OnAir-SDR), branch `main` |
| **Commit reviewed** | `d411bcfdc2e2cef0ca376d21c677d8a267a1b671`, 2026-12-24 |
| Nearest release | v5.7 (`f24eb8c2960a30ad82a74895af19603a7c5fc0ee`), published 2026-12-23. The reviewed commit differs from it only in `README.md` and one picture, so the findings hold for the 5.7 source |
| Desktop application compared | GSMR Analyzer (session S6), branch `feature/desktop-analyzer-v0.1`, commit `5e289583a8231b47c0c1e8a14a2bbf7a89513b80` |
| Foundation | `research/phase-0-2-foundation`, commit `a29468d` |

All links to code below are fixed to these commits. OnAir changes quickly (tags v5.0 to v5.7 exist), so every statement here must be checked again for a later version.

**Labels used in these documents**

| Label | Meaning |
|---|---|
| **CODE** | Read in the source code at the reviewed commit |
| **DOC** | Stated by the OnAir documentation; not checked in code or by a test |
| **TESTED** | A small part was compiled or run in this session, with fictional input |
| **ASSUMED** | Our inference. Not confirmed |

OnAir's documentation describes software. It is not evidence about GSM-R, and no statement about GSM-R in this repository may rest on it.

## Summary

| Topic | Finding | Label |
|---|---|---|
| Languages | C++20 for receivers and the window, Rust for protocol and file layers; Objective-C++ for macOS; Kotlin (Android); JavaScript (browser page); Python (developer tools) | CODE |
| Size | About 5,000 `.cpp`, 2,550 `.h` and 255 `.rs` files are tracked, tests and third-party code included | CODE |
| Build system | CMake 3.20 or later, a C++20 compiler and Cargo. Rust is required | [CODE](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/ARCHITECTURE.md#L51) |
| Structure | Receiver library `core/` without any window code, graphical application `app/`, command-line tools `tools/`, headless server `server/` | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/ARCHITECTURE.md#L3) |
| Licence | GPL-3.0-or-later with an added attribution term | [licensing review](licensing-review.md) |

## Structure

```mermaid
flowchart LR
    SRC["Sources<br/>radio drivers, network radios,<br/>recordings, built-in test signal"] --> ENG["Engine<br/>one analysis thread"]
    ENG --> RX["Receiver of the chosen mode"]
    RX --> TEL["Telemetry snapshot<br/>one C++ struct per mode"]
    TEL --> UI["Desktop window<br/>Dear ImGui"]
    TEL --> SRV["onair-server<br/>browser panel"]
    TEL --> API["Remote API<br/>common values"]
    UI --> EXP["Save results<br/>CSV, JSON"]
    RX --> EV["Automation events<br/>some modes only"]
    EV --> OUT["MQTT, webhook,<br/>JSON lines, action plugins"]
```

This picture is ours, drawn from the code and [ARCHITECTURE.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/ARCHITECTURE.md). The important point for integration is where the arrows start: **each output taps the program at a different place, so the outputs do not carry the same data.** For GSM-R the difference is large; see [integration feasibility](integration-feasibility.md).

### Hardware abstraction

A source class delivers complex samples; the receivers do not know where they come from. Behind it are native drivers, SoapySDR as an optional layer, network radios, recordings and a synthetic signal ([ARCHITECTURE.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/ARCHITECTURE.md#L15)). Vendor libraries are mostly loaded at run time from the user's own installation and are not shipped.

### SDRplay RSP family

| Point | Finding | Label |
|---|---|---|
| Access | Native driver over the SDRplay Hardware API 3.x. The user installs the API; OnAir does not ship it, because its licence forbids redistribution | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/THIRD_PARTY.md#L116) |
| Models named | RSP1, RSP1A, RSP1B, RSP2, RSPduo, RSPdx, RSPdx-R2 | [CODE](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/src/source/source_sdrplay.cpp#L162-L168) |
| Tested on hardware | RSPduo: streaming at 10 MS/s, and FM with RDS on Windows, are reported as tested | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/RADIOS.md#L18) |
| Other models | "Should work"; no hardware test of them was found. AGC and low-IF settings were tested only against a simulated API | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/RADIOS.md#L47) |
| RSPduo limits | One tuner at a time, 62.5 kS/s to 10 MS/s | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/DEVICES.md#L55-L58) |

This table answers the question that was asked. The project has no radio input and [ADR-0002](../decisions/ADR-0002-synthetic-only.md) excludes one, so none of it is a dependency of GSMR Analyzer.

### Data presentation

The window is drawn with Dear ImGui and OnAir's own plotting code. Each mode has its own hand-written screens in `app/<mode>/`. The browser page works differently: a script reads the C++ structs and generates a JSON writer and a description of every field (name, kind, label, unit), and a few general components draw all modes ([WEB-SCHEMA-3.9.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/WEB-SCHEMA-3.9.md)).

The second idea is worth knowing: **describe the fields once and let the screens follow.** GSMR Analyzer can apply the principle with its own code; see [desktop options](desktop-integration-options.md).

The interface has 14 translation files. There is none for Hebrew.

## Windows

| Point | Finding | Label |
|---|---|---|
| Versions | Windows 10 and 11, 64-bit | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/INSTALL.md#L10) |
| Packages of v5.7 | `OnAir-5.7-windows-x64-setup.exe` and `.zip`, each shown as 190 MB, plus `SHA256SUMS` | Release page, read 2026-12-25 |
| Code signing | Not signed | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/INSTALL.md#L10) |
| Contents | The application, command-line tools, the Wireshark helper; in the cross-compiled package also `onair-server.exe` | [CODE](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/tools/package/make_windows_cross.sh#L42) |
| Build | MSYS2 (UCRT64) with GCC, or cross-compiled with MinGW | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/BUILD.md) |

**Processor requirement: the sources disagree.** The installation page says that AVX2 is needed. The build option says that releases must keep it off and choose the fast code at run time ([CMakeLists.txt](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/CMakeLists.txt#L103), [BUILD.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/BUILD.md#L29)). [ARCHITECTURE.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/ARCHITECTURE.md#L82) says that there is no run-time choice. We could not settle this without testing the release on an old processor.

## Extension mechanisms

| Mechanism | What an extension receives | State on Windows | Label |
|---|---|---|---|
| Plugin, kind `mode` or `source` | Radio samples of the tuned channel | Works inside the OnAir process only | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/plugins.md#L23) |
| Plugin, kind `action` | Automation events of other modes | Same | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/plugins.md#L25) |
| Automation rules, Lua, webhook | Automation events | Available | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/PLUGIN-SDK.md) |
| Remote API, HTTP and WebSocket | Status, common receiver values, spectrum, events; control | Available, off by default, local only by default | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/REMOTE-API.md) |
| Assistant interface (MCP) | The same control surface | Available, off by default | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/MCP.md) |
| MQTT, saved message files | Automation events | Available, off by default | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/INTEGRATIONS.md) |
| Browser panel of `onair-server` | All public fields of the mode's struct | Available in the server, not in the window | [CODE](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/server/app/webapp.cpp) |
| Wireshark output | Decoded blocks as pcapng or GSMTAP | Available, off by default | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/WIRESHARK-3.8.md) |

There is also a compile-time hook called `ONAIR_HAS_EXT` ([extension.h](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/app/ext/extension.h)). It is internal, undocumented for outsiders and empty in the public build. It is not an interface for us.

The plugin interface is a small C interface, version 1, in a header released to the public domain (CC0). Its documentation calls this interface stable. The remote API carries a version number in its path (`/api/v1/`), but no promise of compatibility was found for it. The security limits are stated openly: a plugin has the rights of the program, a crash takes the program down, and the separate helper process [does not exist on Windows yet](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/plugins.md#L152).

## Documentation quality

The documentation is extensive (about 490 pages in `docs/`) and often candid about what was not tested. Three weaknesses matter here:

1. Many pages are dated work notes of one version, for example `CELL-3.9.md`. Later behaviour is found only in change logs or code.
2. Pages contradict each other, as in the processor question above and in the GSM-R test status in [documented capabilities](documented-capabilities.md#how-far-the-gsm-r-mode-was-tested).
3. The columns of the GSM-R export are not documented. They were found only in code.

## Limits of this review

- Source code and documentation were read selectively: the build, source, engine, export, remote API, server, plugin, capture and GSM-R parts. It is not a code audit.
- Nothing about performance, stability or correctness of OnAir was measured.
- Only a shallow copy of the reviewed commit and the v5.7 tag were read, so development history was not analysed.
