"""Templates rendered through one shared async Jinja environment.

Every active bundle contributes the templates it ships under its own name, and the
application overrides any of them from its own templates folder without touching the
package. Extensions add filters, functions, tests and tags; commands lint the templates
and show where each one is loaded from; compiled templates are cached between runs.
"""

from __future__ import annotations

__all__: list[str] = []
