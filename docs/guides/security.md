# Protect a web application

A firewall claims a slice of the request space and says who a request comes
from. The access rules then say what that caller can reach. One configuration
file holds the firewalls, the user providers and the rules.

## Before you start

- Make a web application with the steps in
  [Create an application](../setup/new-application.md). The `--webapp` template
  installs `xtr-security` and lists `SecurityBundle`.
- Read [Build a web application](web-application.md), because a firewall runs
  over the request lifecycle.
- Confirm that the bundle is active:

  ```sh
  uv run shop debug:bundles
  ```

  The table shows `security` as `listed` and `active`.

## Procedure

### Hash a password

A user provider keeps the hash of a password, never the password.

1. Name the hasher of each user class in
   `src/shop/config/packages/security.py`:

   ```python
   from xtr_dependency_injection import configure
   from xtr_security_core import InMemoryUser
   from xtr_security.bundle import AutoHasherConfig, SecurityConfig


   @configure
   def security() -> SecurityConfig:
       return SecurityConfig(password_hashers={InMemoryUser: AutoHasherConfig()})
   ```

   `AutoHasherConfig` hashes with argon2id.
2. Hash the password:

   ```sh
   uv run shop security:hash-password
   ```

   The command asks for the password and shows the hash under
   `Password hash:`.
3. Copy the hash. The next task stores it.

> [!WARNING]
> Do not pass the password as an argument of the command. The shell history and
> the list of processes keep it. The command prompts for it, and it reads `-`
> from standard input.

### Declare the users

1. Add a provider to `SecurityConfig`. This provider declares its users in the
   configuration file:

   ```python
   from xtr_security_core import InMemoryUser
   from xtr_security.bundle import AutoHasherConfig, InMemoryUserProviderConfig, SecurityConfig

   USERS = {
       "ada": {"password": "$argon2id$v=19$m=65536,...", "roles": ["ROLE_ADMIN"]},
   }


   @configure
   def security() -> SecurityConfig:
       return SecurityConfig(
           password_hashers={InMemoryUser: AutoHasherConfig()},
           providers={"staff": InMemoryUserProviderConfig(users=USERS)},
       )
   ```

   Replace the value of `password` with the hash of the last task.
2. For users in a database, use `ServiceUserProviderConfig(service=MyProvider)`
   instead, and register `MyProvider` as a service.

### Add a firewall

1. Add a firewall that claims the paths below `/books`. Add `FIREWALL` to the
   same file, and change the `security` function:

   ```python
   from xtr_security.bundle import FirewallConfig, HttpBasicConfig

   FIREWALL = FirewallConfig(
       pattern=r"^/books",
       provider="staff",
       authenticators=(HttpBasicConfig(realm="shop"),),
   )


   @configure
   def security() -> SecurityConfig:
       return SecurityConfig(
           password_hashers={InMemoryUser: AutoHasherConfig()},
           providers={"staff": InMemoryUserProviderConfig(users=USERS)},
           firewalls={"main": FIREWALL},
       )
   ```

   `pattern` is a regular expression matched against the path of the request.
   `provider` names the provider of the last task. `HttpBasicConfig` reads the
   `Authorization: Basic` header of the request.
2. Describe the firewall:

   ```sh
   uv run shop debug:firewall main
   ```

   The command shows `Secured: yes` and
   `Entry point: HttpBasicAuthenticator`.

> [!NOTE]
> The bundle matches the firewalls in order, and the first match wins. A
> request that no firewall claims reaches the route with no caller.

### Add an access rule

A firewall says who the caller is. An access rule says what the caller must
hold.

