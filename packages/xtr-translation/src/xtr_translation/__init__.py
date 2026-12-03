"""Messages translated from catalogues, falling back through related locales.

An application keeps its texts out of its code: each message has an id, each locale a catalogue
of what the id reads as there, and the code asks a translator for the id in the locale at hand.
When the catalogue lacks the id, the translator looks in related locales before settling for the
id itself.
"""

from __future__ import annotations

__all__: list[str] = []
