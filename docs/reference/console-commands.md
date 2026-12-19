# Console commands

This page lists the console commands of the xtr packages. A bundle adds its
commands to the console of the application when the bundle is active. Run a
command with the console script of the application:

```sh
uv run shop debug:bundles
```

To see the commands of your application, run `uv run shop list`. To see the
arguments and the options of one command, add `--help`:

```sh
uv run shop orm:migrations:migrate --help
```

The `xtr-cli` and `xtr-recipes` commands are different. They have their own
console scripts, because they change the project and do not need its kernel.

## Project tools

| Command | Package | What it does |
|---|---|---|
| `xtr new` (`project:new`) | `xtr-cli` | Makes an application in a new directory. |
| `xtr init` (`project:init`) | `xtr-cli` | Makes an application in the current directory. |
| `xtr serve` (`server:start`) | `xtr-cli` | Serves the web application of the current project. The `.xtr.local.toml` file sets the port, the host and the workers. |
| `xtr server:stop` | `xtr-cli` | Stops the web servers and the workers of the current project. The `--all` option stops those of every project. |
| `xtr server:list` | `xtr-cli` | Shows the web servers and the workers that are up, in every project, with the address and the process id of each. |
| `recipes:add` | `xtr-recipes` | Adds a requirement to the project, then applies the recipes that it brings. The `--dev` option puts the requirement in the `dev` group. |
| `recipes:remove` | `xtr-recipes` | Removes a dependency, then undoes its recipe. |
| `recipes:sync` | `xtr-recipes` | Applies new recipes, applies changed recipes again and undoes the recipes of removed packages. |
| `recipes:install` | `xtr-recipes` | Applies the recipe of one package again. |
| `recipes:show` | `xtr-recipes` | Lists the recipes of the project, or shows one recipe. |

Run the `xtr-cli` commands with `uvx xtr-cli <command>`, or with `xtr <command>`
after `uv tool install xtr-cli`. Run the `xtr-recipes` commands with
`uv run xtr-recipes <command>` in the project.

## Diagnostics

| Command | Package | What it does |
|---|---|---|
| `debug:assets` | `xtr-asset` | Lists the asset packages, with the prefix or base URLs, the manifest, the cache policy and the dev server of each. With a path, it shows the URL of that path in each package, or the closest names when no package knows it. |
| `debug:boot` | `xtr-console` | Shows the time that each phase of the kernel build took, the modules that each phase loaded, and the peak memory. |
| `debug:bundles` | `xtr-console` | Lists each bundle that the kernel found, and the installed bundles that are not active. It also lists the modules that the kernel ignores because a package is missing. |
| `debug:config` | `xtr-console` | Shows the configuration of each bundle, or of one bundle. |
| `debug:container` | `xtr-console` | Lists the services of the container. The `--tag` option selects the services with a tag. |
| `debug:dotenv` | `xtr-dotenv` | Lists each environment file, and the value of each variable in each file. |
| `debug:event-dispatcher` | `xtr-event-dispatcher` | Lists the listeners of each event in the sequence that they run. |
| `debug:jinja` | `xtr-jinja` | Lists the functions, filters, tests and globals of the template environment, and the folders of each template namespace. With a template name, it shows the file that the environment loads and the files that this file replaces. The `--filter` option keeps the entries that have a text in their name. The `--format` option selects `txt` or `json`. |
| `debug:router` | `xtr-http-kernel` | Lists the routes of the web application in the sequence that the router tries them. |
| `debug:firewall` | `xtr-security` | Lists the firewalls, or shows the parts of one firewall. |
| `debug:scheduler` | `xtr-scheduler` | Lists the schedules and their recurring messages, with the time of the next run. |

## Application tasks

| Command | Package | What it does |
|---|---|---|
| `assets:check` | `xtr-asset` | Reads the manifest of each asset package and checks that each file the manifest names exists in the folder that the package serves. It exits with `1` when a manifest is missing or invalid, or a file is missing. The `--package` option checks one package. Run it in CI and as a release step. |
| `dotenv:dump` | `xtr-dotenv` | Compiles the environment files of one environment into one JSON file. |
| `router:match` | `xtr-http-kernel` | Shows the route that a path and a method find. It does not serve a request. |
| `api:openapi:export` | `xtr-http-kernel` | Writes the OpenAPI description of the web application, as JSON or, with the `yaml` extra, as YAML. |
| `lint:jinja` | `xtr-jinja` | Compiles templates and shows the first syntax error of each template. It checks the files, the folders or the namespaces that you name, `-` for the standard input, or each template folder of each namespace. It exits with `1` when a template has an error. The `--format` option selects `txt`, `json` or `github`, and the `--excludes` option skips folders. |
| `messenger:consume` | `xtr-messenger` | Receives messages from the transports that you name, until you stop it. |
| `workflow:dump` | `xtr-workflow` | Writes a workflow as the source of a diagram. |

## Code generators

All these commands are in the `xtr-maker` package. The package is a development
dependency, so a deployment without the development dependencies has none of
these commands. Each command is in the console only when the bundle of its
library is active.

