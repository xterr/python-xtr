"""Templates rendered through one shared async Jinja environment.

Every active bundle contributes the templates it ships under its own name, and the
application overrides any of them from its own templates folder without touching the
package. Extensions add filters, functions, tests and tags; commands lint the templates
and show where each one is loaded from; compiled templates are cached between runs.
"""

from __future__ import annotations

from .app_variable import AppVariable
from .cache import SaltedFileSystemBytecodeCache, environment_salt
from .cache_warmer import TemplateCacheWarmer
from .decorator import as_jinja_filter, as_jinja_function, as_jinja_test
from .environment_factory import create_environment
from .environment_options import EnvironmentOptions
from .extension import AbstractExtension, AttributeExtension, ExtensionInterface
from .file_extension_escaping_strategy import FileExtensionEscapingStrategy
from .loader import FilesystemLoader
from .template_iterator import TemplateIterator
from .template_renderer import TemplateRenderer
from .template_renderer_interface import TemplateRendererInterface

__all__ = [
    "AbstractExtension",
    "AppVariable",
    "AttributeExtension",
    "EnvironmentOptions",
    "ExtensionInterface",
    "FileExtensionEscapingStrategy",
    "FilesystemLoader",
    "SaltedFileSystemBytecodeCache",
    "TemplateCacheWarmer",
    "TemplateIterator",
    "TemplateRenderer",
    "TemplateRendererInterface",
    "as_jinja_filter",
    "as_jinja_function",
    "as_jinja_test",
    "create_environment",
    "environment_salt",
]
