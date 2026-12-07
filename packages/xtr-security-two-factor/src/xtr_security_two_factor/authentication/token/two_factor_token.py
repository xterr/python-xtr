"""The token a sign-in holds while its second step is pending."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, cast, override

from xtr_security_core.authentication.token.abstract_token import AbstractToken
from xtr_security_core.exception import InvalidArgumentError

from xtr_security_two_factor.exception.two_factor_provider_logic_error import (
    TwoFactorProviderLogicError,
)
from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)

from .two_factor_token_interface import TwoFactorTokenInterface

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["TwoFactorToken"]


class TwoFactorToken(AbstractToken, TwoFactorTokenInterface):
    """The first factor's token, held back until the second step is done.

    The storage holds this between the two steps, in place of the token the
    first factor created, which it wraps. It grants no role, so nothing a
    role allows can happen before the second step is done.

    The user, its identifier and the authentication proofs are the wrapped
    token's, read and written through to it: the token the sign-in ends with
    is that one, so the user a request reloads between the two steps — the
    context listener sets it on the token it holds, this one — and the proof
    the first factor recorded must land there, or completion would hand back
    a token carrying a stand-in for the user and missing the first proof. The
    attributes are this token's own: a mark set on the pending step stays off
    the finished sign-in, and the wrapped token's attributes — its proofs
    among them — are read through the wrapped token.

    A session keeps it with the wrapped token nested in its state, the same
    way it keeps any token, beside the providers still pending, the ones
    prepared and when the step started. The user is kept twice, beside the
    state and inside the wrapped token's, which costs a little room and keeps
    the wrapped token whole.

    Open for subclassing: a token factory of an application's own may build a
    pending token carrying more, in a subclass defining its own
    :meth:`from_session`.

    Attributes:
        firewall_name: The firewall the second step runs on.
    """

    __slots__: tuple[str, ...] = (
        "_authenticated_token",
        "_firewall_name",
        "_prepared_provider_names",
        "_provider_names",
        "_started_at",
    )

    _authenticated_token: TokenInterface
    _firewall_name: str
    _provider_names: list[str]
    _prepared_provider_names: set[str]
    _started_at: int

    def __init__(
        self,
        authenticated_token: TokenInterface,
        firewall_name: str,
        provider_names: Sequence[str],
        started_at: int,
    ) -> None:
        """Hold back the first factor's token until ``provider_names`` are proven.

        Args:
            authenticated_token: The token the first factor created.
            firewall_name: The firewall the second step runs on.
            provider_names: The names of the providers the user must prove, in
                the order they are offered; the first is asked for first.
            started_at: The Unix timestamp the second step started at.

        Raises:
            InvalidArgumentError: When ``authenticated_token`` carries no user,
                ``firewall_name`` is empty, or a provider name is empty or
                given twice.
        """
        super().__init__(())
        if authenticated_token.get_user() is None:
            raise InvalidArgumentError(
                "A pending two-factor token wraps a token that carries a user: the second "
                "step proves the user the first one authenticated.",
            )
        if firewall_name == "":
            raise InvalidArgumentError('The "firewall_name" must not be empty.')
        self._authenticated_token = authenticated_token
        self._firewall_name = firewall_name
        self._provider_names = _unique_provider_names(provider_names)
        self._prepared_provider_names = set()
        self._started_at = started_at

    @override
    def get_role_names(self) -> Sequence[str]:
        """Return no role: until the second step is done, nothing a role allows may happen."""
        return ()

    @override
    def get_user_identifier(self) -> str:
        """Return the identifier of the user the wrapped token carries."""
        return self._authenticated_token.get_user_identifier()

    @override
    def get_user(self) -> UserInterface | None:
        """Return the user the wrapped token carries."""
        return self._authenticated_token.get_user()

    @override
    def set_user(self, user: UserInterface) -> None:
        """Set ``user`` on the wrapped token, the one the sign-in ends with."""
        self._authenticated_token.set_user(user)

    @override
    def get_authentication_proofs(self) -> Mapping[str, int]:
        """Return the proofs the wrapped token records."""
        return self._authenticated_token.get_authentication_proofs()

    @override
    def set_authentication_proofs(self, proofs: Mapping[str, int]) -> None:
        """Record ``proofs`` on the wrapped token, the one the sign-in ends with."""
        self._authenticated_token.set_authentication_proofs(proofs)

    @override
    def get_authenticated_token(self) -> TokenInterface:
        """Return the token the first factor created, which the second step completes."""
        return self._authenticated_token

    @override
    def get_firewall_name(self) -> str:
        """Return the firewall the second step runs on."""
        return self._firewall_name

    @override
    def get_two_factor_providers(self) -> Sequence[str]:
        """Return the names of the providers still pending, the current one first."""
        return tuple(self._provider_names)

    @override
    def prefer_two_factor_provider(self, provider_name: str) -> None:
        """Make ``provider_name`` the current provider, the others keeping their order.

        Raises:
            UnknownTwoFactorProviderError: When ``provider_name`` is not pending.
        """
        self._remove_provider(provider_name)
        self._provider_names.insert(0, provider_name)

    @override
    def get_current_two_factor_provider(self) -> str | None:
        """Return the name of the provider asked for now, or ``None`` when none is pending."""
        return self._provider_names[0] if self._provider_names else None

    @override
    def is_two_factor_provider_prepared(self, provider_name: str) -> bool:
        """Tell whether ``provider_name`` was prepared: its code sent, its challenge issued."""
        return provider_name in self._prepared_provider_names

    @override
    def set_two_factor_provider_prepared(self, provider_name: str) -> None:
        """Record that ``provider_name`` was prepared."""
        self._prepared_provider_names.add(provider_name)

    @override
    def set_two_factor_provider_complete(self, provider_name: str) -> None:
        """Take ``provider_name`` off the pending providers: the user proved it.

        A provider is proven only after it was prepared — a code sent, a
        challenge issued — so completing one that never was means the step
        was skipped somewhere, and is refused rather than counted.

        Raises:
            TwoFactorProviderLogicError: When ``provider_name`` was never
                prepared.
            UnknownTwoFactorProviderError: When ``provider_name`` is not pending.
        """
        if provider_name not in self._prepared_provider_names:
            raise TwoFactorProviderLogicError(
                f'The two-factor provider "{provider_name}" cannot be completed: it was never '
                "prepared.",
            )
        self._remove_provider(provider_name)

    @override
    def all_two_factor_providers_authenticated(self) -> bool:
        """Tell whether no provider is pending any more: every one offered was proven."""
        return not self._provider_names

    @override
    def get_started_at(self) -> int:
        """Return the Unix timestamp the second step started at."""
        return self._started_at

    @override
    def to_session(
        self,
        encode_token: Callable[[TokenInterface], dict[str, object]],
    ) -> dict[str, object]:
        """Return the pending step's state, the wrapped token kept as any token is."""
        return {
            **super().to_session(encode_token),
            "authenticated_token": encode_token(self._authenticated_token),
            "firewall": self._firewall_name,
            "providers": list(self._provider_names),
            "prepared": sorted(self._prepared_provider_names),
            "started_at": self._started_at,
        }

    @classmethod
    @override
    def from_session(
        cls,
        state: Mapping[str, object],
        user: UserInterface | None,
        decode_token: Callable[[object], TokenInterface | None],
    ) -> Self:
        """Rebuild the pending step a session kept, the wrapped token first.

        The base's rebuild sets the user through :meth:`set_user`, which hands
        it to the wrapped token — a token not there yet while the base
        rebuilds. So the wrapped token is rebuilt first, the user kept beside
        the state is set on it, and only then is this token built around it,
        with the roles it always has — none — and the attributes it kept.

        Raises:
            InvalidArgumentError: When a field of ``state`` is missing or of
                the wrong type, the wrapped token is no token the session can
                rebuild, the state grants a role, or no user was kept at all.
        """
        authenticated_token = decode_token(state.get("authenticated_token"))
        if authenticated_token is None:
            raise InvalidArgumentError(
                'The session state\'s "authenticated_token" must be a token the session can '
                "rebuild.",
            )
        if state.get("roles") != []:
            raise InvalidArgumentError(
                'The session state\'s "roles" must be empty: a pending two-factor token grants '
                "no role.",
            )
        firewall_name = _firewall_field(state)
        provider_names = _names_field(state, "providers")
        prepared_provider_names = _names_field(state, "prepared")
        started_at = _timestamp_field(state, "started_at")
        attributes = _attributes_field(state)
        if user is not None:
            authenticated_token.set_user(user)
        token = cls.__new__(cls)
        TwoFactorToken.__init__(
            token,
            authenticated_token,
            firewall_name,
            provider_names,
            started_at,
        )
        token.set_attributes(attributes)
        for provider_name in prepared_provider_names:
            token.set_two_factor_provider_prepared(provider_name)
        return token

    def _remove_provider(self, provider_name: str) -> None:
        """Take ``provider_name`` off the pending providers.

        Raises:
            UnknownTwoFactorProviderError: When ``provider_name`` is not pending.
        """
        if provider_name not in self._provider_names:
            raise UnknownTwoFactorProviderError(
                provider_name,
                f'The two-factor provider "{provider_name}" is not pending on this token.',
            )
        self._provider_names.remove(provider_name)


