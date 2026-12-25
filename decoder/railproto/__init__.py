"""Offline analysis of railway protocol data: ETCS application layer and GSM-R voice service rules.

The package reads bytes that the caller already holds as plaintext. It has no radio, network, capture or
cryptographic interface, and it does not import a user interface toolkit.
"""

from .model import DecodeResult, Field, Issue, Severity, Verdict

__version__ = "0.1.0"
__all__ = ["DecodeResult", "Field", "Issue", "Severity", "Verdict", "__version__"]
