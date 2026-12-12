"""Trusting a browser on a server-side record, and telling it apart by a rotating cookie."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.custom_repositories import ApplicationTrustedDeviceStore
from tests.support.models import NOW, a_totp_credential
from tests.support.sign_in import a_user
from tests.support.trusted_devices import SECRET, Browser, TrustedDevices
from xtr_security_two_factor.event import TrustedDeviceAddedEvent, TrustedDeviceTheftEvent
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.trusted_device._trust_token import keyed_hash, parse_cookie_value
from xtr_security_two_factor.trusted_device.factor_generation import FactorGeneration
from xtr_security_two_factor.trusted_device.trusted_device_manager import (
    GRACE,
    TrustedDeviceManager,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

pytestmark = pytest.mark.anyio

_ADA = a_user()


async def _trusted(trusted: TrustedDevices, browser: Browser, firewall_name: str = "main") -> str:
    """Trust ``browser`` for ada and return the cookie it is handed."""
    await trusted.manager.add_trusted_device(_ADA, browser.request(), firewall_name)
    handed = browser.take()
    assert handed is not None
    assert handed.value is not None
    return handed.value


async def _honoured(trusted: TrustedDevices, browser: Browser, **asked: str) -> bool:
    firewall_name = asked.get("firewall_name", "main")
    realm = asked.get("realm", "default")
    user = a_user(asked.get("user", "ada"))
    return await trusted.manager.is_trusted_device(
        user,
        browser.request(),
        firewall_name,
        realm=realm,
    )


async def _stored(trusted: TrustedDevices, cookie: str) -> TrustedDeviceInterface:
    parsed = parse_cookie_value(cookie)
    assert parsed is not None
    device = await trusted.repository.find(parsed[0])
    assert device is not None
    return device


def test_the_manager_is_a_manager_of_trusted_browsers() -> None:
    assert isinstance(TrustedDevices().manager, TrustedDeviceManagerInterface)


async def test_every_user_may_trust_a_browser() -> None:
    assert await TrustedDevices().manager.can_set_trusted_device(_ADA, Browser().request(), "main")


@pytest.mark.parametrize("secret", [None, "", (), ("",)])
def test_a_manager_with_no_secret_is_refused_naming_the_setting(secret: object) -> None:
    with pytest.raises(InvalidConfigurationError, match=r'"trusted_device\.secret"'):
        _ = TrustedDevices(secret=secret)  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type] -- the refusal is what is tested


@pytest.mark.parametrize(
    "secret",
    ["s" * 31, ("s" * 32, "s" * 31)],
    ids=["one", "one-of-several"],
)
def test_a_secret_shorter_than_32_bytes_is_refused_naming_the_setting(
    secret: str | tuple[str, ...],
) -> None:
    with pytest.raises(InvalidConfigurationError, match=r'"trusted_device\.secret".*32 bytes'):
        _ = TrustedDevices(secret=secret)


def test_a_secret_of_32_bytes_is_taken() -> None:
    assert TrustedDevices(secret="s" * 32).manager is not None


def test_the_text_form_names_no_secret() -> None:
    assert SECRET not in repr(TrustedDevices().manager)


async def test_a_trusted_browser_is_stored_for_its_user_realm_and_firewall() -> None:
    trusted = TrustedDevices()

    device = await _stored(trusted, await _trusted(trusted, Browser(), "staff_area"))

    assert (device.get_realm(), device.get_user_identifier(), device.get_firewall()) == (
        "default",
        "ada",
        "staff_area",
    )


async def test_a_trusted_browser_is_labelled_by_its_user_agent() -> None:
    trusted = TrustedDevices()

    device = await _stored(trusted, await _trusted(trusted, Browser()))

    assert device.get_label() == "Firefox on macOS"


async def test_a_trust_lasts_its_lifetime_and_the_cookie_as_long() -> None:
    trusted = TrustedDevices(lifetime=3600)
    browser = Browser()

    await trusted.manager.add_trusted_device(_ADA, browser.request(), "main")
    handed = browser.take()

    assert handed is not None
    assert handed.value is not None
    device = await _stored(trusted, handed.value)
    assert device.get_expires_at() == trusted.clock.now() + timedelta(seconds=3600)
    assert handed.expires == device.get_expires_at()


async def test_only_a_keyed_hash_of_the_validator_is_stored() -> None:
    trusted = TrustedDevices()
    cookie = await _trusted(trusted, Browser())
    selector, validator = cookie.split(".")

    device = await _stored(trusted, cookie)

    assert validator not in device.get_token_hash()
    assert device.get_token_hash() == keyed_hash(SECRET, selector, "default", "ada", validator)


async def test_trusting_a_browser_is_announced() -> None:
    trusted = TrustedDevices()
    announcements = Announcements(TrustedDeviceAddedEvent)
    trusted.manager = TrustedDeviceManager(
        trusted.repository,
        FactorGeneration(),
        announcements.dispatcher,
        secret=SECRET,
        cookie=trusted.manager._cookie,
        clock=trusted.clock,
    )

    _ = await _trusted(trusted, Browser(), "main")

    assert announcements.kinds() == [TrustedDeviceAddedEvent]


async def test_trusting_a_browser_again_forgets_the_trust_it_held() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    first = await _trusted(trusted, browser)

    second = await _trusted(trusted, browser)

    assert first != second
    assert len(await trusted.repository.list("default", "ada")) == 1


async def test_a_trusted_browser_is_honoured() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    _ = await _trusted(trusted, browser)

    assert await _honoured(trusted, browser)


async def test_honouring_a_browser_hands_it_a_new_cookie() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    first = await _trusted(trusted, browser)

    _ = await _honoured(trusted, browser)
    handed = browser.take()

    assert handed is not None
    assert handed.value not in (None, first)
    assert handed.value is not None
    assert handed.value.split(".")[0] == first.split(".")[0]


async def test_honouring_a_browser_never_prolongs_its_trust() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    first = await _trusted(trusted, browser)
    ends = (await _stored(trusted, first)).get_expires_at()
    trusted.clock.sleep(3600)

    _ = await _honoured(trusted, browser)
    handed = browser.take()

    assert handed is not None
    assert handed.expires == ends
    assert (await _stored(trusted, first)).get_expires_at() == ends


async def test_a_browser_holding_no_cookie_is_not_trusted() -> None:
    browser = Browser()

    assert not await _honoured(TrustedDevices(), browser)
    assert browser.take() is None


async def test_a_cookie_not_written_here_is_not_looked_up() -> None:
    browser = Browser("not-a-trust-cookie")

    assert not await _honoured(TrustedDevices(), browser)
    assert browser.take() is None


async def test_a_cookie_of_a_browser_forgotten_is_cleared() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    _ = await _trusted(trusted, browser)
    await trusted.manager.forget_all("ada")

    assert not await _honoured(trusted, browser)
    cleared = browser.take()
    assert cleared is not None
    assert cleared.value is None


@pytest.mark.parametrize(
    "asked",
    [{"user": "eve"}, {"firewall_name": "other"}, {"realm": "staff"}],
    ids=["another-user", "another-firewall", "another-realm"],
)
async def test_a_browser_is_trusted_only_where_it_was_trusted(asked: dict[str, str]) -> None:
    trusted = TrustedDevices()
    browser = Browser()
    cookie = await _trusted(trusted, browser)

    assert not await _honoured(trusted, browser, **asked)
    assert browser.take() is None
    assert await trusted.repository.find(cookie.split(".")[0]) is not None


async def test_a_trust_ending_this_very_instant_still_holds() -> None:
    trusted = TrustedDevices(lifetime=60)
    browser = Browser()
    _ = await _trusted(trusted, browser)
    trusted.clock.sleep(60)

    assert await _honoured(trusted, browser)


async def test_an_ended_trust_is_forgotten_and_its_cookie_cleared() -> None:
    trusted = TrustedDevices(lifetime=60)
    browser = Browser()
    cookie = await _trusted(trusted, browser)
    trusted.clock.sleep(61)

    assert not await _honoured(trusted, browser)
    cleared = browser.take()
    assert cleared is not None
    assert cleared.value is None
    assert await trusted.repository.find(cookie.split(".")[0]) is None


async def test_a_browser_of_another_generation_of_factors_is_forgotten() -> None:
    enrolments = TotpCredentialRepository()
    trusted = TrustedDevices(FactorGeneration(totp_credential_repository=enrolments))
    browser = Browser()
    cookie = await _trusted(trusted, browser)
    await enrolments.save(a_totp_credential(confirmed_at=NOW))

    assert not await _honoured(trusted, browser)
    cleared = browser.take()
    assert cleared is not None
    assert cleared.value is None
    assert await trusted.repository.find(cookie.split(".")[0]) is None


async def test_the_cookie_replaced_is_honoured_within_the_grace_and_changes_nothing() -> None:
    trusted = TrustedDevices()
    first_tab = Browser()
    first = await _trusted(trusted, first_tab)
    second_tab = Browser(first)
    _ = await _honoured(trusted, first_tab)
    rotated = first_tab.take()
    trusted.clock.sleep(GRACE.total_seconds())

    assert await _honoured(trusted, second_tab)
    assert second_tab.take() is None
    assert rotated is not None
    assert rotated.value is not None
    assert (await _stored(trusted, rotated.value)).get_previous_token_hash() is not None


async def test_the_cookie_replaced_past_the_grace_forgets_every_browser_of_the_user() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    stolen = await _trusted(trusted, browser)
    _ = await _trusted(trusted, Browser())
    _ = await _honoured(trusted, browser)
    _ = browser.take()
    trusted.clock.sleep(GRACE.total_seconds() + 1)
    thief = Browser(stolen)

    assert not await _honoured(trusted, thief)
    cleared = thief.take()
    assert cleared is not None
    assert cleared.value is None
    assert await trusted.repository.list("default", "ada") == ()


async def test_a_copied_cookie_is_announced() -> None:
    trusted = TrustedDevices()
    announcements = Announcements(TrustedDeviceTheftEvent)
    trusted.dispatcher.add_listener(TrustedDeviceTheftEvent, announcements.events.append)
    browser = Browser()
    stolen = await _trusted(trusted, browser)
    _ = await _honoured(trusted, browser)
    trusted.clock.sleep(GRACE.total_seconds() + 1)

    _ = await _honoured(trusted, Browser(stolen))

    assert [type(event) for event in announcements.events] == [TrustedDeviceTheftEvent]


async def test_a_validator_never_handed_out_is_a_copied_cookie() -> None:
    trusted = TrustedDevices()
    cookie = await _trusted(trusted, Browser())
    selector = cookie.split(".")[0]
    forged = f"{selector}.{'A' * 43}"

    assert not await _honoured(trusted, Browser(forged))
    assert await trusted.repository.list("default", "ada") == ()


async def test_a_browser_trusted_under_a_replaced_secret_is_honoured_and_moved_to_the_new() -> None:
    before = TrustedDevices(secret="the-old-secret-of-32-bytes-at-least")
    browser = Browser()
    _ = await _trusted(before, browser)
    after = TrustedDevices(
        secret=("the-new-secret-of-32-bytes-at-least", "the-old-secret-of-32-bytes-at-least"),
        repository=before.repository,
    )

    assert await _honoured(after, browser)
    rotated = browser.take()
    assert rotated is not None
    assert rotated.value is not None
    selector, validator = rotated.value.split(".")
    assert (await _stored(after, rotated.value)).get_token_hash() == keyed_hash(
        "the-new-secret-of-32-bytes-at-least",
        selector,
        "default",
        "ada",
        validator,
    )


async def test_of_two_tabs_racing_the_change_the_loser_within_the_grace_is_honoured() -> None:
    repository = _RacedRepository(rival_wins=True)
    trusted = TrustedDevices(repository=repository)
    browser = Browser()
    _ = await _trusted(trusted, browser)

    assert await _honoured(trusted, browser)
    assert browser.take() is None


async def test_a_change_lost_to_nothing_the_grace_explains_is_a_copied_cookie() -> None:
    repository = _RacedRepository(rival_wins=False)
    trusted = TrustedDevices(repository=repository)
    browser = Browser()
    _ = await _trusted(trusted, browser)

    assert not await _honoured(trusted, browser)
    assert await repository.list("default", "ada") == ()


async def test_forgetting_a_browser_stops_trusting_it() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    device = await _stored(trusted, await _trusted(trusted, browser))

    await trusted.manager.forget(device)

    assert not await _honoured(trusted, browser)


async def test_forgetting_every_browser_leaves_other_users_trusted() -> None:
    trusted = TrustedDevices()
    eve_browser = Browser()
    await trusted.manager.add_trusted_device(a_user("eve"), eve_browser.request(), "main")
    _ = eve_browser.take()
    _ = await _trusted(trusted, Browser())

    await trusted.manager.forget_all("ada")

    assert await _honoured(trusted, eve_browser, user="eve")
    assert await trusted.repository.list("default", "ada") == ()


def _changes_heard(trusted: TrustedDevices) -> Announcements:
    """Record every change of factors ``trusted``'s manager announces from now on."""
    announcements = Announcements()
    trusted.dispatcher.add_listener(FactorChangedEvent, announcements.events.append)
    return announcements