1. Add the rule to the `security` function:

   ```python
   from xtr_security.bundle import AccessControlConfig


   @configure
   def security() -> SecurityConfig:
       return SecurityConfig(
           password_hashers={InMemoryUser: AutoHasherConfig()},
           providers={"staff": InMemoryUserProviderConfig(users=USERS)},
           firewalls={"main": FIREWALL},
           access_control=(AccessControlConfig(path=r"^/books", attribute="ROLE_ADMIN"),),
       )
   ```

   `attribute` is one role, `"IS_AUTHENTICATED"`, `"PUBLIC_ACCESS"` or an
   `"OAUTH2_SCOPE(...)"` string.
2. Put a narrow rule before a broad rule, because the bundle tries the rules in
   order.
3. Start the server:

   ```sh
   uv run shop-web
   ```

4. Ask for the protected path with no credentials:

   ```sh
   curl -si localhost:8000/books
   ```

   The answer is `401 Unauthorized` with
   `www-authenticate: Basic realm="shop"`.
5. Ask again with the credentials:

   ```sh
   curl -si -u ada localhost:8000/books
   ```

   `curl` asks for the password, and the answer is `200 OK`.
6. Push `Ctrl-C` to stop the server.

### Read the caller in a route

1. Ask for the caller with the `CurrentUser` dependency:

   ```python
   from typing import Annotated

   from xtr_security_core.user.user_interface import UserInterface
   from xtr_security_http import CurrentUser


   @router.get("/books/me", name="books_me")
   async def books_me(user: Annotated[UserInterface, CurrentUser()]) -> dict[str, str]:
       """Answer with the identifier of the caller."""
       return {"user": user.get_user_identifier()}
   ```

2. To protect one route instead of a path, add the `IsGranted` decorator below
   the decorator of the route:

   ```python
   from xtr_security_http import IsGranted


   @router.delete("/books/{isbn}", name="books_delete")
   @IsGranted("ROLE_ADMIN")
   async def books_delete(isbn: str) -> None: ...
   ```

### Keep the secrets out of the repository

Three configurations sign with a secret: the remember-me cookie, the login link
and the counting of the logins. The bundle never makes one.

1. Read each secret from the environment:

   ```python
   from xtr_dependency_injection import env
   from xtr_security.bundle import RememberMeConfig

   RememberMeConfig(secret=env("REMEMBER_ME_SECRET"))
   ```

2. Put the value in `.env.local`, which `.gitignore` excludes.

> [!WARNING]
> Never write a secret in `.env` or in a configuration file. Git tracks both
> files. The service that needs the secret fails at the first use, and it names
> the setting.

### Add a second factor

A second factor asks for a code after the password. The code comes from an
authenticator app, from an email or from a backup code. The
`xtr-security-two-factor` package adds this step to a firewall. The firewall
must keep a session, because the step keeps the first result there.

1. Add the package:

   ```sh
   uv run xtr-recipes recipes:add xtr-security-two-factor
   ```

   The recipe lists `TwoFactorBundle` and writes
   `src/shop/config/packages/two_factor.py` and
   `src/shop/config/routes/two_factor.py`. It also adds four variables to
   `.env`, with no value.
