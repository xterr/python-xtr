# Providers and conditions

## A provider of your own

```python
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_two_factor import AuthenticationContextInterface, as_two_factor_provider


@as_two_factor_provider("sms")
class SmsTwoFactorProvider:
    async def begin_authentication(
        self, context: AuthenticationContextInterface
    ) -> bool: ...  # does context.get_user() have this factor in context.get_realm()?

    def needs_preparation(self) -> bool:
        return True  # a code is sent before the form is shown

    async def prepare_authentication(self, user: UserInterface, realm: str) -> None: ...

    async def validate_authentication_code(
        self, user: UserInterface, authentication_code: str, realm: str
    ) -> bool: ...

    def get_authentication_method(self) -> str:
        return "sms"  # an RFC 8176 value, recorded as the proof
```

- `as_two_factor_provider` records the name; the bundle registers the class and tags it
  `two_factor.provider`. A provider registered by a factory is tagged by hand:
  `services.set(SmsTwoFactorProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms")`
  (`TWO_FACTOR_PROVIDER_TAG` from `xtr_security_two_factor.decorator`).
- Providers are singletons: keep no per-request state. Read the user's factor through a
  repository, per realm.
- `needs_preparation` true: `prepare_authentication` runs once per pending sign-in, when the form
  is shown, or with `prepare_on_login` / `prepare_on_access_denied`. Rate-limit sending yourself.
- `validate_authentication_code` returns `False` for a wrong code; the step raises
  `InvalidTwoFactorCodeError`. Make the check single-use and constant-time.
- The shipped provider is `totp` (`TotpAuthenticatorTwoFactorProvider`, method `otp`).

## Which provider is asked first

Providers are asked in registration order; with `multi_factor=True` every enrolled one is proven
in turn — and a backup code stands in for any of them, so backup codes alone prove one factor
however many are owed. A user class implementing `PreferredProviderInterface`
(`get_preferred_two_factor_provider()`) names the first; `TwoFactorConfig(two_factor_provider_decider=...)`
names a `TwoFactorProviderDeciderInterface` of the application's own. The code form's other
providers are `TwoFactorFormContext.other_provider_names`.

## Conditions

Before any provider is asked, the conditions decide whether a step starts; the first to say no
skips it and announces `TwoFactorAuthenticationSkippedEvent`.

| Condition | Skips the step when |
|---|---|
| `AuthenticatedTokenCondition` | the first factor's token class is not in `security_tokens` (a remembered sign-in, a switched user) |
| `IpWhitelistCondition` | the connection's address is in `ip_whitelist` or the `ip_whitelist_provider`'s list |
| `MultiFactorProofCondition` | the first factor's `AuthenticationMethodBadge` states `mfa` (a passkey checking its holder) |
| `TrustedDeviceCondition` | the browser is trusted for this user, realm and firewall, and no re-authentication is pending — one a pending step put back stays until a code is proven on the session, so an abandoned step leaves the next login there owing the code too |

```python
from xtr_security_two_factor import AuthenticationContextInterface, TwoFactorConditionInterface


class OfficeHoursCondition(TwoFactorConditionInterface):
    async def should_perform_two_factor_authentication(
        self, context: AuthenticationContextInterface
    ) -> bool:
        return True  # False skips the second step for this sign-in
```

Register it as a service — a class deriving from `TwoFactorConditionInterface` is tagged
`two_factor.condition` without being told — or name it in `TwoFactorConfig(two_factor_condition=...)`.
It is asked after the built-in ones.

## Events

Subscribe to the class; every event names its firewall. `TwoFactorAuthenticationRequiredEvent`,
`...FormEvent`, `...AttemptEvent`, `...SuccessEvent`, `...FailureEvent`, `...CompleteEvent`,
`...SkippedEvent`, `TwoFactorCodeCheckEvent`, `TwoFactorCodeValidEvent`,
`TwoFactorCodeInvalidEvent`, `TwoFactorCodeReusedEvent`, `BackupCodeConsumedEvent` (codes left),
`TrustedDeviceAddedEvent` (tell the user), `TrustedDeviceTheftEvent` (a copied trust cookie came
back; every trust of the user was forgotten).
