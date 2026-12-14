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
it is never read as "free". The reasoning is in
[ADR-0001](docs/adr/0001-dns-existence-check.md).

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

Rules for adding a word:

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

## Installing and testing

The only runtime dependency is
[dnspython](https://www.dnspython.org/) (`python3-dnspython` on
Debian).

```
pipx install .                  # installs the rainbow-barn command
PYTHONPATH=src python3 -m rainbow_barn    # or run from the checkout
python3 -m pytest               # run the tests
```

## License

MIT; see [LICENSE](LICENSE).
