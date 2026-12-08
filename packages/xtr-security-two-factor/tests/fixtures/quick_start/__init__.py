"""The README's quick start, written as the application there writes it.

``config.py`` holds the two configuration functions of the quick start —
``security`` and ``two_factor`` — ``services.py`` the two stores the
application registers, and ``pages.py`` its pages. Only the user's password
hash differs: the README shows where it goes, ``users.py`` computes one.
"""

from __future__ import annotations
