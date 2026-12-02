# Contributing

The easiest — and most important — contribution is **better jokes**.

1. All rhetoric lives in [`maga/data/phrases.json`](maga/data/phrases.json). Add a line, open a PR. No Python required.
2. New distro slogans go into `SLOGANS` / `SHORT_NAMES` in [`maga/distro.py`](maga/distro.py).
3. New package managers: subclass `Adapter` in [`maga/pkg.py`](maga/pkg.py).

## House rules

- **The data stays real.** Never alter exit codes, error messages or security findings. Only the commentary is absurd.
- **Punch at software, not at people.** Distros, init systems, editors, package managers — fair game. Users, maintainers, groups of people — not.
- **No network, no dependencies.** Standard library only. Works offline on a fresh install.
- **No finding without a fix.** A finding without the real fact and the command to act on it is just noise.
- `maga drain`, `maga doge` and friends **never** remove or change anything themselves.

## Development

```bash
python3 -m pytest
python3 -m maga --demo fetch          # sample data, for testing output
python3 scripts/screenshots.py        # regenerate README screenshots (needs node + playwright)
```
