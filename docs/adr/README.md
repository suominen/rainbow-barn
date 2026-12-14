# Architecture decision records

Design decisions are kept as [MADR](https://adr.github.io/madr/)
records, one file per decision. Copy `0000-template.md`, take the
next free number, and add the record to the list below. A landed
record is never rewritten to reverse it; it is superseded by a new
one.

- [ADR-0001](0001-dns-existence-check.md) — Decide name availability
  with our own DNS queries over the search list
- [ADR-0002](0002-pypi-trusted-publishing.md) — Publish releases to
  PyPI from GitHub Actions with Trusted Publishing