2. Make a key for each of the four variables:

   ```sh
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. Put the four values in `.env.local`, under the names
   `TWO_FACTOR_ENCRYPTION_KEY`, `TWO_FACTOR_THROTTLING_SECRET`,
   `TWO_FACTOR_TRUSTED_DEVICE_SECRET` and `TWO_FACTOR_EMAIL_SECRET`.
4. Change the firewall in `src/shop/config/packages/security.py`:

   ```python
   from xtr_dependency_injection import env
   from xtr_security.bundle import FirewallConfig, FormLoginConfig
   from xtr_security_two_factor.bundle import (
       TwoFactorAuthenticatorConfig,
       TwoFactorThrottlingConfig,
   )

   FIREWALL = FirewallConfig(
       pattern=r"^/",
       stateless=False,
       provider="staff",
       authenticators=(
           FormLoginConfig(login_path="/login"),
           TwoFactorAuthenticatorConfig(
               throttling=TwoFactorThrottlingConfig(secret=env("TWO_FACTOR_THROTTLING_SECRET")),
           ),
       ),
   )
   ```

   `FormLoginConfig` asks for the password. `TwoFactorAuthenticatorConfig`
   then asks for the code at `/2fa`.
5. Add the access rules to the `security` function, before the other rules:

   ```python
   @configure
   def security() -> SecurityConfig:
       return SecurityConfig(
           password_hashers={InMemoryUser: AutoHasherConfig()},
           providers={"staff": InMemoryUserProviderConfig(users=USERS)},
           firewalls={"main": FIREWALL},
           access_control=(
               AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
               AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
               AccessControlConfig(path=r"^/", attribute="IS_AUTHENTICATED_FULLY"),
           ),
       )
   ```

6. Register the storage that counts the codes, in `src/shop/services.py`:

   ```python
   from xtr_dependency_injection import as_service
   from xtr_rate_limiter import InMemoryStorage, StorageInterface


   @as_service
   def rate_limiter_storage() -> StorageInterface:
       """Count the codes of each account in this process."""
       return InMemoryStorage()
   ```

7. Write the page of the code form at `/2fa`. The `TwoFactorForm` dependency
   gives the page the names of the fields:

   ```python
   from typing import Annotated

   from xtr_security_two_factor import TwoFactorForm, TwoFactorFormContext


   @router.get("/2fa", name="two_factor_form")
   async def two_factor_form(
       form: Annotated[TwoFactorFormContext, TwoFactorForm()],
   ) -> dict[str, object]:
       """Answer with the fields of the code form."""
       return {"action": form.check_path, "field": form.auth_code_parameter_name}
   ```

8. Describe the firewall:

   ```sh
   uv run shop debug:firewall main
   ```

   The command shows the `two_factor` authenticator.

> [!WARNING]
> Use `IS_AUTHENTICATED_FULLY` for each page that needs a full sign-in. A user
> who gave only the password satisfies `IS_AUTHENTICATED`.

> [!NOTE]
> The `email` provider sends the code by email. NIST SP 800-63B-4 does not
> accept email as an out-of-band authenticator, and ASVS level 3 forbids it.
> Thus, use the email provider only for low-assurance step-up and for account
> recovery. Do not use it when the password reset goes to the same mailbox.

The
[xtr-security-two-factor README](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-two-factor)
shows the enrolment of an app and of an email address. It also shows the
routes of the step, the backup codes and the trusted browsers.

### Sign in with a passkey

A passkey is a key pair that the device of the user keeps. The browser signs with the key, and
the user types no secret. The `xtr-security-webauthn` package adds this sign-in to a firewall.
The firewall must keep a session, because the sign-in keeps its options there.

1. Add the package:

   ```sh
   uv run xtr-recipes recipes:add xtr-security-webauthn
   ```

   The recipe lists `WebauthnBundle` and writes `src/shop/config/packages/webauthn.py` and
   `src/shop/config/routes/webauthn.py`. It also adds three variables to `.env`, with no value.
2. Put the domain of the site in `.env`, under the name `WEBAUTHN_RP_ID`.
3. Make a key for each of the two secrets:

   ```sh
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

4. Put the two values in `.env.local`, under the names `WEBAUTHN_OPTIONS_THROTTLING_SECRET` and
   `WEBAUTHN_FAKE_CREDENTIALS_SECRET`.
