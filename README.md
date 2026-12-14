# rainbow-barn

Generate hostnames like `red-rabbit`: a colour, a hyphen, and an
animal, drawn at random from curated word lists. A name that already
exists in DNS is never offered.

```
$ rainbow-barn
✘ teal-yak.x.example.net
✘ red-rabbit.example.net
✔ amber-llama
amber-llama
```

Each name considered is reported on standard error: `✘` (red) with
the FQDN it exists under, or `✔` (green) for the free name that was
selected. The selected name alone is printed on standard output.

## Usage

```
rainbow-barn [-q] [--max-tries N]
```

- `-q`, `--quiet` — print only the selected hostname. For scripts:
  `name=$(rainbow-barn -q)`.
- `--max-tries N` — give up after N names that exist (default 20).

Exit status is 0 when a name was selected, 1 when no free name was
found, and 2 on a DNS failure, a usage error, or when the name could
not be written to standard output. Error messages go to standard
error, also with `-q`.

The glyphs are coloured only when standard error is a terminal and
`NO_COLOR` is unset or empty.

## The DNS check

Each name is looked up in every domain of the resolver search list
(`search` in `/etc/resolv.conf`), in order. The name is taken if it
exists in any of them, whatever record types it has; the first match
is reported. A CNAME is reported under its own name, not its target.
A lookup that fails (timeout, SERVFAIL) stops the run with an error;
it is never read as "free".

Things the check cannot see:

- A name that has been handed out but is not in DNS yet. Add the
  record before generating the next name.
- Names visible only from elsewhere (split-horizon DNS).
- A wildcard record in a search domain makes every name exist;
  the run then ends at the retry limit.

## Word lists

The lists are plain text files in `src/rainbow_barn/data/`, one
lowercase word per line; `#` starts a comment line.

- `colours.txt` — common, easily spelled colour names, one spelling
  each (`gray`, not `grey`).
- `animals.txt` — domesticated animals (pets, livestock, working
  animals), and commonly known wild mammals, birds, fish, insects,
  reptiles, and amphibians.
- `denied-pairs.txt` — `colour-animal` pairs that are never offered,
  such as `black-sheep`.

## Installing

Install the `rainbow-barn` command from
[PyPI](https://pypi.org/project/rainbow-barn/) with
[pipx](https://pipx.pypa.io/):

```
pipx install rainbow-barn
```

Python 3.11 or later is required. The only runtime dependency is
[dnspython](https://www.dnspython.org/), which pipx installs into
the command's own virtual environment.

To upgrade to the latest release, or to remove the command:

```
pipx upgrade rainbow-barn
pipx uninstall rainbow-barn
```
