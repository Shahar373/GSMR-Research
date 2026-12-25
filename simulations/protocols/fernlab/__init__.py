"""FERN: a fictional protocol for learning protocol validation.

Everything here is invented.  Stations are greenhouses, messages order water for
flower beds, and the encoding matches no real system.  Nothing in this package
describes GSM, GSM-R, ETCS or any other deployed protocol.  The package accepts
no captures, files, sockets or radio input.
"""

from .codec import DecodeResult, decode, encode
from .issues import FernError, Issue, Severity
from .model import MESSAGES, Message, Unknown, Version

__all__ = [
    "MESSAGES", "DecodeResult", "FernError", "Issue", "Message", "Severity", "Unknown", "Version", "decode", "encode",
]  # fmt: skip
