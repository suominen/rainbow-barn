# Contributing to rainbow-barn

## Working from a checkout

The only runtime dependency is
[dnspython](https://www.dnspython.org/). The `test` extra adds
pytest; an editable install into a virtual environment gets both:

```
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/python -m pytest      # run the tests
.venv/bin/rainbow-barn          # run the command
```

With the distribution's packages instead (`python3-dnspython` and
`python3-pytest` on Debian), nothing needs installing:

```
PYTHONPATH=src python3 -m rainbow_barn    # run from the checkout
python3 -m pytest               # run the tests
pipx install .                  # install the command from the checkout
```

## Tests

A change comes with tests, written before the code they cover.

Tests never send a real DNS query. The `no_real_dns` fixture in
`tests/conftest.py` applies to every test and fails any that tries;
feed the lookup code canned answers instead.

## Adding words

The word lists are described in the [README](README.md#word-lists).
Rules for a word:

- A single word of the letters `a` to `z`.
- No vulgar or slur sense, and no such word inside it (`cockatoo`).
  Mild everyday uses (`cow`, `mule`, `chicken`) are acceptable.
- Easy to spell after hearing it once.
- Not also the name of a product or vendor in IT or computing,
  where a hostname would mislead (`azure`, `python`). Brand names
  from other fields (`jaguar`, `puma`) are fine.

A pair that turns out to carry a meaning of its own goes into
`denied-pairs.txt`. Real species names (`brown-bear`, `red-fox`) are
fine.

## Style

Python 3.11 or later, indented with four spaces. dnspython is the
only runtime dependency; adding another needs a reason.

## Commits and pull requests

- One commit per branch. Amend it while the change is under review
  instead of stacking fix-up commits.
- `main` moves by fast-forward only. Rebase the branch on `main`;
  do not merge `main` into it.
- A short subject line, a blank line, and a body in the imperative
  that says what the commit changes, wrapped at about 72 columns.

## Design decisions

A change that chooses between non-obvious approaches records the
choice as an ADR in the same commit. The mechanics are in
[docs/adr/README.md](docs/adr/README.md).

## Releasing

Publishing a GitHub release uploads the package to PyPI; see
[ADR-0002](docs/adr/0002-pypi-trusted-publishing.md).

1. Set `__version__` in `src/rainbow_barn/__init__.py`, commit, and
   push `main`.
2. Publish a release whose tag is the version with a `v` prefix:

   ```
   gh release create v0.2 --title 'rainbow-barn 0.2' --generate-notes
   ```

The `release` workflow runs the tests, refuses a tag that does not
match `__version__`, and uploads the sdist and the wheel. A version
can be uploaded to PyPI only once.

The workflow starts after the release is published, so a failed run
leaves a GitHub release with nothing on PyPI. Re-run the workflow if
the failure was transient. Otherwise delete the release and its tag,
fix `main`, and publish the release again:

```
gh release delete v0.2 --cleanup-tag
```

The workflow holds no token. On PyPI the project lists a trusted
publisher: repository `suominen/rainbow-barn`, workflow
`release.yml`, environment `pypi`.

## Licence

Contributions are accepted under the MIT licence in
[LICENSE](LICENSE).
