"""The integration of xtr-jinja with xtr-dependency-injection.

List :class:`JinjaBundle` in the application's bundles and configure it with a
:class:`JinjaConfig`. A service becomes an extension of the environment when it carries
:data:`EXTENSION_TAG` — a subclass of :class:`~xtr_jinja.AbstractExtension` does without being
told — and a loader of it when it carries :data:`LOADER_TAG`.
"""

from __future__ import annotations

from .attribute_extension_pass import ATTRIBUTE_EXTENSION_TAG, AttributeExtensionPass
from .environment_pass import EXTENSION_TAG, EnvironmentPass
from .jinja_bundle import JinjaBundle
from .jinja_config import JinjaConfig
from .loader_pass import LOADER_TAG, LoaderPass

__all__ = [
    "ATTRIBUTE_EXTENSION_TAG",
    "EXTENSION_TAG",
    "LOADER_TAG",
    "AttributeExtensionPass",
    "EnvironmentPass",
    "JinjaBundle",
    "JinjaConfig",
    "LoaderPass",
]
