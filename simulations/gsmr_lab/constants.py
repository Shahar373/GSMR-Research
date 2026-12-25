"""Constants taken from the GSM radio specifications.

Catalogue IDs in the comments refer to standards/catalog.json.
"""
from fractions import Fraction

C = 299_792_458.0  # m/s
BOLTZMANN_DBM_HZ = -174.0  # thermal noise density at 290 K, rounded as in TR-101362

SYMBOL_RATE = Fraction(1_625_000, 6)  # symbols/s, TS-100959
SYMBOL_PERIOD = 1 / SYMBOL_RATE  # s
SYMBOLS_PER_SLOT = Fraction(625, 4)  # 156.25, TS-100908
SLOTS_PER_FRAME = 8
SLOT = SYMBOLS_PER_SLOT * SYMBOL_PERIOD  # 15/26 ms
FRAME = SLOTS_PER_FRAME * SLOT  # 60/13 ms
MULTIFRAME_26 = 26 * FRAME  # 120 ms
MULTIFRAME_51 = 51 * FRAME  # 3060/13 ms
SUPERFRAME = 26 * 51 * FRAME  # 6.12 s
HYPERFRAME = 2048 * SUPERFRAME
FN_MAX = 26 * 51 * 2048 - 1

CARRIER_SPACING = 200_000.0  # Hz
DUPLEX = 45e6  # Hz, 900 MHz bands
TA_MAX = 63  # symbols, TS-100912

# Burst fields in symbols, TS-100908
BURSTS = {
    "normal": {"tail": 3, "data1": 58, "training": 26, "data2": 58, "tail2": 3, "guard": Fraction(33, 4)},
    "frequency_correction": {"tail": 3, "fixed": 142, "tail2": 3, "guard": Fraction(33, 4)},
    "synchronisation": {"tail": 3, "data1": 39, "training": 64, "data2": 39, "tail2": 3, "guard": Fraction(33, 4)},
    "dummy": {"tail": 3, "mixed": 142, "tail2": 3, "guard": Fraction(33, 4)},
    "access": {"tail": 8, "training": 41, "data1": 36, "tail2": 3, "guard": Fraction(273, 4)},
}
