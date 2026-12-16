"""Every error this library raises.

All of them derive from :class:`GotenbergError`, so one ``except`` catches anything making a
document through Gotenberg can go wrong with, and a narrower one handles a single cause.
"""

from __future__ import annotations

from .client_error import ClientError
from .gotenberg_error import GotenbergError
from .gotenberg_runtime_error import GotenbergRuntimeError
from .invalid_builder_configuration_error import InvalidBuilderConfigurationError
from .invalid_normalizer_error import InvalidNormalizerError
from .json_encoding_error import JsonEncodingError
from .logic_error import LogicError
from .missing_required_field_error import MissingRequiredFieldError
from .part_rendering_error import PartRenderingError
from .processor_error import ProcessorError
from .version_compatibility_error import VersionCompatibilityError
from .webhook_configuration_error import WebhookConfigurationError

__all__ = [
    "ClientError",
    "GotenbergError",
    "GotenbergRuntimeError",
    "InvalidBuilderConfigurationError",
    "InvalidNormalizerError",
    "JsonEncodingError",
    "LogicError",
    "MissingRequiredFieldError",
    "PartRenderingError",
    "ProcessorError",
    "VersionCompatibilityError",
    "WebhookConfigurationError",
]