def _unique_provider_names(provider_names: Iterable[str]) -> list[str]:
    """Return ``provider_names`` as a list, refusing an empty name or one given twice.

    Raises:
        InvalidArgumentError: When a name is empty or given twice.
    """
    names = list(provider_names)
    if "" in names:
        raise InvalidArgumentError("A two-factor provider name must not be empty.")
    if len(set(names)) != len(names):
        raise InvalidArgumentError(
            "A pending two-factor token names each provider once: each is proven once.",
        )
    return names


def _firewall_field(state: Mapping[str, object]) -> str:
    """Return the firewall a session state names.

    Raises:
        InvalidArgumentError: When the field is missing, empty or not a string.
    """
    firewall_name = state.get("firewall")
    if not isinstance(firewall_name, str) or firewall_name == "":
        raise InvalidArgumentError('The session state\'s "firewall" must be a non-empty string.')
    return firewall_name


def _names_field(state: Mapping[str, object], name: str) -> list[str]:
    """Return the provider names a session state keeps under ``name``.

    Raises:
        InvalidArgumentError: When the field is missing, not a list, or holds
            anything but strings.
    """
    value = state.get(name)
    if not isinstance(value, list):
        raise InvalidArgumentError(
            f'The session state\'s "{name}" must be a list of provider names.',
        )
    items = cast("list[object]", value)
    names = [item for item in items if isinstance(item, str)]
    if len(names) != len(items):
        raise InvalidArgumentError(
            f'The session state\'s "{name}" must be a list of provider names.',
        )
    return names


def _timestamp_field(state: Mapping[str, object], name: str) -> int:
    """Return the Unix timestamp a session state keeps under ``name``.

    Raises:
        InvalidArgumentError: When the field is missing or no whole number.
    """
    value = state.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise InvalidArgumentError(
            f'The session state\'s "{name}" must be a whole number of seconds.',
        )
    return value


def _attributes_field(state: Mapping[str, object]) -> dict[str, object]:
    """Return the attributes a session state keeps, as a dictionary of their own.

    Raises:
        InvalidArgumentError: When the field is missing, not an object, or
            keyed by anything but strings.
    """
    value = state.get("attributes")
    if not isinstance(value, dict):
        raise InvalidArgumentError('The session state\'s "attributes" must be an object.')
    entries = cast("dict[object, object]", value)
    attributes = {key: item for key, item in entries.items() if isinstance(key, str)}
    if len(attributes) != len(entries):
        raise InvalidArgumentError(
            'The session state\'s "attributes" must be an object keyed by strings.',
        )
    return attributes
