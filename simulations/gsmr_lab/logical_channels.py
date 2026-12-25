"""Abstract model of how GSM logical channels are laid out on one time slot.

Tables of TS-100908 (3GPP TS 05.02 V8.11.0, Release 1999), clause 7, and the notification
channel position of TS-101503 (3GPP TS 04.18 V8.27.0), clause 10.5.2.32. The model only counts
frames: it neither builds nor reads bursts, blocks of coded bits or messages.
"""
from math import lcm

DOWN, UP = "D", "U"
ALL_TN = tuple(range(8))


def _run(*starts, n=4):
    """Blocks of n consecutive frames."""
    return [tuple(range(s, s + n)) for s in starts]


def _single(*frames):
    return [(f,) for f in frames]


FULL_RATE = tuple(f for f in range(26) if f not in (12, 25))
HALF_RATE = {0: (0, 2, 4, 6, 8, 10, 13, 15, 17, 19, 21, 23), 1: (1, 3, 5, 7, 9, 11, 14, 16, 18, 20, 22, 24)}
PACKET_BLOCKS = _run(0, 4, 8, 13, 17, 21, 26, 30, 34, 39, 43, 47)
PACKET_ACCESS = _single(*(f for f in range(52) if f not in (12, 25, 38, 51)))
CCCH_BLOCKS = _run(6, 12, 16, 22, 26, 32, 36, 42, 46)
SACCH_104 = (12, 38, 64, 90)
SACCH_ODD = (25, 51, 77, 103)
SDCCH8_UP = _run(15, 19, 23, 27, 31, 35, 39, 43)
SDCCH8_DOWN = _run(*range(0, 32, 4))


def sacch_frames(tn, sub=None):
    """SACCH/TF (sub None) or SACCH/TH block in the 104-multiframe (Table 1). The order is the interleaving order."""
    if sub is None:
        base, shift = (SACCH_ODD if tn % 2 else SACCH_104), tn // 2
    else:
        base, shift = (SACCH_ODD if sub else SACCH_104), tn // 2
    return base[shift:] + base[:shift]


