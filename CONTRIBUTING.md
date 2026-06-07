# Contributing

Thanks for helping improve `context-window-packer`.

## Development Setup

```bash
python -m pip install -e .
python -m unittest discover -s tests
```

The project targets Python 3.9 and newer. Runtime code should prefer the Python standard library and avoid heavy dependencies unless there is a clear maintenance benefit.

## Code Style

- Keep behavior deterministic and offline by default.
- Keep public CLI output stable enough for CI use.
- Use type hints that are valid at runtime on Python 3.9.
- Add focused tests for scanner, filtering, selection, reporting, findings, and CLI exit behavior when changing those areas.
- Do not commit generated caches, local reports, credentials, personal data, or large binary fixtures.

## Security Reports

Please report suspected security issues privately to the maintainers of your own fork or distribution channel. This local project template does not assume a hosted issue tracker.

## Release Checklist

1. Run `python -m unittest discover -s tests`.
2. Run the CLI against a small repository and inspect Markdown and JSON output.
3. Update `CHANGELOG.md`.
4. Confirm examples and README commands still work.