5. Change the firewall in `src/shop/config/packages/security.py`:

   ```python
   from xtr_dependency_injection import env
   from xtr_security.bundle import FirewallConfig, FormLoginConfig
   from xtr_security_two_factor.bundle import (
       TwoFactorAuthenticatorConfig,
       TwoFactorThrottlingConfig,
   )
   from xtr_security_webauthn.bundle import OptionsThrottlingConfig, WebauthnAuthenticatorConfig

   FIREWALL = FirewallConfig(
       pattern=r"^/",
       stateless=False,
       provider="staff",
       entry_point="form_login",
       authenticators=(
           FormLoginConfig(login_path="/login"),
           TwoFactorAuthenticatorConfig(
               throttling=TwoFactorThrottlingConfig(secret=env("TWO_FACTOR_THROTTLING_SECRET")),
           ),
           WebauthnAuthenticatorConfig(
               login_path="/login",
               realm="default",
               options_throttling=OptionsThrottlingConfig(
                   secret=env("WEBAUTHN_OPTIONS_THROTTLING_SECRET"),
               ),
           ),
       ),
   )
   ```

   The passkey joins the form login and the second step on the one firewall. The form login and
   the passkey both send an unauthenticated request to a page. Name the one to use in
   `entry_point`. Set the passkey's `realm` to the step's. The same guard then weighs a passkey
   change and the step's own enrolment.

   A script asks `/login/passkey/options` for the options. The script sends the answer of the
   browser to `/login/passkey/check`.
6. Change the access rules in the `security` function. Keep the earlier rules and put the passkey
   rules first:

   ```python
   @configure
   def security() -> SecurityConfig:
       return SecurityConfig(
           password_hashers={InMemoryUser: AutoHasherConfig()},
           providers={"staff": InMemoryUserProviderConfig(users=USERS)},
           firewalls={"main": FIREWALL},
           access_control=(
               AccessControlConfig(path=r"^/login/passkey", attribute="PUBLIC_ACCESS"),
               AccessControlConfig(path=r"^/account/passkeys", attribute="IS_AUTHENTICATED_FULLY"),
               AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
               AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
               AccessControlConfig(path=r"^/", attribute="IS_AUTHENTICATED_FULLY"),
           ),
       )
   ```

7. Count the requests for options in the storage you already registered. The `rate_limiter_storage`
   of the second step counts them too: one `StorageInterface` serves both, so register no second
   one.

8. Write the page of the passkeys at `/account/passkeys`. The `PasskeyManagement` dependency
   gives the page the passkeys of the user and the paths of the routes:

   ```python
   from typing import Annotated

   from xtr_security_webauthn.decorator import PasskeyManagement, PasskeyManagementContext


   @router.get("/account/passkeys", name="passkeys")
   async def passkeys(
       context: Annotated[PasskeyManagementContext, PasskeyManagement()],
   ) -> dict[str, object]:
       """Answer with the passkeys of the user and the paths of the routes."""
       return {"passkeys": list(context.passkeys), "paths": dict(context.paths)}
   ```

9. Describe the firewall:

   ```sh
   uv run shop debug:firewall main
   ```

   The command shows the form login as the entry point, with the passkey and the second step
   beside it.

> [!WARNING]
> Do not let another origin send requests with credentials to the passkey paths. The routes
> accept only JSON, and a CORS policy with credentials removes that protection.

> [!NOTE]
> A passkey that verifies the user, for example with a fingerprint, proves two factors. NIST SP
> 800-63B-4 puts it at AAL2. A passkey that only tests the presence of the user proves one
> factor.

The
[xtr-security-webauthn README](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-webauthn)
shows the routes, the Signal API, the decoys and the storage of the passkeys.

## Next step

- [Test an application](testing.md) drives a protected route in a test.
- [Configure a bundle](configuration.md) changes a configuration value for one
  environment.
- The
  [xtr-security README](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security)
  describes every field of `SecurityConfig` and the nine authenticators. It
  also describes the token handlers, the stateful firewalls, the logout, the
  login throttling and the switch of a user.
- The
  [xtr-security-http README](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-http)
  describes the HTTP edge: the authenticators, the passports and the badges.
- The
  [xtr-security-core README](https://github.com/xterr/python-xtr/tree/main/packages/xtr-security-core)
  describes the users, the tokens, the voters and the decision manager.
- The [API reference](https://xterr.github.io/python-xtr/api/xtr_security/)
  lists every class of the bundle.
