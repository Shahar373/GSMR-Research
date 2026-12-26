# ADR-0006: Offline decoder for application data from declared fixtures

**Status:** ACCEPTED, 2026-12-25. It amends [ADR-0002](ADR-0002-synthetic-only.md), which otherwise stays in force.

**Decision of the owner:** "Yes, I accept ADR-0006 as currently proposed for the offline ETCS application-layer decoder." (2026-12-25). The text below is the accepted proposal, unchanged. The owner also asked that the offline scope be kept.

**Context.** The owner asked for a decoder that parses real ETCS application data from published conformance vectors and from fixtures made in the laboratory. ADR-0002 already allows published vectors and self-made input. It forbids a decoding chain for GSM logical channels and interfaces to radio hardware, sample files and captures. It says nothing about the application layer.

**Decision.**

1. The repository may contain a decoder for the plaintext application layer of ETCS [SUBSET-026-V360, 7 and 8]. It takes octets and a container type, and has no knowledge of any transport.
2. Input comes as a fixture that states its origin: `OFFICIAL_VECTOR`, `PUBLISHED_EXAMPLE` or `LAB_GENERATED`, with source and authorisation. There is no origin for recorded traffic. The loader refuses files without these statements.
3. Excerpts of published vectors may be committed if the publisher allows reproduction. The source is acknowledged, and changes are listed.
4. Point 5 of ADR-0002 (fictional identifiers) applies to laboratory fixtures. Published vectors keep their published test identifiers.

**Unchanged.** No GSM logical channel decoder, no EuroRadio safety layer and no keys, no balise or loop air gap, no hardware, no capture files, no network input, no live data.

**Limits of the declaration.** The declared origin is a statement by the user. A program cannot tell from the octets where they came from; the octets command therefore also asks for it. This is a safeguard against mistakes, not against intent. The effective barrier is that nothing in the repository turns a radio signal or a protected EuroRadio message into the input of this decoder.

**Consequences.** Results say that octets follow the implemented specification. They do not say that a train or an RBC would accept them: consistency checks with the train's state, linking, timing and safety code are outside the decoder.
