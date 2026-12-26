"""Offline comparison of already-decoded lab reports. No RF input or identifiers in output."""
import argparse
import csv
import json
import sys
from pathlib import Path

COLUMNS = ("case", "state", "mcc", "mnc", "lac", "cell_id")
LIMIT = 1000


def read(path):
    result = {}
    if not path.is_file() or path.stat().st_size > 256_000:
        raise ValueError("Expected a regular CSV up to 256000 bytes")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if tuple(next(rows, [])) != COLUMNS:
            raise ValueError("Expected " + ",".join(COLUMNS))
        for line, row in enumerate(rows, 2):
            if len(row) != len(COLUMNS) or line > LIMIT + 1:
                raise ValueError(f"Invalid row count or width at line {line}")
            case, state, *values = row
            if not case.isascii() or not case.isdecimal() or case in result:
                raise ValueError(f"Expected unique numeric case at line {line}")
            if state == "absent":
                if any(values):
                    raise ValueError(f"Unexpected values in absent case at line {line}")
            elif state == "present":
                if not all(v.isascii() and v.isdecimal() for v in values):
                    raise ValueError(f"Missing or nondecimal field at line {line}")
                if len(values[0]) != 3 or len(values[1]) not in (2, 3) or any(
                        len(v) > 5 or int(v) > 65535 for v in values[2:]):
                    raise ValueError(f"Field outside schema at line {line}")
                values[2:] = [str(int(v)) for v in values[2:]]
            else:
                raise ValueError(f"Expected present or absent at line {line}")
            result[case] = (state, *values)
    if not result:
        raise ValueError("Empty report")
    return result


def compare(expected, observed):
    if expected.samefile(observed):
        raise ValueError("Use separate reference and observation files")
    a, b = read(expected), read(observed)
    counts = {field: 0 for field in COLUMNS[1:]}
    matched = 0
    for key in a.keys() & b.keys():
        if a[key] == b[key]:
            matched += 1
        elif a[key][0] != b[key][0]:
            counts["state"] += 1
        else:
            for field, x, y in zip(COLUMNS[2:], a[key][1:], b[key][1:], strict=True):
                counts[field] += int(x != y)
    return {"schema": "lab-comparison/1", "expected": len(a), "observed": len(b),
            "matched": matched, "missing": len(a.keys() - b.keys()), "extra": len(b.keys() - a.keys()),
            "differences": counts, "equal": a == b}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("observation", type=Path)
    args = parser.parse_args()
    try:
        report = compare(args.reference, args.observation)
    except (OSError, csv.Error, UnicodeError):
        print("Unable to read the two CSV files", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["equal"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