def mapping(channel, sub, direction, tn, combined=False):
    """Return (repeat length in frames, blocks), or None if the channel does not exist there."""
    d = direction == DOWN
    if channel in ("TCH/F", "FACCH/F", "E-TCH/F", "E-IACCH/F", "E-FACCH/F"):
        return 26, [FULL_RATE]
    if channel in ("TCH/FD", "E-TCH/FD"):
        return (26, [FULL_RATE]) if d else None
    if channel in ("TCH/H", "FACCH/H"):
        return 26, [HALF_RATE[sub]]
    if channel == "SACCH/TF":
        return 104, [sacch_frames(tn)]
    if channel == "SACCH/TH":
        return 104, [sacch_frames(tn, sub)]
    if channel == "SACCH/M":
        return 104, [SACCH_104]
    if channel == "SACCH/MD":
        return (104, [SACCH_104]) if d else None
    if channel == "SACCH/CTS":
        return 104, [SACCH_104[tn // 2:] + SACCH_104[:tn // 2]]
    if channel == "FCCH":
        return (51, _single(0, 10, 20, 30, 40)) if d and tn == 0 else None
    if channel == "SCH":
        return (51, _single(1, 11, 21, 31, 41)) if d and tn == 0 else None
    if channel == "BCCH":
        return (51, _run(2)) if d and tn in (0, 2, 4, 6) else None
    if channel in ("PCH", "AGCH"):
        return (51, CCCH_BLOCKS[:3] if combined else CCCH_BLOCKS) if d and tn in (0, 2, 4, 6) else None
    if channel == "NCH":
        return (51, CCCH_BLOCKS[:3] if combined else CCCH_BLOCKS[:7]) if d and tn == 0 else None
    if channel == "RACH":
        if d or tn not in (0, 2, 4, 6):
            return None
        return 51, _single(*((4, 5, *range(14, 37), 45, 46) if combined else range(51)))
    if channel == "SDCCH/4":
        return 51, [(_run(22, 26, 32, 36) if d else _run(37, 41, 47, 0))[sub]]
    if channel == "SACCH/C4":
        return 102, [(_run(42, 46, 93, 97) if d else _run(57, 61, 6, 10))[sub]]
    if channel == "SDCCH/8":
        return 51, [(SDCCH8_DOWN if d else SDCCH8_UP)[sub]]
    if channel == "SACCH/C8":
        return 102, [(_run(32, 36, 40, 44, 83, 87, 91, 95) if d else _run(47, 51, 55, 59, 98, 0, 4, 8))[sub]]
    if channel == "CBCH":
        if not d or tn not in ((0,) if combined else (0, 1, 2, 3)):
            return None
        return 51, _run(32) if combined else _run(8)
    if channel in ("PDTCH/F", "PACCH/F"):
        return 52, PACKET_BLOCKS
    if channel in ("PDTCH/H", "PACCH/H"):
        return 52, [tuple(f + 26 * m for f in HALF_RATE[sub]) for m in (0, 1)]
    if channel in ("PBCCH", "CPBCCH"):
        return (52, _run(0, 13, 26, 39)) if d else None
    if channel == "PCCCH":  # PPCH and PNCH use B1 to B11, PAGCH B0 to B11; PRACH uplink
        return 52, PACKET_BLOCKS if d else PACKET_ACCESS
    if channel == "CPCCCH":
        return 52, PACKET_BLOCKS[1:] if d else PACKET_ACCESS
    if channel == "PTCCH/F":  # counts frames only; Table 6 interleaves the downlink over four of them
        return 416, _single(*range(12, 416, 26))
    if channel in ("CTSBCH", "CFCCH+CSCH"):
        return (52, _single(25, 51)) if d else None
    if channel == "CTSPCH":
        return (52, _run(2)) if d else None
    if channel == "CTSAGCH":
        return (52, _run(16, 20)) if d else None
    if channel == "CTSARCH":
        return None if d else (52, _single(*range(2, 16)))
    raise KeyError(channel)


def _all(channel, n):
    return [(channel, s) for s in range(n)]


CCCH = [("PCH", None), ("AGCH", None), ("NCH", None), ("RACH", None)]
PACKET = [("PDTCH/F", None), ("PACCH/F", None), ("PTCCH/F", None)]
# TS-100908, 6.4.1. Value: channels, permitted time slots.
COMBINATIONS = {
    "i": ([("TCH/F", None), ("FACCH/F", None), ("SACCH/TF", None)], ALL_TN),
    "ii": (_all("TCH/H", 2) + _all("FACCH/H", 2) + _all("SACCH/TH", 2), ALL_TN),
    "iii": (_all("TCH/H", 2) + _all("FACCH/H", 2) + _all("SACCH/TH", 2), ALL_TN),
    "iv": ([("FCCH", None), ("SCH", None), ("BCCH", None)] + CCCH, (0,)),
    "v": ([("FCCH", None), ("SCH", None), ("BCCH", None)] + CCCH + _all("SDCCH/4", 4) + _all("SACCH/C4", 4), (0,)),
    "vi": ([("BCCH", None)] + CCCH, (2, 4, 6)),
    "vii": (_all("SDCCH/8", 8) + _all("SACCH/C8", 8), ALL_TN),
    "viii": ([("TCH/F", None), ("FACCH/F", None), ("SACCH/M", None)], ALL_TN),
    "ix": ([("TCH/F", None), ("SACCH/M", None)], ALL_TN),
    "x": ([("TCH/FD", None), ("SACCH/MD", None)], ALL_TN),
    "xi": ([("PBCCH", None), ("PCCCH", None)] + PACKET, ALL_TN),
    "xii": ([("PCCCH", None)] + PACKET, ALL_TN),
    "xiii": (PACKET, ALL_TN),
    "xiv": ([("CTSBCH", None), ("CTSPCH", None), ("CTSARCH", None), ("CTSAGCH", None)], ALL_TN),
    "xv": ([("CTSPCH", None), ("CTSARCH", None), ("CTSAGCH", None)], ALL_TN),
    "xvi": ([("CTSBCH", None)], ALL_TN),
    "xvii": ([("CTSBCH", None), ("TCH/F", None), ("FACCH/F", None), ("SACCH/CTS", None)], ALL_TN),
    "xviii": ([("E-TCH/F", None), ("E-IACCH/F", None), ("E-FACCH/F", None), ("SACCH/TF", None)], ALL_TN),
    "xix": ([("E-TCH/F", None), ("E-IACCH/F", None), ("E-FACCH/F", None), ("SACCH/M", None)], ALL_TN),
    "xx": ([("E-TCH/F", None), ("E-IACCH/F", None), ("SACCH/M", None)], ALL_TN),
    "xxi": ([("E-TCH/FD", None), ("E-IACCH/F", None), ("SACCH/MD", None)], ALL_TN),
    "xxii": ([("CFCCH+CSCH", None), ("CPBCCH", None), ("CPCCCH", None)] + PACKET, (1, 3, 5, 7)),
    "xxiii": ([("CPCCCH", None)] + PACKET, (1, 3, 5, 7)),
    "xxiv": ([("TCH/H", 0), ("FACCH/H", 0), ("SACCH/TH", 0), ("PDTCH/H", 1), ("PACCH/H", 1)], ALL_TN),
}
# Channels that share the same frames by design: stealing, block-by-block sharing, or both.
SHARED = [{"TCH/F", "FACCH/F"}, {"TCH/H", "FACCH/H"}, {"E-TCH/F", "E-TCH/FD", "E-IACCH/F", "E-FACCH/F"}, {"PCH", "AGCH", "NCH"},
          {"PDTCH/F", "PACCH/F", "PBCCH", "PCCCH", "CPBCCH", "CPCCCH"}, {"PDTCH/H", "PACCH/H"}]


def group(channel, sub):
    """Name of the resource a channel uses. Channels of one group may use the same frame."""
    for i, s in enumerate(SHARED):
        if channel in s:
            return i, sub
    return channel, sub


def layout(combination, direction, tn):
    """Return (period, {frame: set of resource groups}) for one permitted combination."""
    channels, slots = COMBINATIONS[combination]
    if tn not in slots:
        raise ValueError(f"combination {combination} is not permitted on time slot {tn}")
    combined = combination == "v"
    maps = {(c, s): mapping(c, s, direction, tn, combined) for c, s in channels}
    maps = {key: m for key, m in maps.items() if m}
    period = lcm(*(m[0] for m in maps.values())) if maps else 1
    use = {f: set() for f in range(period)}
    for (c, s), (length, blocks) in maps.items():
        for start in range(0, period, length):
            for f in (f for b in blocks for f in b):
                use[start + f].add(group(c, s))
    return period, use


def idle_share(combination, direction, tn):
    """(idle frames, period). An idle frame carries no channel; on carrier C0 the base station sends a dummy burst."""
    period, use = layout(combination, direction, tn)
    return sum(not v for v in use.values()), period


# --- notification channel --------------------------------------------------
NCH_POSITIONS = [(count, first) for count in range(1, 8) for first in range(0, 8 - count)]


def nch_position(value, combined=False):
    """Decode NCH Position into (number of blocks, first block); None means 'no NCH' (TS-101503, 10.5.2.32)."""
    if value is None or not 0 <= value < len(NCH_POSITIONS):
        return None
    count, first = NCH_POSITIONS[value]
    return None if combined and value not in (0, 1, 7) else (count, first)


def paging_blocks(reserved, combined=False):
    """Paging blocks per 51-multiframe and CCCH (TS-100908, clause 7, Table 5)."""
    total, most = (3, 2) if combined else (9, 7)
    if not 0 <= reserved <= most:
        raise ValueError("BS_AG_BLKS_RES out of range")
    return total - reserved


def reserved_blocks_for(position):
    """Smallest BS_AG_BLKS_RES that puts the whole NCH inside the reserved blocks (TS-100908, 6.5.1 vii)."""
    count, first = position
    return count + first


def calls_per_notification(description="none", nln=True):
    """Calls that fit into one NOTIFICATION/NCH message of 20 octets (TS-101503, 9.1.21a, 10.5.2.22c)."""
    extra = {"none": 0, "not hopping": 24 + 1, "frequency short list": 24 + 2 + 64}[description]
    per_call = 1 + 36 + 1 + extra  # list flag, group call reference, description flag, description
    return (20 * 8 - (3 if nln else 1) - 1) // per_call
