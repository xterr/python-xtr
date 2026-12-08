"""The second step's bundle under each persistence an application may choose, one environment each.

``services.py`` registers the application's own stores, in the environments
that name them; ``config.py`` names a persistence per environment. The default
environment names none, so every store refuses.
"""

from __future__ import annotations
