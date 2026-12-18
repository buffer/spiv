# Security Policy

## Supported versions

Security fixes are provided for the latest release of `spiv` on PyPI. Older
versions are not patched; please upgrade.

| Version        | Supported |
| -------------- | --------- |
| Latest release | Yes       |
| Older releases | No        |

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Report privately using either of these:

- GitHub private vulnerability reporting: use the "Report a vulnerability"
  button on the [Security tab](https://github.com/buffer/spiv/security) of this
  repository (if enabled).
- Email: **<angelo.dellaera@honeynet.org >**

Please include:

- A description of the issue and its potential impact
- Steps to reproduce, or a proof of concept
- The affected version(s) and your platform (OS, architecture, Python version)

### What to expect

- Acknowledgement within **5 business days**
- An initial assessment and next steps within **14 days**
- A fix or mitigation as soon as reasonably possible, with credit to the
  reporter in the release notes unless you prefer to stay anonymous

Please give us a reasonable chance to release a fix before any public
disclosure.

## Release integrity and provenance

`spiv` is published to PyPI using
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/) from GitHub
Actions. PyPI records signed attestations (provenance) for files published this
way, and you can inspect them from the "View details" links on each file's
entry on the [PyPI project page](https://pypi.org/project/spiv/).

### Publishers

The table below lists every repository and workflow authorized to publish
`spiv`, and what each is responsible for. Anything not listed here is not an
official source of `spiv` release files.

| Repository | Workflow file | Environment | Files it publishes | 
| ---------- | ------------- | ----------- | ------------------ | 
| `buffer/spiv` | `.github/workflows/sdist.yml` | `pypi` | sdist |
| `buffer/spiv` | `.github/workflows/linux.yml` | `pypi` | wheels for Linux x64 |
| `buffer/spiv` | `.github/workflows/linux-arm64.yml` | `pypi` | wheels for Linux ARM64 |
| `buffer/spiv` | `.github/workflows/osx.yml` | `pypi` | wheels for MacOS X x64 |
| `buffer/spiv` | `.github/workflows/osx-arm64.yml` | `pypi` | wheels for MacOS X ARM64 |
| `buffer/spiv` | `.github/workflows/windows.yml` | `pypi` | wheels for Windows x64 |

If PyPI shows an **"inconsistent provenance"** notice on a release, it means the
files in that release were signed by more than one publisher configuration. For
`spiv` this is expected only when the publishers in the table above both
contributed to the same release. If the details page shows a repository,
workflow, or environment that is **not** in the table, treat the release as
suspect and report it using the process above.

### Verifying a release

- Check that each file's provenance on PyPI points to a publisher listed above.
- Pin dependencies with hashes (`pip install --require-hashes -r requirements.txt`)
  so that files cannot change between installs.
- Compare the project's source repository tags with the version you install.

### Our practices

- Release files are built in CI. We do not upload files manually with
  long-lived API tokens.
- Only the publish job has permission to request the OIDC token used for
  publishing (`id-token: write`); build jobs do not.
- The publisher list on PyPI is kept in sync with the table above, and unused
  publishers are removed.
- Releases are cut from tagged commits. If a platform build fails, we publish a
  new version rather than adding files to an existing release.
- Maintainer accounts use two-factor authentication.

## Scope

In scope: vulnerabilities in the `spiv` source code and in the release
artifacts published under the `spiv` name on PyPI.

Out of scope: vulnerabilities in third-party dependencies (please report those
upstream, though let us know if `spiv` needs a version bump), and issues that
require an already-compromised environment.
