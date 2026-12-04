# Catalogue formats

A file holds one domain in one locale: `<domain>.<locale>.<format>`, the domain itself possibly
dotted (`admin.users.fr.json` is the `admin.users` domain). An ICU domain ends in `+intl-icu`:
`messages+intl-icu.fr.yaml`.

| Format | Extensions | Loader / dumper | Notes |
|---|---|---|---|
| YAML | `yaml`, `yml` | `YamlFileLoader` / `YamlFileDumper` | the `yaml` extra; nested keys read as dotted ids; read safely, aliases bounded |
| JSON | `json` | `JsonFileLoader` / `JsonFileDumper` | nested keys read as dotted ids |
| XLIFF | `xlf`, `xliff` | `XliffFileLoader` / `XliffFileDumper` | the `xliff` extra; 1.2 and 2.0, schema-checked, no document type allowed |
| gettext | `po`, `mo` | `PoFileLoader`, `MoFileLoader` / `PoFileDumper`, `MoFileDumper` | fuzzy entries dropped; plural forms joined with `|` |
| CSV | `csv` | `CsvFileLoader` / `CsvFileDumper` | `id;translation` rows, `#` lines skipped |
| INI | `ini` | `IniFileLoader` / `IniFileDumper` | `id = translation`, `%` read as written |
| Qt | `ts` | `QtFileLoader` / `QtFileDumper` | the `<context>` named as the domain |
| memory | — | `ArrayLoader` | a mapping; such a catalogue is never cached |

A format of your own is a `LoaderInterface` (`load(resource, locale, domain)` returning a
`MessageCatalogue`) — or a `FileLoader` subclass implementing `_load_resource` — and a
`DumperInterface`, or a `FileDumper` subclass implementing `format_catalogue` and
`_get_extension`. Under the bundle, tag the loader `translation.loader` and the dumper
`translation.dumper`, with the extension as `alias`.
