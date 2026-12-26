# Fixture identity, scheme `fx1`

## Problem

The packaged files identify an example by `id`. The desktop application adds the position in the sorted list of all files.

- 11 ids occur twice: 1,077 entries, 1,066 ids.
- 46 contents occur at several published places: 1,020 distinct contents.
- A position changes when a file is added.
- Neither the id nor the position shows that the octets changed.

One identifier cannot solve all of this, because the same input and the same published place are different questions.

## Three identifiers

| Identifier | Question | Stable against | Changes when |
|---|---|---|---|
| Content id | Is it the same input? | Renaming, moving, new files | Container, octets, bit length or radio version change |
| Occurrence id | Is it the same published place or laboratory case? | Moving, new files, corrected octets | The source file is another one |
| Entry key | Which entry of which packaged file? | New files | The files are reorganised |

### Content id

`fx1-` and the first 32 hexadecimal digits, in lower case, of the SHA-256 of this ASCII text. Each line ends with LF.

```text
fx1
ETCS
<BALISE, LOOP or RADIO>
<session version for RADIO, "-" for BALISE and LOOP>
<bit length, decimal>
<octets, hexadecimal, upper case>
```

- A telegram carries its version in M_VERSION. A declared version does not affect the result, so it does not count (S16-018).
- Unused bits of the last octet must be 0, and the number of octets must fit the bit length. Other input is refused, so one message has one id.
- 32 digits are 128 bits. An accidental collision is not a practical concern. The id is not a protection against forgery.

Test vector: RADIO, version 2.1, 80 bits, `100280000BB8800C01C6`:

```text
fx1-d6cb29cfc3375134732f0a6ed5b4a2d4
```

### Occurrence id

- Published: `<document>/<file>@<first 12 digits of the SHA-256 of the source file>#<step>.<message>`
- Laboratory: `LAB/<id>`

Example: `SUBSET-076-6-3-V400/Subset-076-6-3_5170200_03_v400_SV21@828c3f643421#66.6`

The digest keeps two editions of a file with the same name apart.

### Entry key

`<file>::<id>`. An id is unique within its file today, and has to stay so. The key is for messages and debugging, not for storage.

## Rules

1. Join two runs by occurrence id. Then compare the content ids. If they differ, the input changed, and a changed result is not a regression of the decoder.
2. Two entries with the same occurrence id and content id are one case. Keep the copy with a recorded expectation.
3. The same occurrence id with different content is an error in the packaged files. It does not happen today.
4. Count results by occurrence, and state the number of distinct contents as well.
5. A changed definition needs a new scheme name, for instance `fx2`. Never change `fx1`.

## Check

`tests/test_s16_identity.py`. All identities with the duplicates and shared contents are in `data/identity-index.json` and `data/inventory.csv`.
