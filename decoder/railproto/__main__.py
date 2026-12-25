"""Command line: decode fixtures and self-made octets, offline.

    python -m railproto list FILE
    python -m railproto decode FILE [--id ID] [--json] [--lang he] [--bits]
    python -m railproto octets --container BALISE --origin LAB_GENERATED --source "bench test 4" 90000...
    python -m railproto replay FILE > session.jsonl
"""

from __future__ import annotations

import argparse
import sys

from .fixtures import FixtureError, Origin, decode_fixture, differences, load_file, load_fixture
from .model import Verdict
from .records import timeline
from .render import bitdump, hexdump, tree

EXIT = {Verdict.ACCEPTED: 0, Verdict.REJECTED: 1, Verdict.UNSUPPORTED: 3}


def show(f, args) -> int:
    r = decode_fixture(f)
    if args.json:
        print(r.to_json())
        return EXIT[r.verdict]
    print(f"{f.id}  origin {f.origin}  source {f.source.get('document')}  {f.note}".rstrip())
    print(hexdump(f.data))
    if args.bits:
        print(bitdump(f.data, f.bit_length))
    print(tree(r, args.lang))
    if f.origin == Origin.OFFICIAL_VECTOR and f.rows and r.verdict != Verdict.UNSUPPORTED:
        d = differences(r, f.rows)
        print("published rows: " + (f"all {len(f.rows)} equal" if not d else d[0]))
    return EXIT[r.verdict]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="railproto", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("list", "decode", "replay"):
        s = sub.add_parser(name)
        s.add_argument("file")
        if name == "decode":
            s.add_argument("--id")
    s = sub.add_parser("octets")
    s.add_argument("hex")
    s.add_argument("--container", required=True, choices=("BALISE", "LOOP", "RADIO"))
    s.add_argument("--origin", required=True, choices=[str(o) for o in Origin])
    s.add_argument("--source", required=True, help="where the octets come from")
    s.add_argument("--system-version", default="2.1")
    s.add_argument("--bit-length", type=int)
    for s in (sub.choices["decode"], s):
        s.add_argument("--json", action="store_true")
        s.add_argument("--bits", action="store_true")
        s.add_argument("--lang", choices=("en", "he"), default="en")
    args = p.parse_args(argv)
    try:
        if args.command == "octets":
            text = "".join(args.hex.split())
            octets = len(text) // 2
            return show(load_fixture({"id": "command-line", "plaintext": True, "authorisation": "declared on the command line", "origin": args.origin,
                                      "source": {"document": args.source}, "kind": args.container, "system_version": args.system_version,
                                      "bit_length": args.bit_length or octets * 8, "hex": text}), args)  # fmt: skip
        fixtures = load_file(args.file)
        if args.command == "list":
            for f in fixtures:
                print(f"{f.id}\t{f.kind}\t{f.origin}\t{decode_fixture(f).title}")
        elif args.command == "replay":
            for r in timeline(fixtures):
                print(r.to_json())
        else:
            chosen = [f for f in fixtures if args.id in (None, f.id)]
            if not chosen:
                raise FixtureError(f"no fixture {args.id}")
            return max([show(f, args) for f in chosen])
    except (OSError, ValueError) as e:
        print(f"railproto: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
