# Development

## 1. Clone the repository

```bash
git clone https://github.com/MarkusThill/bitbully-databases.git
cd bitbully-databases
```

## 2. Install uv

The project uses [uv](https://docs.astral.sh/uv/) to manage the development
environment. On Linux and macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

See the [installation guide](https://docs.astral.sh/uv/getting-started/installation/)
for Windows and other options.

## 3. Install development dependencies

```bash
uv sync --python 3.12 # the Python version used in CI
```

Later, a plain `uv sync` is enough to update the environment.

This creates `.venv` and installs `bitbully-databases` in editable mode, plus
the development tools (Ruff, ty, pytest, coverage, Commitizen, prek, pydoclint
and Zensical) in the versions recorded in `uv.lock`.

Prefix commands with `uv run` to run them in this environment. You can also
activate it with `source .venv/bin/activate` (Windows: `.\.venv\Scripts\activate`)
and leave the prefix out.

If uv warns that it failed to hardlink files, its cache and the project are on
different filesystems, which is common in Codespaces and containers. The
installation still works. Set `UV_LINK_MODE=copy` to hide the warning.

If you have an older `venv/` created with pip, deactivate it first. Delete it
only after reinstalling the Git hooks in the next step, because the old hooks
may still point to it.

### Changing dependencies

Development dependencies are listed under `[dependency-groups]` in
`pyproject.toml`. Commit `uv.lock` together with every dependency change; CI
fails if the two do not match.

```bash
uv add --dev <package>               # add a development dependency
uv lock --upgrade-package <package>  # update one locked package
uv lock --upgrade                    # update all locked packages
```

## 4. Install Git hooks (prek)

Prek reads `.pre-commit-config.yaml`. The type-check hook calls `uv`, so `uv`
must be on your `PATH`.

```bash
uv run prek install --hook-type pre-commit --hook-type commit-msg --hook-type pre-push
```

This activates:

- **pre-commit stage**: formatting, linting, and static checks before each commit
- **commit-msg**: Commitizen / conventional commit message validation
- **pre-push**: Commitizen branch and commit checks before pushing

To run all hooks manually, as CI does:

```bash
uv run prek run --all-files
```

To run the type checker directly:

```bash
uv run ty check src/bitbully_databases
```

To update the pinned hook revisions in `.pre-commit-config.yaml`:

```bash
uv run prek update
```

## 5. Running tests

```bash
uv run pytest tests/ -vv
```

To test with another Python version without changing `.venv`:

```bash
uv run --isolated --python 3.11 --no-dev --group test pytest tests/
```

Run with coverage:

```bash
uv run pytest tests/ --cov=bitbully_databases --cov-report=term-missing
```

## 6. Building the package locally (optional)

Build the source distribution and the wheel:

```bash
rm -rf dist/ # remove old builds
uv build
```

Run the tests against the built wheel instead of the source folder. This also
catches files, such as the databases, that are missing from the package:

```bash
uv run --isolated --no-project --python 3.12 --with dist/*.whl --with pytest pytest tests/
```

Check the package metadata and the README rendering:

```bash
uvx twine check --strict dist/*
```

## 7. Documentation (Zensical)

Zensical builds and serves the documentation site. It reads the existing
`mkdocs.yml` configuration; the filename is retained for compatibility, but
MkDocs is no longer used.

```bash
uv run zensical build   # writes the site to site/
uv run zensical serve   # preview at http://127.0.0.1:8000
```

# GitHub Actions

The workflows are found under `.github/workflows/`.

- **Build** (`wheels.yml`) runs on pull requests to `master`. It builds the
  wheel and the sdist and tests the wheel on Linux, macOS, and Windows for all
  supported Python versions. Pull-request and manually started runs do not
  publish packages. Pushing a version tag starting with `v` publishes stable
  releases to PyPI and prereleases to TestPyPI.
- **Lint and type check** (`lint.yml`) runs the prek hooks, including Ruff and
  ty, on pull requests and on pushes to `master`.
- **Generate Documentation** (`docs.yml`) builds the Zensical site on pull
  requests without deploying it. Stable version tags build and deploy it.

Every release contains the databases (about 18 MB each for the wheel and the
sdist), so keep the number of releases low. To publish documentation changes
without a release, start the documentation workflow manually on `master`:

```bash
gh workflow run docs.yml --ref master
```

# Contributing

Contributions are welcome! Follow these steps:

1. Fork the repository.
2. Create a new branch for your changes:
   ```bash
   git checkout -b feature-name
   ```
3. [Install uv](#2-install-uv), then the development dependencies:
   ```bash
   uv sync
   ```
4. Install prek hooks:
   ```bash
   uv run prek install --hook-type pre-commit --hook-type commit-msg --hook-type pre-push
   ```
5. Commit your changes:
   ```bash
   git commit -m "feat: Add feature or fix description"
   ```
6. Push to your branch:
   ```bash
   git push origin feature-name
   ```
7. Open a pull request.

# Merging and Releasing

Merging a pull request does not publish a release. The workflow in
`.github/workflows/wheels.yml` publishes only when a version tag starting with
`v` is pushed. After the pull request has been reviewed and its required checks
pass:

1. Merge the pull request into `master` using GitHub or `gh pr merge`.
2. Update the local branch and make sure it is clean:

   ```bash
   git switch master
   git pull --ff-only origin master
   git status --short
   ```

3. Preview the version bump, then apply it. Commitizen selects the bump from
   the conventional commits since the previous tag; review the preview and use
   an explicit option such as `--increment minor` only when that is the
   intended release level.

   ```bash
   uv run cz bump --dry-run
   uv run cz bump
   ```

   `cz bump` updates `pyproject.toml`, `uv.lock`, `src/bitbully_databases/__init__.py`
   and `docs/CHANGELOG.md`, creates a release commit, and adds the
   corresponding `v...` tag. Check the resulting commit and tag before
   publishing them:

   ```bash
   git status --short
   git log -1 --oneline
   git describe --tags --exact-match HEAD
   ```

4. Push the release commit and its tag together. This pushes the exact tag
   attached to `HEAD` and avoids publishing only one of them:

   ```bash
   git push --atomic origin master "$(git describe --tags --exact-match HEAD)"
   ```

5. Confirm that the workflow started and watch its result:

   ```bash
   gh run list --workflow=wheels.yml --limit 5
   gh run watch <run-id> --exit-status
   ```

   Stable `v...` tags publish to PyPI after the tests succeed. Prerelease tags
   publish to TestPyPI. They must contain a hyphen, for example `v1.2.3-rc0`:
   the workflow treats a tag without one, such as `v1.2.3rc0`, as a stable
   release.

Prereleases can be created like this:

```bash
uv run cz bump --prerelease alpha   # Creates a tag such as v1.2.4-a0
uv run cz bump --prerelease rc --increment minor # To bump the minor version and start a pre-release
```

Prereleases upload the full package, including the databases, to TestPyPI, so
use them only when a test upload is really needed.

## Commit types

| Commit Type | Title                    | Description                                                                                                 | Emoji |
|-------------|--------------------------|-------------------------------------------------------------------------------------------------------------|:-----:|
| `feat`      | Features                 | A new feature                                                                                               |   ✨   |
| `fix`       | Bug Fixes                | A bug Fix                                                                                                   |  🐛   |
| `docs`      | Documentation            | Documentation only changes                                                                                  |  📚   |
| `style`     | Styles                   | Changes that do not affect the meaning of the code (white-space, formatting, missing semi-colons, etc)      |  💎   |
| `refactor`  | Code Refactoring         | A code change that neither fixes a bug nor adds a feature                                                   |  📦   |
| `perf`      | Performance Improvements | A code change that improves performance                                                                     |  🚀   |
| `test`      | Tests                    | Adding missing tests or correcting existing tests                                                           |  🚨   |
| `build`     | Builds                   | Changes that affect the build system or external dependencies (example scopes: gulp, broccoli, npm)         |  🛠   |
| `ci`        | Continuous Integrations  | Changes to our CI configuration files and scripts (example scopes: Travis, Circle, BrowserStack, SauceLabs) |  ⚙️   |
| `chore`     | Chores                   | Other changes that don't modify src or test files                                                           |  ♻️   |
| `revert`    | Reverts                  | Reverts a previous commit                                                                                   |  🗑   |

# Publish to PyPI

Releases are published by GitHub Actions, as described in
[Merging and Releasing](#merging-and-releasing). The workflow uses
[trusted publishing](https://docs.pypi.org/trusted-publishers/), so no API token
or `~/.pypirc` file is needed.

## Test a Published Version

`--refresh-package` makes uv check PyPI again, so that it finds a release right
after publishing:

```bash
uv run --isolated --no-project --refresh-package bitbully-databases --with bitbully-databases==x.x.x python -c "import bitbully_databases; print(bitbully_databases.__version__)"
```

For a prerelease on TestPyPI:

```bash
uv run --isolated --no-project --index https://test.pypi.org/simple/ \
  --index-strategy unsafe-best-match --refresh-package bitbully-databases \
  --with bitbully-databases==x.x.xrc0 python -c "import bitbully_databases; print(bitbully_databases.__version__)"
```

## Publish Manually (Fallback)

Use this only if the workflow is unavailable. Create an API token in the
account settings of [TestPyPI](https://test.pypi.org/) or
[PyPI](https://pypi.org/). `uv publish` does not read `~/.pypirc`.

```bash
rm -rf dist/
uv build
uvx twine check --strict dist/*

export UV_PUBLISH_TOKEN=<your_api_token>
uv publish --publish-url https://test.pypi.org/legacy/ # TestPyPI
uv publish # PyPI
```

TestPyPI and PyPI need separate tokens.