| Command | What it writes |
|---|---|
| `make:message` | A message, and the handler of that message. |
| `make:schedule` | The provider of a schedule. |
| `make:webhook` | The parser of a webhook, the consumer of its events, and its route. |
| `make:entity` | An entity and its repository, or new properties on an entity that exists. |
| `make:command` | A console command class. |
| `make:listener` | A listener of one event, or a subscriber of one event. |
| `make:migration` | A revision of the differences between the database and the table definitions. |
| `make:fixtures` | A fixture class that adds data to the database. |

`make:command` needs only the console bundle. The seven other commands need the
bundle of the library that they write code for. The
[Generate code](../guides/generate-code.md) guide shows one flow, and the
[xtr-maker README](https://github.com/xterr/python-xtr/tree/main/packages/xtr-maker)
describes each argument and each option.

## Cache

| Command | Package | What it does |
|---|---|---|
| `cache:pool:list` | `xtr-cache` | Lists the cache pools. |
| `cache:pool:clear` | `xtr-cache` | Clears cache pools. |
| `cache:pool:delete` | `xtr-cache` | Deletes one item from a cache pool. |
| `cache:pool:invalidate-tags` | `xtr-cache` | Invalidates cache tags in each pool that has tags, or in the pools that you name. |
| `cache:pool:prune` | `xtr-cache` | Removes the expired values from cache pools. |

## Database

All these commands are in the `xtr-orm` package.

| Command | What it does |
|---|---|
| `orm:database:create` | Creates the database of a connection on its server. |
| `orm:database:drop` | Drops the database of a connection from its server. |
| `orm:run-sql` | Runs a statement and shows the result. |
| `orm:schema:update` | Brings the database schema to the table definitions, without a revision. |
| `orm:schema:validate` | Tells if the mapping is valid and the schema matches the table definitions. |
| `orm:migrations:status` | Shows the state of the database against its revisions. |
| `orm:migrations:list` | Lists each revision, and shows if the database has it. |
| `orm:migrations:current` | Shows the revisions that the database has now. |
| `orm:migrations:latest` | Shows the revisions that no other revision follows. |
| `orm:migrations:up-to-date` | Tells if the database has each revision. |
| `orm:migrations:migrate` | Moves the database up or down to a revision. |
| `orm:migrations:execute` | Runs only the revisions that you select, up or down. |
| `orm:migrations:diff` | Writes a revision of the differences between the database and the table definitions. |
| `orm:migrations:generate` | Writes an empty revision that you complete. |
| `orm:migrations:dump-schema` | Writes a first revision that creates each table of a database. |
| `orm:migrations:version` | Records revisions as applied or not applied. It runs no revision. |
| `orm:migrations:rollup` | Records the one remaining revision as the only applied revision. |

> [!WARNING]
> `orm:database:drop` deletes the database and all its data. Make a backup
> before you use it on a database that has data you need.

## Fixtures

| Command | Package | What it does |
|---|---|---|
| `orm:fixtures:load` | `xtr-orm-fixtures` | Empties the tables of a connection, then loads each fixture of the application in one transaction. |

`xtr-orm-fixtures` is a development dependency. The command is in the console
only where the fixtures bundle is active, usually in `dev` and `test`. The
`--append` option adds data and empties no table. The `--dry-run` option does all
of the work, then cancels all of the changes.

> [!WARNING]
> Use `orm:fixtures:load` only on a database that has no data you need. It
> deletes each row of the tables that the application maps.

## Security

| Command | Package | What it does |
|---|---|---|
| `security:hash-password` | `xtr-password-hasher` | Hashes a password with the hasher that the configuration selects. |
| `security:oidc:generate-token` | `xtr-security-http` | Makes the access token that a firewall signs, and shows it. |
| `jwt:generate-keypair` | `xtr-security-jwt` | Makes a signing key. It shows the private key and the public key set. |
| `jwt:check-config` | `xtr-security-jwt` | Signs a test token and reads it again, to prove that the keys work. |
| `jwt:generate-token` | `xtr-security-jwt` | Loads a user and shows a token signed for that user. |
| `oauth2-server:create-client` | `xtr-security-oauth2-server` | Adds a client, and shows its secret one time. |
| `oauth2-server:list-clients` | `xtr-security-oauth2-server` | Lists the clients. It hides their secrets. |
| `oauth2-server:update-client` | `xtr-security-oauth2-server` | Changes the registration of a client, or turns it on or off. |
| `oauth2-server:delete-client` | `xtr-security-oauth2-server` | Deletes the registration of a client. |
| `oauth2-server:generate-keypair` | `xtr-security-oauth2-server` | Makes a signing key pair and writes it to the configured location. |
| `oauth2-server:clear-expired-tokens` | `xtr-security-oauth2-server` | Deletes each issued credential that has expired. |

> [!CAUTION]
> `oauth2-server:create-client` shows the secret of the client only one time.
> Copy the secret to a safe location before you close the terminal.
