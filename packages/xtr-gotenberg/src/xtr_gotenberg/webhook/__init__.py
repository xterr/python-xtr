"""The webhooks Gotenberg delivers files to, configured once and named by builders.

A :class:`WebhookConfiguration` says where a file made later goes and where its events go;
a :class:`WebhookConfigurationRegistry` holds those an application configured, so a builder
asks for one by name rather than carry its URLs and credentials.
"""

from __future__ import annotations

from .webhook_configuration import WebhookConfiguration
from .webhook_configuration_registry import WebhookConfigurationRegistry
from .webhook_configuration_registry_interface import WebhookConfigurationRegistryInterface

__all__ = [
    "WebhookConfiguration",
    "WebhookConfigurationRegistry",
    "WebhookConfigurationRegistryInterface",
]
