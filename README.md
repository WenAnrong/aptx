# aptx

An apt wrapper that **recommends similar software** after you install or remove packages.

- `aptx update` — updates package lists **and** rebuilds a local SQLite recommendation cache
- `aptx install <pkg>` — installs the package, then recommends **3 similar packages**
- `aptx remove <pkg>` — removes the package, then recommends **2 similar packages**
- Every other `apt` command (`show`, `search`, `list`, `upgrade`, ...) is passed straight through to the system `apt`

Recommendations are shown one by one and confirmed with `y/N` (Enter = skip). The UI automatically switches between **Chinese and English** based on your system locale (`LANG` starting with `zh` → Chinese).

## Why this exists

Package descriptions already live in the package lists on your disk (the same data `apt` reads).
`aptx` simply caches that metadata in SQLite during `update` so recommendations are instant, and
matches "similar" packages using Debian's **debtags** (`use::`, `role::`, ...), falling back to the
`Section` field when debtags is not installed.

## Requirements

| System | Version                          |
| ------ | -------------------------------- |
| Debian | >= 12 (bookworm)                 |
| Ubuntu | >= 22.04 LTS (jammy, noble, ...) |

Needs `python3-apt` (installed automatically via the `.deb`).

## Install

### Option A — `.deb` package (recommended)

Download `aptx_<version>_all.deb` from [Releases](https://github.com/your-name/aptx/releases), then:

```bash
sudo apt install ./aptx_<version>_all.deb
```

### Option B — install script

```bash
sudo ./install.sh
```

### Option C — run from source (no install)

```bash
./aptx --help        # needs python3-apt on the system
```

## Usage

```bash
sudo aptx update              # update sources + rebuild recommendation cache
sudo aptx install vim         # install, then recommend 3 similar editors
sudo aptx remove vim          # remove, then recommend 2 similar editors

aptx search editor            # passed through to `apt search editor`
aptx show vim                 # passed through to `apt show vim`
```

## How it works

1. `aptx update` runs `apt update`, then walks `apt.Cache()` and writes
   `name / short description / long description / section / installed / priority / essential`
   into `/var/lib/aptx/cache.db` (SQLite).
2. Before recommending, `aptx` checks the cache age. If it is missing or older than 7 days it
   asks you to run `aptx update` first.
3. On `install`/`remove`, it looks up same-section candidates from the cache, ranks them by
   **debtags tag overlap** (falling back to section + priority), and excludes already-installed
   and essential packages.
4. Candidates are shown one by one with `y/N`; confirmed ones are installed together in a single
   `apt` transaction.

## Build the .deb

```bash
./deb/build_deb.sh 0.1.0     # produces aptx_0.1.0_all.deb
```

## Release

Pushing a `v*` tag builds the `.deb` in CI and creates a GitHub Release automatically:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The `.deb` is attached to the Release as an asset and is never committed to the repo.

## Development

```bash
python3 -m unittest discover -v      # unit tests (no root needed)
# integration test (root + python3-apt):
sudo python3 -m unittest tests.test_integration -v
```

CI runs the full test suite on `debian:12`, `debian:13`, `ubuntu:22.04` and `ubuntu:24.04`
containers (see `.github/workflows/test.yml`).

## License

MIT
