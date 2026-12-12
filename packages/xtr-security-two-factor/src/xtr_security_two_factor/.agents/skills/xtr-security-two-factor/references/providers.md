# Providers and conditions

## A provider of your own

```python
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_two_factor import AuthenticationContextInterface, as_two_factor_provider


@as_two_factor_provider("sms", method=AuthenticationMethod.SMS)  # both required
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
        return AuthenticationMethod.SMS  # an RFC 8176 value: the one declared above
```

- `as_two_factor_provider(alias, method=...)` records the name and the method; the bundle
  registers the class and tags it `two_factor.provider` with both. A provider registered by a
  factory is tagged by hand, both named:
  `services.set(SmsTwoFactorProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms", method="sms")`
  (`TWO_FACTOR_PROVIDER_TAG` from `xtr_security_two_factor.decorator`); a tag with no `method`
  is refused at build, naming the service and the name.
- `TwoFactorConfig.second_factor_methods` left out is derived from the declared methods (`otp`
  for `totp` and `email`), plus `otp` while backup codes are on — a backup code records `otp`
  whatever the providers declare — plus `mfa` always (alone without a provider). Set it, and it
  is taken as written — list `mfa` to let a passkey sign-in manage factors — but must hold every
  declared method, and `otp` with backup codes on, or the build is refused naming the provider
  and its method, or backup codes.
