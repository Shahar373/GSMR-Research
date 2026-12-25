# Laboratory and validation methodology

The [laboratory](../../simulations/protocols/README.md) contains FERN, an **invented** protocol for greenhouses. Nothing in it is
taken from GSM, GSM-R or ETCS encodings. Its results say something about a *method*, and nothing about real networks (PDA-MET-003).

## Fictional and normative, side by side

The same design problem appears in both worlds. The solutions are different on purpose.

| Design problem | FERN (invented) | Where the real standards treat it |
|---|---|---|
| Optional information | A tag may be missing | Presence M, C, O (PDA-L3-012) |
| Unknown information | Top tag bit means "must understand"; others are kept and passed on | Comprehension required (PDA-L3-011), skippable elements (PDA-L3-010) |
| Faulty optional information | Dropped with a warning; rejected in strict mode | Treated as not present (PDA-L3-013) |
| Long messages | Numbered segments with a total | Segmentation with the M bit (PDA-L2-007) |
| Lost frames | Repeat, then report upwards | Repeat, then report upwards (PDA-L2-005) |

FERN uses 16-bit tags, 16-bit lengths, a 32-bit body length and a CRC-32. A FERN message cannot be mistaken for a railway message,
and the code has no input for external data.

## Structure of a FERN message

```mermaid
flowchart LR
    A["Magic: FERN"] --> B["Version: major, minor"] --> C["Message code"] --> D["Body length"] --> E["Elements: tag, length, value"] --> F["Checksum"]
```

## The method

### 1. Describe messages as data

One declaration drives encoder, decoder, report and tests. A rule written once cannot differ between encoder and decoder. The price:
an error in the declaration appears on both sides, and round-trip tests cannot see it. A test with **known bytes written by hand**
covers that gap.

### 2. Report errors precisely

Each finding has a code, a severity, a path and an octet position. Callers react to codes and people read the text. An error means
no message is delivered. A warning means a message is delivered and something was lost, which is always said.

### 3. Choose the tests by the question

| Question | Technique | In the laboratory |
|---|---|---|
| Does decode undo encode? | Round trip with random messages | 500 random messages, by bytes and by JSON |
| Is the encoding what was agreed? | Known bytes | One vector written by hand |
| Is damage detected? | Exhaustive small faults | Every single-bit error and every truncation of a sample |
| Does strange input crash it? | Mutation with a valid checksum | 4000 mutated bodies |
| Does it survive newer peers? | Version tests | Newer minor accepted, newer major rejected |
| Is the state table complete? | Table check | Unreachable states, dead ends, missing entries |
| Is behaviour right under faults? | All fault scripts up to a bound | 4^7 = 16 384 scripts of losses, corruptions and repeats |
| **Can the tests fail?** | Broken variants on purpose | Two faulty receivers and planted table gaps, all detected |

The last row matters most. A test that has never failed proves little.

### 4. Check properties, not examples

For the link, the properties are: messages arrive in order, none twice, and either everything arrives or the sender is told.

### 5. State what the tests do not show

- After a reported link failure, the sender cannot know whether the last frame arrived.
- The one-bit sequence number is safe only because the test channel never delays a frame past the next exchange.
- Unknown elements inside a group are dropped with a warning. Unknown elements at the top level are kept, but written at the end, so
  the round trip preserves the meaning and not always the byte order.
- The checksum finds accidental damage. It is no protection against a person.
- Exhaustive to length seven is not a proof for all lengths.

## The same method applied to the research

| Software idea | Applied to the register |
|---|---|
| Declared structure | A JSON Schema for entries |
| Error codes | Findings of the validator |
| Known vectors | Anchor phrases checked against the source text |
| Broken variants | A test for each rule with an entry that must fail |
| Round trip | Generated views compared with the source |

The citation check works on phrases and clauses. It shows that a phrase stands in the clause. It does not show that the paraphrase is
fair; that needs a reader.

## Reuse

1. Declare the messages. 2. Write a few known vectors by hand. 3. Add round trip, then mutation. 4. Put state behaviour in a table
and check the table. 5. Write down the properties, then test them under all small fault patterns. 6. Break the code and watch the
tests fail. 7. Record what remains untested.

Recorded results are in the [verification log](../../research/protocols/verification-log.md).
