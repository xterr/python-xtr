"""What the passkey bundle is configured with."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the value
# types cannot hide under TYPE_CHECKING.
from collections.abc import (
    Mapping,  # noqa: TC003 -- a bundle config: its annotations are read at runtime
)
from dataclasses import dataclass, field

from xtr_dependency_injection.config.env_placeholder import env_placeholders_in

from xtr_security_webauthn.aaguid_name_provider_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    AaguidNameProviderInterface,
)
from xtr_security_webauthn.alternative_sign_in_checker_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    AlternativeSignInCheckerInterface,
)
from xtr_security_webauthn.ceremony_step._trust_path import read_trust_anchors
from xtr_security_webauthn.ceremony_step.top_origin_validator_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    TopOriginValidatorInterface,
)
from xtr_security_webauthn.counter.counter_checker_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    CounterCheckerInterface,
)
from xtr_security_webauthn.options.creation_profile_config import CreationProfileConfig
from xtr_security_webauthn.options.request_profile_config import RequestProfileConfig

from ._origins import refuse_origins_outside
from .credential_record_config import CredentialRecordConfig
from .options_storage_configs import CacheOptionsStorageConfig, SessionOptionsStorageConfig
from .persistence_configs import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from .user_entity_config import UserEntityConfig

__all__ = ["WebauthnConfig"]


def _creation_profiles() -> dict[str, CreationProfileConfig]:
    return {"default": CreationProfileConfig()}


def _request_profiles() -> dict[str, RequestProfileConfig]:
    return {"default": RequestProfileConfig()}


@dataclass(frozen=True, slots=True)
class WebauthnConfig:
    """Configures passkeys for every firewall signing users in with one.

    Builds with no argument: the relying party id is asked for the first time
    a ceremony needs it, and the stores the first time one is asked for, each
    refusal naming its setting.

    Attributes:
        rp_id: The relying party id — the site's domain — every passkey is
            made for.
        rp_name: The name a browser shows for the site; the id when empty.
        allowed_origins: The origins a ceremony may run on, each lying under
            the relying party id; empty allows ``https://<rp_id>``.
        allow_subdomains: Whether an origin below the relying party id passes.
        top_origin_validator: The service type accepting the top-level page a
            cross-origin ceremony runs in, or ``None`` to refuse every one.
        trust_anchors: The root certificates, DER, an attestation is trusted
            under; read as the configuration is built.
        creation_profiles: How registrations' options are made, by name.
        request_profiles: How sign-ins' options are made, by name.
        persistence: Where passkeys and their users are kept.
        credential_record: The class records are stored as.
        user_entity: The class users are stored as.
        options_storage: Where pending options wait.
        counter_checker: The service type weighing a sign-in's signature
            counter, or ``None`` to refuse one that did not rise.
        fake_credentials_secret: The secret decoys are made with, or several —
            the first makes them, every one recognises them; checked the first
            time a decoy is made.
        signal_unknown_credentials: Whether a passkey the store lacks is
            named back in a usernameless sign-in, for the page to have the
            browser forget it.
        aaguid_name_provider: The service type naming authenticator models in
            the passkey list, or ``None`` to name none.
        alternative_sign_in_checker: The service type telling whether a user
            signs in without passkeys, or ``None`` for a password.

    Raises:
        InvalidConfigurationError: When an allowed origin lies outside a
            relying party id written in, or a trust anchor does not read.
    """

    rp_id: str = ""
    rp_name: str = ""
    allowed_origins: tuple[str, ...] = ()
    allow_subdomains: bool = False
    top_origin_validator: type[TopOriginValidatorInterface] | None = None
    trust_anchors: tuple[bytes, ...] = ()
    creation_profiles: Mapping[str, CreationProfileConfig] = field(
        default_factory=_creation_profiles
    )
    request_profiles: Mapping[str, RequestProfileConfig] = field(default_factory=_request_profiles)
    persistence: (
        OrmPersistenceConfig | InMemoryPersistenceConfig | CustomPersistenceConfig | None
    ) = None
    credential_record: CredentialRecordConfig = field(default_factory=CredentialRecordConfig)
    user_entity: UserEntityConfig = field(default_factory=UserEntityConfig)
    options_storage: SessionOptionsStorageConfig | CacheOptionsStorageConfig = field(
        default_factory=SessionOptionsStorageConfig
    )
    counter_checker: type[CounterCheckerInterface] | None = None
    fake_credentials_secret: str | tuple[str, ...] | None = field(default=None, repr=False)
    signal_unknown_credentials: bool = True
    aaguid_name_provider: type[AaguidNameProviderInterface] | None = None
    alternative_sign_in_checker: type[AlternativeSignInCheckerInterface] | None = None

    def __post_init__(self) -> None:
        """Read the trust anchors, and refuse an origin outside a relying party id written in.

        A value read from the environment is compared, never tested, until a
        ceremony needs it: the origins are weighed then, where the ceremony
        is built.
        """
        _ = read_trust_anchors(self.trust_anchors)
        if env_placeholders_in((self.rp_id, self.allowed_origins)):
            return
        if self.rp_id != "":
            refuse_origins_outside(
                self.rp_id, self.allowed_origins, allow_subdomains=self.allow_subdomains
            )