- `mfa` counts as the second factor: a first factor stating it skips the step, is recent while
  its `mfa` proof is (`recency_requires_second_factor`), manages a held factor without
  `second_factor_required`, and gains no `otp` from a confirmation. `pop` / `hwk` with `user`
  alone is one factor. Any authenticator recording `mfa` is trusted as a multi-factor proof
  (NIST SP 800-63B-4 App. B: WebAuthn's UV flag): state it only when several factors were proven.
- A provider whose `get_authentication_method` returns another method than declared fails the
  step as its code is checked: `TwoFactorProviderMethodMismatchError` (an
  `AuthenticationError`), the code not checked. By hand, hand the registry the declared methods:
  `TwoFactorProviderRegistry({"sms": provider}, declared_methods={"sms": "sms"})`.
- Never `pwd` (`AuthenticationMethod.PASSWORD`): refused as a provider's method — declared or
  tagged — and in `second_factor_methods`, naming it. Nor any method a first factor of the
  application records: a provider sharing it makes that first factor alone pass for both.
- Providers are singletons: keep no per-request state. Read the user's factor through a
  repository, per realm.
- `needs_preparation` true: `prepare_authentication` runs once per pending sign-in, when the form
  is shown, or with `prepare_on_login` / `prepare_on_access_denied`. Rate-limit sending yourself.
- `validate_authentication_code` returns `False` for a wrong code; the step raises
  `InvalidTwoFactorCodeError`. Make the check single-use and constant-time.
- The shipped providers are `totp` (`TotpAuthenticatorTwoFactorProvider`) and `email`
  (`EmailTwoFactorProvider`), both recording `otp`.

## Codes by email

```python
from xtr_dependency_injection import configure, env
from xtr_security_two_factor.bundle import EmailConfig, EmailSendLimitConfig, TwoFactorConfig


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(
        email=EmailConfig(
            enabled=True,
            secret=env("TWO_FACTOR_EMAIL_SECRET"),  # 32 bytes at least, no other secret's
            sender="no-reply@example.com",
            lifetime=600,  # seconds a code lasts
            resend_interval=60,  # seconds between two codes sent for one thing; 1 at least
            send_limit=EmailSendLimitConfig(5),  # codes per user and purpose, an hour
            recipient_send_limit=EmailSendLimitConfig(3),  # enrolment codes per address, an hour
        ),
    )
```

- Needs the `mailer` extra and `MailerBundle` — or `email.mailer` naming an
  `AuthCodeMailerInterface` class of your own — a `StorageInterface` service, and every firewall's
  step counting its codes: the build is refused otherwise, naming what is missing.
- Enrol: `EmailEnrollment.begin(user, address)` sends an enrolment code and keeps the address
  begun; `.confirm(user, code)` makes it the user's, replacing the one before; `.resend(user)`,
  `.remove(user)`. `InvalidRecipientError` for an address that is none, a quoted mailbox or an
  address literal.
- A sign-in: the provider sends a code when the step prepares it (the form shown, or
  `prepare_on_login` / `prepare_on_access_denied`). A code is good once, for `lifetime`, spent by
  `max_attempts` wrong tries; a code sent to an address replaced since proves nothing.
- Again: `EmailCodeResender.resend(user, realm)`, served at `POST /2fa/email/resend`; the code
  page reads `Annotated[EmailResendContext, EmailResendForm()]` (path, wait, resent, send failed,
  masked address).
- The email: `subject`, `text_template`, `html_template` — `%%code%%`, `%%minutes%%` escaped in
  configuration — keys of the `two_factor` domain with the translation bundle active.
- One code per `resend_interval`, its slot claimed before sending: two requests at once send one
  email; `CodeGeneratorInterface.available_in(credential, purpose)` reads the wait. The limits
  count codes that went out (a refused send costs none); the address is counted as its mailbox —
  domain in punycode, unquoted, lower-cased, `+tag` dropped.
- `resend_interval=0` is refused at build. Within one process the slot and the limits hold as they
  are; with several processes, activate the lock bundle (xtr-lock) or each process claims and
  counts on its own.
- A transport refusing the email: `AuthCodeNotSentError`, logged with the error's type and the
  address masked; the form says the code could not be sent until one is, routes answer
  `503 {"error": "send_failed"}`, the live code stays unspent, and the slot stays used. A limit
  reached never fails a sign-in.
- `notify_factor_changes` (on): enrolling, replacing or removing a factor, issuing backup codes,
  or forgetting trusted browsers is told to the confirmed address — the old one when the address
  changes — whoever made the change: a route, a console command, or the application calling the
  services. A notice that fails for any reason is logged and fails nothing.
  The notice follows `FactorChangedEvent` (`xtr_security_http.event`), once per change, which the
  services storing the change announce — `TotpEnrollment`, `EmailEnrollment`,
  `BackupCodeManager.generate`, `TrustedDeviceManager.forget` / `forget_all`, the revoker — so a
  passkey or any other package's change announced on it is told to the address confirmed in the
  event's realm. `TwoFactorEnrolledEvent` / `TwoFactorRemovedEvent` are the routes' own, and send
  no notice; code storing a change through the repositories directly dispatches
  `FactorChangedEvent` itself.
- Low assurance only: not AAL2, not ASVS level 3, never where password reset uses the same
  mailbox. `amr` cannot tell an emailed code from an app's.

## Which provider is asked first

Providers are asked in registration order; with `multi_factor=True` every enrolled one is proven
in turn — and a backup code stands in for any of them, so backup codes alone prove one factor
however many are owed. A user class implementing `PreferredProviderInterface`
(`get_preferred_two_factor_provider()`) names the first; `TwoFactorConfig(two_factor_provider_decider=...)`
names a `TwoFactorProviderDeciderInterface` of the application's own. The code form's other
providers are `TwoFactorFormContext.other_provider_names`.

## Conditions

Before any provider is asked, the conditions decide whether a step starts; the first to say no
skips it and announces `TwoFactorAuthenticationSkippedEvent`, naming that condition
(`get_condition()`) — the user may hold no factor at all.

| Condition | Skips the step when |
|---|---|
| `AuthenticatedTokenCondition` | the first factor's token class is not in `security_tokens` — exact classes: a remembered sign-in, or a bearer credential's token deriving from `PostAuthenticationToken`; list your own authenticator's subclass |
| `IpWhitelistCondition` | the connection's address is in `ip_whitelist` (each entry an address or a CIDR network, one per entry — anything else stops the build) or the `ip_whitelist_provider`'s list |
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

Subscribe to the class; every sign-in event names its firewall. `TwoFactorAuthenticationRequiredEvent`,
`...FormEvent`, `...AttemptEvent`, `...SuccessEvent`, `...FailureEvent`, `...CompleteEvent`,
`...SkippedEvent`, `TwoFactorCodeCheckEvent`, `TwoFactorCodeValidEvent`,
`TwoFactorCodeInvalidEvent`, `TwoFactorCodeReusedEvent`, `BackupCodeConsumedEvent` (codes left),
`TrustedDeviceAddedEvent` (tell the user), `TrustedDeviceTheftEvent` (a copied trust cookie came
back; every trust of the user was forgotten). Beside them, naming the realm:
`EmailCodeSentEvent` (a code handed to the mailer), `TwoFactorEnrolledEvent` and
`TwoFactorRemovedEvent` (a factor changed through the step's routes).
