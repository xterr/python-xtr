"""What every firewall's second step shares, described as inert data."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so none of
# these can hide under TYPE_CHECKING.
from dataclasses import dataclass, field
from typing import final

from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.token.token_interface import (
    TokenInterface,  # noqa: TC002 -- read by the kernel at runtime
)

from xtr_security_two_factor.authentication.token.two_factor_token_factory_interface import (
    TwoFactorTokenFactoryInterface,  # noqa: TC001 -- read by the kernel at runtime
)
from xtr_security_two_factor.condition.authenticated_token_condition import (
    AuthenticatedTokenCondition,
)
from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,  # noqa: TC001 -- read by the kernel at runtime
)
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.ip_whitelist.ip_whitelist_provider_interface import (
    IpWhitelistProviderInterface,  # noqa: TC001 -- read by the kernel at runtime
)
from xtr_security_two_factor.provider.two_factor_provider_decider_interface import (
    TwoFactorProviderDeciderInterface,  # noqa: TC001 -- read by the kernel at runtime
)

from .backup_code_config import BackupCodeConfig
from .backup_codes_config import BackupCodesConfig
from .email_auth_code_config import EmailAuthCodeConfig
from .email_config import EmailConfig
from .email_credential_config import EmailCredentialConfig
from .enrollment_config import EnrollmentConfig
from .persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from .totp_config import TotpConfig
from .totp_credential_config import TotpCredentialConfig
from .trusted_device_config import TrustedDeviceConfig

__all__ = ["TwoFactorConfig"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorConfig:
    """What every firewall's second step shares: when it starts, and how a pending one is read.

    A firewall asks for its second step by listing a
    :class:`~xtr_security_two_factor.bundle.TwoFactorAuthenticatorConfig`; this
    configuration is the bundle's, read once for every firewall that does.
    Buildable with no arguments: with none, a second step follows a password
    or any other interactive sign-in, from any address, and a pending
    sign-in's recency is the resolver's own.

    A setting naming a class of the application's own names a class the bundle
    registers: the container builds it from its constructor, and the
    application does not register it itself.

    Attributes:
        security_tokens: The token classes a first factor creates when a
            second step should follow it — a password's and every other
            interactive sign-in's unless told otherwise. The class itself must
            be listed, not a parent.
        ip_whitelist: The addresses and networks — ``10.0.0.0/8``, a single
            address — a sign-in may skip its second step from.
        ip_whitelist_provider: The application's own class supplying the allow
            list per sign-in, in place of ``ip_whitelist``.
        two_factor_condition: The application's own condition, asked after the
            built-in ones whether a second step starts. A condition registered
            as a service of the application's own, deriving from
            :class:`~xtr_security_two_factor.condition.TwoFactorConditionInterface`,
            is asked too, without being named here.
        two_factor_provider_decider: The application's own class picking the
            provider a user with several is asked for first, in place of the
            one honouring the user's own preference.
        two_factor_token_factory: The application's own class creating the
            pending token, in place of the one the package ships.
        recency_requires_second_factor: Whether a sign-in a second factor stands
            behind is recent only while a proof of that factor is.
        second_factor_methods: The methods a proof of the second factor is
            recorded under, weighed when ``recency_requires_second_factor``
            is on and by the enrolment routes. Left out, they are the methods
            the registered providers declare — ``otp`` for the authenticator
            app and codes by email, and for a provider of the application's
            own the ``method`` it is declared or tagged with — and ``otp``
            while backup codes are offered, the method a backup code records.
            Named, they must hold every one of those, or the bundle refuses to
            build — and never ``pwd``, the method a password records.
        persistence: Where the users' second factors live: in a database, in
            this process, or in stores the application answers for. Left
            unset, every store refuses when first asked for, naming this
            setting — keeping a user's factors in memory only is a choice,
            never a default.
        totp_credential: Which class the authenticator-app enrolments are.
        backup_code: Which class the backup codes are.
        trusted_device: Which class the trusted browsers are.
        email_credential: Which class the email addresses codes are sent to
            are.
        email_auth_code: Which class the codes sent by email are.
        totp: Whether users may prove the second factor with an authenticator
            app, and the shape of its codes.
        backup_codes: Whether users may finish a second step with a backup
            code, and how many they are issued.
        email: Whether users may prove the second factor with a code sent to
            their email address.
        enrollment: Whether users manage their factors through the step's own
            routes. Switched on, it needs ``recency_requires_second_factor``:
            a sign-in changes what protects an account only while a second
            factor stands recently proven behind it.
        encryption_keys: The keys an authenticator app's secret is encrypted
            under where it is stored — the application's to supply, never
            generated: each the base64url of 32 random bytes, the one to
            encrypt with first and the ones it replaced after it, which still
            decrypt what they wrote. Checked where they are used: the step
            builds and boots without them, and the encrypter fails naming
            ``encryption_keys`` the first time it is asked for. Left out of
            the configuration's text form.

    Raises:
        InvalidConfigurationError: When ``security_tokens`` names no class, or
            something that is not a class; when both ``ip_whitelist`` and
            ``ip_whitelist_provider`` are set; when a setting naming the
            application's own class names something that is not a class; when
            ``second_factor_methods`` names no method, an empty one, or
            ``pwd`` — the method a password records; or
            when ``persistence`` is none of the places a deployment can keep
            its users' second factors; or when ``encryption_keys`` is one
            string rather than a tuple of keys; or when ``enrollment`` is
            switched on without ``recency_requires_second_factor``, or beside
            trusted browsers honoured on a re-authentication.
    """

    security_tokens: tuple[type[TokenInterface], ...] = (
        AuthenticatedTokenCondition.DEFAULT_SECURITY_TOKENS
    )
    ip_whitelist: tuple[str, ...] = ()
    ip_whitelist_provider: type[IpWhitelistProviderInterface] | None = None
    two_factor_condition: type[TwoFactorConditionInterface] | None = None
    two_factor_provider_decider: type[TwoFactorProviderDeciderInterface] | None = None
    two_factor_token_factory: type[TwoFactorTokenFactoryInterface] | None = None
    recency_requires_second_factor: bool = False
    second_factor_methods: tuple[str, ...] | None = None
    persistence: (
        OrmPersistenceConfig | InMemoryPersistenceConfig | CustomPersistenceConfig | None
    ) = None
    totp_credential: TotpCredentialConfig = field(default_factory=TotpCredentialConfig)
    backup_code: BackupCodeConfig = field(default_factory=BackupCodeConfig)
    trusted_device: TrustedDeviceConfig = field(default_factory=TrustedDeviceConfig)
    email_credential: EmailCredentialConfig = field(default_factory=EmailCredentialConfig)
    email_auth_code: EmailAuthCodeConfig = field(default_factory=EmailAuthCodeConfig)
    totp: TotpConfig = field(default_factory=TotpConfig)
    backup_codes: BackupCodesConfig = field(default_factory=BackupCodesConfig)
    email: EmailConfig = field(default_factory=EmailConfig)
    enrollment: EnrollmentConfig = field(default_factory=EnrollmentConfig)
    encryption_keys: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        """Refuse a setting the second step could not be built from."""
        # The annotations are not checked where the configuration is written, so
        # a class setting is weighed for what it holds.
        if not self.security_tokens or not all(
            isinstance(token, type)  # pyright: ignore[reportUnnecessaryIsInstance] -- see above
            for token in self.security_tokens
        ):
            raise InvalidConfigurationError(
                'The second step\'s "security_tokens" must name the token classes a first '
                "factor creates when a second step should follow it; with none, no second step "
                "would ever start.",
            )
        # Compared, never tested for truth: a value read from the environment is a
        # placeholder until the service needing it is built, and refuses to decide.
        if self.ip_whitelist != () and self.ip_whitelist_provider is not None:
            raise InvalidConfigurationError(
                'The second step\'s "ip_whitelist" and "ip_whitelist_provider" are both set; '
                "name the addresses in one of them: the provider supplies the allow list in "
                "place of the configured one.",
            )
        for setting, named in (
            ("ip_whitelist_provider", self.ip_whitelist_provider),
            ("two_factor_condition", self.two_factor_condition),
            ("two_factor_provider_decider", self.two_factor_provider_decider),
            ("two_factor_token_factory", self.two_factor_token_factory),
        ):
            if named is not None and not isinstance(named, type):  # pyright: ignore[reportUnnecessaryIsInstance] -- weighed for what it holds, as above
                raise InvalidConfigurationError(
                    f"The second step's \"{setting}\" must name a class of the application's "
                    f"own, which the container builds; it names {named!r}.",
                )
        methods = self.second_factor_methods
        if methods is not None and (methods == () or "" in methods):
            raise InvalidConfigurationError(
                'The second step\'s "second_factor_methods" must name every method a proof of '
                "the second factor is recorded under, none of them empty.",
            )
        if methods is not None and AuthenticationMethod.PASSWORD in methods:
            raise InvalidConfigurationError(
                'The second step\'s "second_factor_methods" names '
                f'"{AuthenticationMethod.PASSWORD}", the method a password records: a sign-in '
                "proven by its password alone would count as having proved a second factor.",
            )
        _refuse_unless_a_persistence(self.persistence)
        # A key read from the environment is a string placeholder: one handed
        # in bare, rather than in a tuple, would be read one character a key.
        if isinstance(self.encryption_keys, str):
            raise InvalidConfigurationError(
                'The setting "encryption_keys" takes a tuple of keys, not one string: write '
                'encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),).',
            )
        if self.enrollment.enabled and not self.recency_requires_second_factor:
            raise InvalidConfigurationError(
                "The step's enrolment routes are on (enrollment.enabled=True) and "
                '"recency_requires_second_factor" is off: a sign-in whose password alone is '
                "recent — a stolen session, a browser trusted to skip the step — could then add, "
                "replace or remove a factor. Set recency_requires_second_factor=True, or switch "
                "the routes off and write the enrolment pages over the public services.",
            )
        if self.enrollment.enabled and self.trusted_device.honored_on_re_authentication:
            raise InvalidConfigurationError(
                "The step's enrolment routes are on (enrollment.enabled=True) and trusted browsers "
                'skip the second step of a re-authentication too ("trusted_device.'
                'honored_on_re_authentication"=True): a user signing in on a trusted browser could '
                "never prove a second factor again, and so never manage their factors. Set "
                "trusted_device.honored_on_re_authentication=False, or switch the routes off.",
            )


def _refuse_unless_a_persistence(configured: object) -> None:
    """Refuse ``configured`` unless it is unset or one of the places factors can live.

    Takes a plain object on purpose: the annotation is not checked where the
    configuration is written, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is neither ``None`` nor
            a persistence configuration.
    """
    if configured is not None and not isinstance(
        configured,
        OrmPersistenceConfig | InMemoryPersistenceConfig | CustomPersistenceConfig,
    ):
        raise InvalidConfigurationError(
            f'The setting "persistence" is {configured!r}; name one of the places a deployment '
            "keeps its users' second factors: OrmPersistenceConfig(), "
            "InMemoryPersistenceConfig() or CustomPersistenceConfig(...).",
        )
