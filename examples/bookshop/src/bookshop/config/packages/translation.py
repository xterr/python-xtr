"""How the application translates its messages.

The catalogues are read from ``<project>/translations``, then from every active bundle's own
``translations`` directory before it; the locale is the request's, set on the http kernel's
configuration. A parameter every message can use, and the directories ``translation:extract``
searches, are set like this:

```python
TranslationConfig(
    fallbacks=("en",),
    code_paths=("%kernel.project_dir%/src",),
    globals={"%%site%%": "Bookshop"},  # doubled: one % names a container parameter
)
```
"""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_translation.bundle import TranslationConfig

__all__ = ["translation"]


@configure
def translation() -> TranslationConfig:
    """The project's translations, English as the last fallback, the source searched for ids."""
    return TranslationConfig(fallbacks=("en",), code_paths=("%kernel.project_dir%/src",))
