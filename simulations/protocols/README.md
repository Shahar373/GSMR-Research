# FERN laboratory

FERN is an **invented** protocol. Greenhouses report readings and order water. It exists to teach protocol validation, and its
encoding matches no real system. It is not a model of GSM, GSM-R, LAPDm, EuroRadio or ETCS, and passing its tests says nothing
about any of them.

The package takes no files, sockets, captures or radio input. A test enforces this with an import allow-list.

| Module | Shows |
|---|---|
| `model.py` | Declarative messages: typed, optional, conditional, repeated and nested elements |
| `codec.py` | Encoding, tolerant and strict decoding, versions, unknown elements |
| `issues.py` | Error codes with severity, path and octet offset |
| `segmentation.py` | Segmentation and bounded reassembly |
| `machine.py` | Table-driven state machines, with checks on the table |
| `link.py` | Stop-and-wait link over a channel with scripted faults |
| `report.py` | Structured JSON and the way back |
| `samples.py` | Artificial messages |

## Run

From the repository root:

```bash
PYTHONPATH=simulations/protocols python3 -m fernlab message
```

Other views are `damaged`, `link` and `states`. To run the tests:

```bash
python3 -m pytest tests/protocols
```

Python 3.10 or later and pytest are needed. There are no other dependencies.

The method behind the design is in [the methodology document](../../docs/protocols/10-protocol-lab-methodology.md).