async def test_forgetting_a_browser_is_announced_removed() -> None:
    trusted = TrustedDevices()
    device = await _stored(trusted, await _trusted(trusted, Browser()))
    announcements = _changes_heard(trusted)

    await trusted.manager.forget(device)

    assert announcements.factor_changes() == [
        ("ada", "default", "trusted_device", "removed", None),
    ]


async def test_forgetting_every_browser_is_announced_once() -> None:
    trusted = TrustedDevices()
    _ = await _trusted(trusted, Browser())
    _ = await _trusted(trusted, Browser())
    announcements = _changes_heard(trusted)

    await trusted.manager.forget_all("ada")

    assert announcements.factor_changes() == [
        ("ada", "default", "trusted_device", "removed", None),
    ]


async def test_forgetting_every_browser_of_a_user_trusting_none_announces_nothing() -> None:
    trusted = TrustedDevices()
    announcements = _changes_heard(trusted)

    await trusted.manager.forget_all("ada")

    assert announcements.events == []


async def test_a_copied_cookie_announces_the_browsers_forgotten_beside_the_copy() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    stolen = await _trusted(trusted, browser)
    _ = await _honoured(trusted, browser)
    trusted.clock.sleep(GRACE.total_seconds() + 1)
    announcements = _changes_heard(trusted)
    trusted.dispatcher.add_listener(TrustedDeviceTheftEvent, announcements.events.append)

    _ = await _honoured(trusted, Browser(stolen))

    assert announcements.kinds() == [TrustedDeviceTheftEvent, FactorChangedEvent]
    assert announcements.factor_changes() == [
        ("ada", "default", "trusted_device", "removed", None),
    ]


