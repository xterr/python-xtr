"""The configuration of the Gotenberg bundle."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final, final

from xtr_gotenberg.exception import LogicError, WebhookConfigurationError
from xtr_gotenberg.value_object import Version

from ._builder_defaults import builder_defaults
from ._option_checks import is_set
from .default_options_config import DefaultOptionsConfig
from .webhook_config import WebhookConfig

__all__ = ["GotenbergConfig"]

_WEBHOOK: Final = "webhook_configuration"


@final
@dataclass(frozen=True, slots=True)
class GotenbergConfig:
    """Where Gotenberg is reached, the webhooks it delivers to, and what every builder starts from.

    Buildable with no arguments: the zero-config path reaches Gotenberg through the scoped
    HTTP client ``gotenberg``, asks the server its version the first time a document is made,
    reads assets from the project's ``assets`` directory, and sets no default on any builder.

    ```python
    GotenbergConfig(
        webhooks={
            "billing": WebhookConfig(env("BILLING_WEBHOOK_URL"), env("BILLING_WEBHOOK_EVENTS_URL")),
        },
        default_options=DefaultOptionsConfig(
            pdf=PdfDefaultOptionsConfig(html=HtmlPdfOptionsConfig(landscape=True)),
        ),
    )
    ```

    Attributes:
        http_client: The scoped HTTP client Gotenberg is reached through, by name; its base
            URI is Gotenberg's.
        version: The Gotenberg version the server runs, such as ``"9.14.0"``, so it is never
            asked; ``None`` asks it once, the first time a document is made.
        assets_directory: The directories an asset named by a relative path is looked for in,
            in this order. A relative directory is read from the project directory.
        webhooks: The webhooks a builder names, each under its name.
        default_options: The defaults every builder starts from.
    """

    http_client: str = "gotenberg"
    version: str | None = None
    assets_directory: tuple[str, ...] = ("%kernel.project_dir%/assets",)
    webhooks: Mapping[str, WebhookConfig] = field(default_factory=dict[str, WebhookConfig])
    default_options: DefaultOptionsConfig = field(default_factory=DefaultOptionsConfig)

    def __post_init__(self) -> None:
        """Refuse a client without a name, a version Gotenberg never had, or an unknown webhook.

        Raises:
            LogicError: When ``http_client`` is empty.
            VersionCompatibilityError: When ``version`` is not a Gotenberg version.
            WebhookConfigurationError: When the default webhook, or one a builder's defaults
                name, is not among ``webhooks``.
        """
        if self.http_client == "":
            raise LogicError(
                "http_client must name the scoped HTTP client Gotenberg is reached through."
            )
        if is_set(self.version):
            _ = Version.parse(self.version)
        self._check_webhook(self.default_options.webhook, "default_options.webhook")
        for builder_class, defaults in builder_defaults(self.default_options).items():
            self._check_webhook(defaults.get(_WEBHOOK), f"the defaults of {builder_class.__name__}")

    def _check_webhook(self, name: object, named_by: str) -> None:
        """Refuse the name of a webhook ``webhooks`` does not hold.

        Args:
            name: The name given, if any; one read from the environment is checked once read.
            named_by: Where the name is given, for the error to point there.

        Raises:
            WebhookConfigurationError: When no webhook is configured under ``name``.
        """
        if isinstance(name, str) and is_set(name) and name not in self.webhooks:
            configured = ", ".join(map(repr, sorted(self.webhooks))) or "none"
            raise WebhookConfigurationError(
                f"No webhook is configured under {name!r}, named by {named_by}; the "
                f"configured ones: {configured}"
            )
