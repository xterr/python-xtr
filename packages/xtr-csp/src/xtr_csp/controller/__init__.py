"""The controller answering the violation reports browsers post."""

from __future__ import annotations

from .content_security_policy_controller import LOG_CHANNEL, ContentSecurityPolicyController

__all__ = ["LOG_CHANNEL", "ContentSecurityPolicyController"]
