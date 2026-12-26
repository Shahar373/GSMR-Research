"""python -m railproto.voice PAGE.html [--wav OWNER.wav]    python -m railproto.voice number DIGITS [--international]"""

import argparse
import sys
from pathlib import Path


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["number"]:
        from .numbering import parse

        p = argparse.ArgumentParser(prog="railproto.voice number")
        p.add_argument("digits")
        p.add_argument("--international", action="store_true")
        a = p.parse_args(args[1:])
        n = parse(a.digits, a.international)
        print(f"{n.digits}: {n.kind}")
        for x in n.parts:
            print(f"  {x.name:<20} {x.digits:<10} {x.meaning}  [{x.clause}]")
        for problem in n.problems:
            print(f"  PROBLEM: {problem}")
        return 0 if n.valid else 1
    p = argparse.ArgumentParser(prog="railproto.voice", description=__doc__)
    p.add_argument("page", type=Path)
    p.add_argument("--wav", type=Path, help="audio that you made or are entitled to use: mono, 16 bits, 8 kHz")
    a = p.parse_args(args)
    from .audio import read_wav
    from .report import build

    page = build(read_wav(a.wav), f"supplied by the owner ({a.wav.name})") if a.wav else build()
    a.page.write_text(page, encoding="utf-8")
    print(f"{a.page}: {len(page)} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
