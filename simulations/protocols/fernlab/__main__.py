"""Demonstration with built-in artificial messages.  Takes no external input by design."""

from __future__ import annotations

import argparse

from . import decode, encode
from .link import Channel, Fault, Link
from .machine import LINK
from .report import to_json
from .samples import SAMPLES
from .segmentation import Reassembler, Segment, split


def main() -> None:
    parser = argparse.ArgumentParser(prog="fernlab", description=__doc__)
    parser.add_argument("show", choices=["message", "damaged", "link", "states"])
    show = parser.parse_args().show
    wire = encode(SAMPLES["report"])
    if show == "message":
        print(to_json(decode(wire)))
    elif show == "damaged":
        print(to_json(decode(wire[:-9] + b"?" + wire[-8:])))
    elif show == "states":
        print(LINK.mermaid())
    else:
        # One frame lost, one damaged, one repeated: the message still arrives once.
        link = Link(Channel([Fault.NONE, Fault.NONE, Fault.LOSE, Fault.CORRUPT, Fault.REPEAT]))
        link.open()
        parts = split(wire, transfer=1, size=40)
        for part in parts:
            link.send(part.data)
        link.close()
        joined = Reassembler()
        out = [joined.add(Segment(1, i, len(parts), d)) for i, d in enumerate(link.receiver.delivered)][-1]
        print(f"{len(wire)} octets in {len(parts)} segments, {link.channel.sent} frames, intact: {out == wire}")


if __name__ == "__main__":
    main()
