# ADR-0008 • Public broadcast information in an isolated lab

**Status** Accepted by the project owner on 2026-12-26. The owner reports an authorized laboratory signal source. This records project scope, not a hardware test or a legal certification.

**Decision** Narrow exception to ADR-0002 items 1–4 for the RSP1B and the authorized laboratory source only. The S18 measurement path remains governed by ADR-0007. A separate lab path may evaluate public GSM-R broadcast system information. This does not authorize operational networks, monitoring subscribers, user traffic, voice, private signalling, keys, decryption or transmission. Keep ETCS examples, call scenarios and audio separate. Do not persist IQ or commit real observations. Use fictional identifiers in tests.

**Evidence** Report the origin of each observation independently. A generator reference is an expected value, not proof that a receiver recovered it. An amplitude peak is not a decoded cell. A generic GSM broadcast by itself does not establish a railway deployment.

**Acceptance** Compare receiver results to independently supplied lab reference values. Include source off, a changed test identity and stale-data expiry. Report mismatches and missing observations. Record which checks used physical equipment. The desktop 0.7.2 preview contains no live GSM-R broadcast receiver.
