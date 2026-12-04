# Commands

With xtr-console installed and `TranslationBundle` active. The directories are the bundle's:
`default_path`, `paths`, each active bundle's `translations`; the code searched is `code_paths`.

| Command | Does | Notable options |
|---|---|---|
| `debug:translation <locale> [bundle]` | each message the code uses or the files hold, marked missing, unused or the same as its fallback | `--domain`, `--only-missing`, `--only-unused`, `--all`; exit code 65 missing, 66 unused, 68 fallback, combined |
| `translation:extract <locale> [bundle]` | the messages the code uses, merged into the files | `--force` writes, `--dump-messages` prints, `--clean`, `--format xlf12`, `--prefix`, `--as-tree` |
| `lint:translations` | formats every message of each locale's catalogue | `--locale` (repeatable) |
| `lint:xliff <path>...` | checks XLIFF files against their schemas | `--format txt|json|github`; `-` reads standard input |
| `translation:push [provider]` | sends the local translations to a provider | `--force`, `--delete-missing`, `--domains`, `--locales` |
| `translation:pull [provider]` | writes a provider's translations locally | `--force`, `--intl-icu`, `--format`, `--as-tree` |
| `translation:update-xliff-sources` | writes the default locale's text as each XLIFF unit's source | `--format`, `--domains`, `--locales` |

`debug:translation` and `translation:extract` refuse to run when `code_paths` is empty and no
bundle is named, naming the setting to configure.
