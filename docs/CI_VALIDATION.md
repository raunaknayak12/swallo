# CI and release validation

Swallo v0.1 targets MCP SDK 1.x (`mcp>=1.2.0,<2.0.0`).
A dependency update must not broaden this constraint without the planned v0.2 migration.

## Local checks before approving dependency changes

Use a Python 3.11+ virtual environment.

```sh
python -m pip install -e ".[dev,sign,mcp]"
python -m pip check
python -m ruff check src tests
python -m mypy src/swallo
python -m pytest
python scripts/validate_new_user.py --require-mcp
```

The MCP integration jobs install the oldest supported SDK and the latest
resolvable v1 release. They verify the stdio handshake, exact seven-tool
catalogue, unknown-project rejection, and a successful tool call for a registered
project. The core-only checks deliberately do not install optional dependencies.

## Release artifact checks

Release Candidate Validation builds the sdist and wheel, validates their metadata,
uploads both with a checksum manifest, downloads them in a separate job and
checks the hashes before installing the wheel into its own virtual environment.
It tests core and MCP installations. It has read-only repository permissions and
does not publish to PyPI or create a tag/release.

For manual New-User Validation, select PyPI or TestPyPI and the intended version.
To validate an artifact directly, select `wheel-artifact`, provide the numeric
Actions run ID of a successful build containing the `python-package-distributions`
artifact, and supply the corresponding version. The workflow downloads from that
run, not the newly dispatched validation run.

Only approve a dependency PR after its checks pass. If an Actions runner is
cancelled without executing tests, rerun the cancelled job; do not suppress tests
to turn the status green. Keep experimental Python jobs visible.

## MCP SDK v2 roadmap (v0.2)

See [DECISIONS.md](DECISIONS.md), v0.2 Candidates. Before relaxing the v1 upper
bound, implement the v2 server API migration, choose the supported compatibility
range explicitly, exercise real stdio and tool calls for every supported SDK
major, preserve the human-only approval boundary, and validate a built wheel.
Remove the Dependabot v2 ignore only when that compatibility is established.
