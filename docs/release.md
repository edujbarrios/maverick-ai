# Release checklist (maintainer only)

- Review green CI for the exact release commit, including editable installation,
  type checks, tests, wheel and sdist smoke tests, dependency-audit job and
  Windows/macOS compatibility. Inspect audit results before release.
- Run the opt-in benchmark and real provider/host-agent integration checks.
  Report only measured results; distinguish smoke fixtures from real inference.
  Record actual model identifiers, token usage, latency, repeats and limitations.
  Confirm an installed skill works in at least one real host-agent runtime.
- Verify the name maverick-ai on PyPI (absence of a public project is not a
  guarantee of name reservation or upload permission).
- Confirm package version, citation and changelog, license files and packaged
  skill/manifest. Verify documentation links render outside GitHub.
- Inspect dependency vulnerabilities and security limitations.
- Obtain explicit maintainer approval before any tag, release or PyPI upload.
- When approved, configure PyPI Trusted Publishing and a protected GitHub
  environment with a reviewer; use a separate publish workflow. Do not store
  long-lived API tokens. See https://docs.pypi.org/trusted-publishers/.

For now, source installation only: python -m pip install -e .
CI builds and installs distributions strictly for validation; it never uploads.
