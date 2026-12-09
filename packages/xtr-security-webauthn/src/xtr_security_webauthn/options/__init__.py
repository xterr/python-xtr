"""The options a ceremony hands the browser, made from named profiles.

A :class:`CreationProfileConfig` says how a registration's options are made, a
:class:`RequestProfileConfig` how a sign-in's are; a
:class:`PublicKeyCredentialCreationOptionsFactory` and a
:class:`PublicKeyCredentialRequestOptionsFactory` make them from the profile a
firewall names — each with a challenge of its own — and announce them.
"""

from __future__ import annotations

from .creation_profile_config import CreationProfileConfig
from .public_key_credential_creation_options_factory import (
    PublicKeyCredentialCreationOptionsFactory,
)
from .public_key_credential_request_options_factory import (
    PublicKeyCredentialRequestOptionsFactory,
)
from .request_profile_config import RequestProfileConfig

__all__ = [
    "CreationProfileConfig",
    "PublicKeyCredentialCreationOptionsFactory",
    "PublicKeyCredentialRequestOptionsFactory",
    "RequestProfileConfig",
]
