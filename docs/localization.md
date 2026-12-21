# Localization

The Nitrokey App uses Qt translation catalogs. It selects a catalog matching
the system locale at startup by default. The **Language** menu allows users to
select the system language, English, or any bundled translation. The selection
is saved locally. Choose **Restart App** in the confirmation dialog to apply
the selection immediately, or close the dialog and restart manually. When there is no
matching catalog, the original English strings are displayed. To temporarily
override the saved selection for testing:

```sh
NITROKEY_APP_LANGUAGE=de poetry run nitrokey-app2
NITROKEY_APP_LANGUAGE=en poetry run nitrokey-app2
```

All editable catalogs live in `nitrokeyapp/ui/i18n/nitrokey_*.ts`. English
is built into the application; German, Spanish, French, Italian and Russian
are bundled as compiled Qt catalogs. The order of preferred system UI
languages is respected, including English, with a language-only fallback
for regional variants. To refresh, translate and compile the catalogs:

```sh
make translations-update
# Edit the .ts files with Qt Linguist or a text editor.
make translations-release
make translations-check
make test
```

Create a new source catalog with `poetry run python ci-scripts/update-translations.py <language-code>`.
The language menu discovers valid compiled catalogs automatically. Commit both
source and compiled files: Makefile build targets and the Windows and macOS
packaging workflows recompile them automatically, while direct Poetry/pip or
Flatpak builds can use the checked-in catalogs without an additional build
dependency.

CI checks all messages, placeholders and compiled translations, runs the
device-free tests, and checks the wheel and source distribution on Linux,
Windows and macOS. The tests can also be run on systems without Make using
`poetry run python ci-scripts/update-translations.py check` and the
unittest command below.

Wrap Python UI messages in `tr("English source text")` from
`nitrokeyapp.i18n`. For dynamic messages, use named placeholders, for example
`tr("Version {version}").format(version=version)`. UI files are loaded using
Qt's built-in UI translation mechanism. Do not translate identifiers, values
that are compared in business logic, or user-supplied data. The password
algorithm selector stores identifiers separately from its visible labels.
Translate known device errors through `localize_error` and firmware warnings
through `localize_update_warning`, which use stable SDK enum values instead of
parsing diagnostic text. The original error details remain in the log;
unrecognized exceptions retain their original messages. The translation
layer does not change device behavior or authentication requirements.

The catalog checks and a non-destructive Qt UI smoke test can be run with:

```sh
QT_QPA_PLATFORM=offscreen poetry run python -m unittest discover -s tests -v
```

The Restart App button uses the saved menu preference, removing any temporary
language override from the restarted process. It waits for idle device workers
and does not restart during a firmware update. It restores the previously
selected device and tab (and settings section when available), or the Home
page if the device is no longer present. It does not retain PINs, passwords,
or unsaved changes. Some diagnostics and messages provided directly by
third-party libraries may remain in English.
