"""A signed-in user's passkeys: listed, renamed and removed."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.util import base64url

from xtr_security_webauthn.options_storage._session_items import drop_pending

from ._listing import listed_passkey, signal_data
from .passkey_removal import PasskeyRemoval

if TYPE_CHECKING:
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_foundation import Session
    from xtr_lock import LockFactory
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface
    from xtr_security_webauthn.alternative_sign_in_checker_interface import (
        AlternativeSignInCheckerInterface,
    )
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )
    from xtr_security_webauthn.user_entity_guesser_interface import UserEntityGuesserInterface

__all__ = ["PasskeyInventory"]


@final
class PasskeyInventory:
    """Lists, renames and removes the passkeys a signed-in user holds in a realm.

    Every passkey is looked for among the user's own: an id of another user's
    passkey and an unknown one are answered alike. A rename changes the label
    alone, so a sign-in counted meanwhile is never undone. A removal holds the
    user's lock from counting their passkeys to deleting one — the lock store
    must be shared for that to span processes — so two removals at once never
    both see a passkey left beside theirs; the last passkey of a user with no
    other way in is kept, unless an administrator's removal says to keep no
    last way in. A passkey removed is announced on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`; a rename changes
    nothing that signs in, and is announced as nothing.

    The services a page of the application's own manages passkeys through, as
    the passkey routes and the removal command do: announcing here, not in a
    route, is what tells the user of every passkey removed, whichever entry
    point removed it.
    """

    __slots__ = (
        "_aaguid_name_provider",
        "_alternative_sign_in_checker",
        "_credential_record_repository",
        "_event_dispatcher",
        "_lock_factory",
        "_rp_id",
        "_user_entity_guesser",
        "_user_entity_repository",
    )

    def __init__(  # noqa: PLR0913, PLR0917 -- one parameter per collaborator, then the settings
        self,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
        user_entity_guesser: UserEntityGuesserInterface,
        alternative_sign_in_checker: AlternativeSignInCheckerInterface,
        lock_factory: LockFactory,
        event_dispatcher: EventDispatcherInterface,
        *,
        rp_id: str,
        aaguid_name_provider: AaguidNameProviderInterface | None = None,
    ) -> None:
        """Manage passkeys through these.

        Args:
            user_entity_repository: Where the users are kept.
            credential_record_repository: Where the passkeys are kept.
            user_entity_guesser: Names a user as the browser is told of them.
            alternative_sign_in_checker: Tells whether a user signs in some
                other way, before their last passkey goes.
            lock_factory: Makes the lock a user's removals are held under.
            event_dispatcher: Where a passkey removed is announced.
            rp_id: The relying party the passkeys belong to.
            aaguid_name_provider: Names the authenticator models, or ``None``
                to name none.
        """
        self._user_entity_repository = user_entity_repository
        self._credential_record_repository = credential_record_repository
        self._user_entity_guesser = user_entity_guesser
        self._alternative_sign_in_checker = alternative_sign_in_checker
        self._lock_factory = lock_factory
        self._event_dispatcher = event_dispatcher
        self._rp_id = rp_id
        self._aaguid_name_provider = aaguid_name_provider

    async def passkeys(
        self, realm: str, user: UserInterface
    ) -> tuple[CredentialRecordInterface, ...]:
        """Return the passkeys ``user`` holds in ``realm``, oldest first."""
        entity = await self._entity_of(realm, user)
        if entity is None:
            return ()
        return tuple(await self._credential_record_repository.find_all_for_user_entity(entity))

    async def listing(
        self, realm: str, user: UserInterface, *, current: str | None
    ) -> dict[str, object]:
        """Return the passkey list of ``user`` in ``realm``, and the data to signal.

        Args:
            realm: The realm the passkeys sign in to.
            user: The signed-in user.
            current: The id, base64url, of the passkey the sign-in used, if any.

        Returns:
            ``{"passkeys": [...], "signal": {...}}`` — the signal data
            ``None`` for a user who never registered one here.
        """
        entity = await self._entity_of(realm, user)
        if entity is None:
            return {"passkeys": [], "signal": None}
        records = await self._credential_record_repository.find_all_for_user_entity(entity)
        return {
            "passkeys": [await self.listed(record, current=current) for record in records],
            "signal": signal_data(
                self._rp_id,
                self._user_entity_guesser.public_key_credential_user_entity(entity, user),
                records,
            ),
        }

    async def listed(
        self, record: CredentialRecordInterface, *, current: str | None
    ) -> dict[str, object]:
        """Return ``record`` as the list shows it."""
        return await listed_passkey(
            record, current=current, aaguid_name_provider=self._aaguid_name_provider
        )

    async def rename(
        self, realm: str, user: UserInterface, credential_id: bytes, label: str
    ) -> bool:
        """Give the passkey ``credential_id`` of ``user`` the normalised ``label``.

        Nothing is announced: a label signs nothing in.

        Returns:
            Whether a passkey of the user's was renamed.
        """
        record = await self._own(realm, user, credential_id)
        return record is not None and await self._credential_record_repository.update_label(
            record, label
        )

    async def remove(
        self,
        realm: str,
        user: UserInterface,
        credential_id: bytes,
        *,
        session: Session | None = None,
        keep_last_way_in: bool = True,
    ) -> PasskeyRemoval:
        """Remove the passkey ``credential_id`` of ``user``, unless it is their last way in.

        The pending ceremonies of ``session``, when one is given, are dropped
        inside the lock and before the record goes, so no ceremony the session
        still holds can finish against a passkey being removed. A passkey
        removed is announced as ``removed`` once the lock is let go; a removal
        refused, or of a passkey not found, is announced as nothing.

        Args:
            realm: The realm the passkey signs in to.
            user: The user holding it.
            credential_id: The passkey's credential id.
            session: The session whose pending ceremonies go with it, if any.
            keep_last_way_in: Whether the last passkey of a user with no other
                way in is kept. ``False`` for an administrator's removal, which
                takes a lost or stolen passkey whatever is left.
        """
        entity = await self._entity_of(realm, user)
        if entity is None:
            return PasskeyRemoval("not_found")
        lock = self._lock_factory.create_lock(
            f"webauthn:user:{base64url(entity.get_user_handle())}"
        )
        async with lock:
            held = await self._credential_record_repository.find_all_for_user_entity(entity)
            record = next(
                (each for each in held if each.get_credential_id() == credential_id), None
            )
            if record is None:
                return PasskeyRemoval("not_found")
            last = len(held) == 1
            if (
                last
                and keep_last_way_in
                and not await self._alternative_sign_in_checker.can_sign_in_without_passkeys(
                    user, realm
                )
            ):
                return PasskeyRemoval("last_sign_in_method")
            if session is not None:
                await drop_pending(session)
            if not await self._credential_record_repository.remove_credential_record(record):
                return PasskeyRemoval("not_found")
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(user, realm, "passkey", "removed")
        )
        return PasskeyRemoval("removed", record, last_passkey=last)

    async def _entity_of(self, realm: str, user: UserInterface) -> UserEntityInterface | None:
        """Return the entity ``user`` holds in ``realm``, if any."""
        return await self._user_entity_repository.find_one_by_user_identifier(
            realm, user.get_user_identifier()
        )

    async def _own(
        self, realm: str, user: UserInterface, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        """Return the passkey ``credential_id`` when it is ``user``'s in ``realm``."""
        entity = await self._entity_of(realm, user)
        if entity is None:
            return None
        record = await self._credential_record_repository.find_one_by_credential_id(credential_id)
        if record is None or record.get_user_handle() != entity.get_user_handle():
            return None
        return record
