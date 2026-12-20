# Credits

Most xtr packages are translations into Python of PHP libraries: their design, their names and
much of their behaviour come from the projects below. Thank you to their authors and
contributors.

| Project | Translated into |
|---|---|
| [Symfony](https://symfony.com) | xtr-amqp-messenger, xtr-asset, xtr-cache, xtr-cache-contracts, xtr-clock, xtr-console, xtr-csp, xtr-dependency-injection, xtr-dotenv, xtr-event-dispatcher, xtr-event-dispatcher-contracts, xtr-http-client, xtr-http-client-contracts, xtr-http-foundation, xtr-http-kernel, xtr-jinja, xtr-lock, xtr-logging, xtr-mailer, xtr-messenger, xtr-mime, xtr-notifier, xtr-orm, xtr-orm-messenger, xtr-password-hasher, xtr-rate-limiter, xtr-recipes, xtr-remote-event, xtr-scheduler, xtr-security, xtr-security-core, xtr-security-csrf, xtr-security-http, xtr-serializer, xtr-service-contracts, xtr-slack-notifier, xtr-stopwatch, xtr-telegram-notifier, xtr-translation, xtr-translation-contracts, xtr-web-profiler, xtr-webhook, xtr-workflow |
| [MakerBundle](https://github.com/symfony/maker-bundle) | xtr-maker |
| [Twig](https://twig.symfony.com) | xtr-jinja |
| [GotenbergBundle](https://github.com/sensiolabs/GotenbergBundle) (SensioLabs) | xtr-gotenberg |
| [NelmioSecurityBundle](https://github.com/nelmio/NelmioSecurityBundle) (Nelmio) | xtr-csp |
| [Monolog](https://github.com/Seldaek/monolog) | xtr-logging |
| [PSR-3 Logger Interface](https://github.com/php-fig/log) (PHP-FIG) | xtr-logging-contracts |
| [PSR-7 HTTP Message Interfaces](https://github.com/php-fig/http-message) and [PSR-17 HTTP Factories](https://github.com/php-fig/http-factory) (PHP-FIG) | xtr-http-message-contracts |
| [nyholm/psr7](https://github.com/Nyholm/psr7) (Tobias Nyholm) and [php-http/psr7-integration-tests](https://github.com/php-http/psr7-integration-tests) (PHP HTTP Team) | xtr-http-message |
| [Flysystem](https://flysystem.thephpleague.com) and [FlysystemBundle](https://github.com/thephpleague/flysystem-bundle) | xtr-storage |
| [Doctrine Migrations](https://github.com/doctrine/migrations), [DoctrineBundle](https://github.com/doctrine/DoctrineBundle) and [DoctrineMigrationsBundle](https://github.com/doctrine/DoctrineMigrationsBundle) | xtr-orm |
| [Doctrine Data Fixtures](https://github.com/doctrine/data-fixtures) and [DoctrineFixturesBundle](https://github.com/doctrine/DoctrineFixturesBundle) | xtr-orm-fixtures |
| [LexikJWTAuthenticationBundle](https://github.com/lexik/LexikJWTAuthenticationBundle) | xtr-security-jwt |
| [thephpleague/oauth2-server](https://github.com/thephpleague/oauth2-server) (Alex Bilbie) and its token revocation and introspection [pull request #1473](https://github.com/thephpleague/oauth2-server/pull/1473) (Hafez Divandari) | xtr-security-oauth2-server, xtr-security-oauth2-server-core |
| [thephpleague/oauth2-server-bundle](https://github.com/thephpleague/oauth2-server-bundle) (Robin Chalas, Trikoder) | xtr-security-oauth2-server |
| [steverhoades/oauth2-openid-connect-server](https://github.com/steverhoades/oauth2-openid-connect-server) (Steve Rhoades) | xtr-security-openid-connect-server |
| [scheb/2fa](https://github.com/scheb/2fa) (Christian Scheb) | xtr-security-two-factor |
| [web-auth/webauthn-framework](https://github.com/web-auth/webauthn-framework) (Spomky-Labs) | xtr-security-webauthn |
| [Lithium](https://github.com/UnionOfRAD/lithium) (Union of RAD) and the gettext PO parser by Clemens Tolboom | xtr-translation |

All of them are released under the MIT license, except Twig and Lithium, released under the BSD
3-Clause license. Each package's `LICENSE` carries the copyright lines of the projects it was
translated from.