async def test_a_trust_ended_or_outlived_announces_no_change() -> None:
    enrolments = TotpCredentialRepository()
    trusted = TrustedDevices(FactorGeneration(totp_credential_repository=enrolments), lifetime=60)
    ended, outlived = Browser(), Browser()
    _ = await _trusted(trusted, ended)
    trusted.clock.sleep(61)
    _ = await _trusted(trusted, outlived)
    await enrolments.save(a_totp_credential(confirmed_at=NOW))
    announcements = _changes_heard(trusted)

    _ = await _honoured(trusted, ended)
    _ = await _honoured(trusted, outlived)

    assert announcements.events == []


async def test_trusting_a_browser_again_announces_no_change() -> None:
    trusted = TrustedDevices()
    browser = Browser()
    _ = await _trusted(trusted, browser)
    announcements = _changes_heard(trusted)

    _ = await _trusted(trusted, browser)

    assert announcements.events == []


@final
class _RacedRepository(ApplicationTrustedDeviceStore):
    """A store where a rival request changes the validator just before this one does."""

    def __init__(self, *, rival_wins: bool) -> None:
        super().__init__()
        self._rival_wins = rival_wins

    @override
    async def rotate(
        self,
        device: TrustedDeviceInterface,
        expected_token_hash: str,
        token_hash: str,
        last_used_at: datetime,
    ) -> bool:
        if self._rival_wins:
            stored = await self.find(device.get_identifier())
            assert stored is not None
            _ = stored.rotate("a-rival-hash", last_used_at)
        return False
