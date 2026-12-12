"""``webauthn:dev:register``: register a passkey of a virtual authenticator, in ``dev`` alone."""

from __future__ import annotations

import secrets
from typing import Annotated, Final, final

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from xtr_clock import ClockInterface, SystemClock
from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_dependency_injection import (
    KernelInterface,  # noqa: TC002 -- the container hydrates this constructor at runtime
)
from xtr_event_dispatcher_contracts import (
    EventDispatcherInterface,  # noqa: TC002 -- the container hydrates this constructor at runtime
)
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.util import base64url

from xtr_security_webauthn._fido2 import cose_es256_key
from xtr_security_webauthn._label import normalized_label
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.bundle.webauthn_config import (
    WebauthnConfig,  # noqa: TC001 -- the container hydrates this constructor at runtime
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.repository.credential_record_repository_interface import (  # noqa: TC001 -- the container hydrates this constructor at runtime
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501, TC001 -- a module path cannot wrap; the container hydrates this constructor at runtime
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.user_entity_generator_interface import (  # noqa: TC001 -- the container hydrates this constructor at runtime
    UserEntityGeneratorInterface,
)

from ._dev_only import dev_refusal
from ._dev_passkey_file import DevPasskey, dev_passkeys_dir, write_dev_passkey
from ._registry import WEBAUTHN_COMMANDS

__all__ = ["WebauthnDevRegisterCommand"]

_CREDENTIAL_ID_LENGTH: Final = 32
"""How many random bytes a virtual passkey's credential id has."""

_PATH_SEPARATORS: Final = ("/", "\\")
"""What a user identifier may not hold: it names the passkey's file."""


@as_command("webauthn:dev:register", registry=WEBAUTHN_COMMANDS)
@final
class WebauthnDevRegisterCommand:
    """Registers a passkey of a virtual authenticator for a user, in ``dev`` alone.

    What a developer runs to sign in with a passkey without a browser: a P-256
    key pair is made, its passkey stored for the user as a registration stores
    one — the user's entity first, made with a new random handle when they
    hold none — and its private key written to a file of the project's
    ``var/dev/passkeys``, readable by its owner alone, for
    ``webauthn:dev:assert`` to sign with. The private key is never printed.
    The change is announced as a registration's is.

    It refuses to run in any environment but ``dev``, before reading
    anything, and is registered in ``dev`` alone.
    """

    __slots__ = (
        "_clock",
        "_config",
        "_credential_record_repository",
        "_event_dispatcher",
        "_kernel",
        "_user_entity_generator",
        "_user_entity_repository",
    )

    def __init__(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        self,
        kernel: KernelInterface,
        config: WebauthnConfig,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
        user_entity_generator: UserEntityGeneratorInterface,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface | None = None,
    ) -> None:
        """Store passkeys through the repositories; date them by ``clock``.

        Args:
            kernel: The kernel: its environment, and the project the key files
                are written in.
            config: The bundle's configuration: the RP id, and the class a
                record is made as.
            user_entity_repository: Where the users' entities are kept.
            credential_record_repository: Where the passkeys are kept.
            user_entity_generator: What makes the entity of a user holding none.
            event_dispatcher: Where the registration is announced.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._kernel = kernel
        self._config = config
        self._user_entity_repository = user_entity_repository
        self._credential_record_repository = credential_record_repository
        self._user_entity_generator = user_entity_generator
        self._event_dispatcher = event_dispatcher
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[
            str, Argument(help="The identifier of the user to register a passkey for.")
        ],
        *,
        realm: Annotated[str, Option(help="The realm the passkey signs in to.")] = "default",
        label: Annotated[
            str, Option(help="The passkey's label, as the user's list shows it.")
        ] = "Dev virtual authenticator",
        display_name: Annotated[
            str | None,
            Option(
                help="The user's display name when they hold no passkey yet; "
                "a user already stored keeps theirs. Their identifier when left out."
            ),
        ] = None,
    ) -> int:
        """Register a passkey of a virtual authenticator for a user, in dev alone."""
        refusal = dev_refusal(self._kernel, self._config)
        if refusal is not None:
            io.error(refusal)
            return ExitCode.FAILURE
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        if any(separator in user for separator in _PATH_SEPARATORS):
            io.error(f"{whose} holds a path separator, and the user names the passkey's file.")
            return ExitCode.FAILURE
        try:
            label = normalized_label(label)
        except InvalidDataError as error:
            io.error(escape(str(error)))
            return ExitCode.FAILURE
        user_handle = await self._user_handle_of(realm, user, display_name or user)
        if user_handle is None:
            io.error(f"{whose} was stored meanwhile by another registration; run it again.")
            return ExitCode.FAILURE
        private_key = ec.generate_private_key(ec.SECP256R1())
        credential_id = secrets.token_bytes(_CREDENTIAL_ID_LENGTH)
        await self._credential_record_repository.save_credential_record(
            self._config.credential_record.classname(
                credential_id,
                user_handle,
                cose_es256_key(private_key.public_key()),
                created_at=self._clock.now(),
                sign_count=0,
                transports=(AuthenticatorTransport.INTERNAL,),
                attestation_format="none",
                attestation_type=AttestationType.NONE,
                backup_eligible=False,
                backup_state=False,
                uv_initialized=True,
                discoverable=True,
                rp_id=self._config.rp_id,
                label=label,
            )
        )
        path = write_dev_passkey(
            dev_passkeys_dir(self._kernel.project_dir),
            user,
            DevPasskey(
                private_key=_pem(private_key),
                credential_id=credential_id,
                user_handle=user_handle,
                rp_id=self._config.rp_id,
                realm=realm,
                sign_count=0,
            ),
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(InMemoryUser(user), realm, "passkey", "enrolled")
        )
        io.success(
            f'A passkey "{base64url(credential_id)}" is registered for {whose}; '
            f"its key is in {escape(str(path))}."
        )

        return ExitCode.SUCCESS

    async def _user_handle_of(self, realm: str, user: str, display_name: str) -> bytes | None:
        """Return the handle of ``user``'s entity — stored now when they held none.

        ``None`` when another registration stored the user first.
        """
        entities = self._user_entity_repository
        stored = await entities.find_one_by_user_identifier(realm, user)
        if stored is not None:
            return stored.get_user_handle()
        made = self._user_entity_generator.generate(realm, user, display_name)
        if not await entities.save_user_entity(made):
            return None
        return made.get_user_handle()


def _pem(private_key: ec.EllipticCurvePrivateKey) -> str:
    """Return ``private_key`` as unencrypted PKCS #8 PEM."""
    return private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode("ascii")
