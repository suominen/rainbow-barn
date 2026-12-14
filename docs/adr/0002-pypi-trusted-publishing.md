---
status: accepted
date: 2026-12-14
---

# Publish releases to PyPI from GitHub Actions with Trusted Publishing

## Context and problem statement

The command is installed with pipx. Users need one install line that
gives them the latest release and an upgrade command that works. How
are releases distributed, and how do they get there?

## Considered options

- Install from the git repository, pinned to a release tag.
- PyPI, uploading by hand with twine and an API token.
- PyPI, uploading from a GitHub Actions workflow with Trusted
  Publishing.

## Decision outcome

Chosen option: "PyPI, uploading from a GitHub Actions workflow with
Trusted Publishing", because it gives the plain `pipx install
rainbow-barn` and a working `pipx upgrade`, without a long-lived
upload credential to store anywhere.

### Consequences

- Good, because publishing a GitHub release is the whole release;
  there is no separate upload step to forget.
- Good, because the workflow runs the tests and checks the tag
  against `__version__` before anything is uploaded.
- Bad, because a release depends on GitHub Actions, and on the
  trusted publisher registered on PyPI naming the workflow file and
  the environment; renaming either breaks the upload until PyPI is
  updated.
- Bad, because the workflow runs after the release is published:
  when a check fails, the GitHub release exists without a PyPI
  upload until it is re-run or re-created.
- Bad, because a PyPI version is immutable: a bad upload can only
  be followed by a newer version.

## Pros and cons of the options

### Install from the git repository, pinned to a release tag

- Good, because it needs nothing beyond the repository.
- Bad, because git has no ref for "the latest release", so the
  install line names a tag and changes with every release.
- Bad, because `pipx upgrade` reinstalls the same tag.

### PyPI, uploading by hand with twine and an API token

- Good, because there is no CI to maintain.
- Bad, because a long-lived upload token has to be kept on a
  workstation.
- Bad, because the upload is a separate manual step that can be
  forgotten or run from an unclean tree.

### PyPI, uploading from a GitHub Actions workflow with Trusted Publishing

- Good, because PyPI accepts the upload on a short-lived OIDC
  identity; no secret is stored.
- Good, because every upload is built from the tagged commit on a
  clean runner.
- Bad, because it adds a workflow and a PyPI-side registration to
  keep in step.
