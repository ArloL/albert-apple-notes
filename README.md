# Apple Notes for Albert

[Albert](https://albertlauncher.github.io/) plugin that puts Apple Notes into the global search: type any word from a note's title or text and the note shows up next to your apps, with the text around the match below its title. Enter opens it in Notes.

Raycast and Alfred only search notes behind a keyword, and other apps can't use Spotlight's Notes index. This plugin reads the Notes database directly (read-only) and re-indexes within 2 s of any change.

## Install

Requires macOS, Albert 35+ (Python interface 5.0) and Homebrew `python@3.14`, which Albert's Python plugin links against.

```sh
brew install python@3.14
git clone https://github.com/ArloL/albert-apple-notes \
  ~/Library/Application\ Support/albert/python/plugins/apple_notes
```

1. Give Albert **Full Disk Access** (System Settings → Privacy & Security), then restart it
2. Albert settings → Plugins: enable **Python**, then **Apple Notes**

The trigger `n ` limits results to notes.

## Limitations

- Locked notes: title only
- Notes in Recently Deleted are skipped
- Text inside attachments (PDFs, scans, drawings) isn't indexed
- The Notes database format is undocumented and may change with macOS updates

## Development

```sh
uv sync
uv run pytest            # includes a smoke test against your own Notes database, skipped without access
uv run ruff check . && uv run ruff format --check .
```

Albert loads `__init__.py` by file path without registering it in `sys.modules`; the tests load it the same way, against a stub `albert` module in `tests/stubs/`.
