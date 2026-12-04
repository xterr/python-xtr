"""A JSON login answering its failures in the language the client asks for.

English, French and German are enabled and negotiated from ``Accept-Language``; the
application's own translations override the shipped German one.
"""

from __future__ import annotations
