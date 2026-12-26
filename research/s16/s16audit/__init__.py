"""Independent offline conformance audit of the ETCS application-layer decoder (session S16).

Only ``s16audit.adapter`` imports the decoder under test. Every other module works without it, and a test enforces that.
Input is limited to the fixtures packaged with the repository.
"""
