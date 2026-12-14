"""Word lists and the random draw."""

import os
import re
import secrets
from importlib import resources

WORD = re.compile(r"[a-z]+")


class PoolExhausted(Exception):
    """Every name in the pool has already been tried."""


def _lines(source):
    """Return (label, entries) for a list file.

    `source` is the name of a list shipped with the package, or a
    path object for a file elsewhere. Blank lines and lines starting
    with `#` are skipped.
    """
    if isinstance(source, os.PathLike):
        label = os.fspath(source)
        with open(source, encoding="utf-8") as handle:
            text = handle.read()
    else:
        label = source
        text = (
            resources.files(__package__)
            .joinpath("data", source)
            .read_text(encoding="utf-8")
        )
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            entries.append(line)
    return label, entries


def load_list(source):
    """Load a word list, in file order."""
    label, entries = _lines(source)
    if not entries:
        raise ValueError(f"{label}: no words")
    seen = set()
    for word in entries:
        if not WORD.fullmatch(word):
            raise ValueError(f"{label}: not a plain lowercase word: {word!r}")
        if word in seen:
            raise ValueError(f"{label}: duplicate word: {word}")
        seen.add(word)
    return entries


def load_denied_pairs(source, colours, animals):
    """Load the `colour-animal` pairs that must never be offered."""
    label, entries = _lines(source)
    colours = set(colours)
    animals = set(animals)
    pairs = set()
    for pair in entries:
        colour, sep, animal = pair.partition("-")
        if not sep or colour not in colours or animal not in animals:
            raise ValueError(f"{label}: not a known colour-animal pair: {pair!r}")
        pairs.add(pair)
    return pairs


def all_names(colours, animals, denied):
    """Every colour-animal name except the denied pairs."""
    names = []
    for colour in colours:
        for animal in animals:
            name = f"{colour}-{animal}"
            if name not in denied:
                names.append(name)
    return names


def draw(names, seen, *, choice=secrets.choice):
    """Pick uniformly at random among the names not yet seen."""
    remaining = [name for name in names if name not in seen]
    if not remaining:
        raise PoolExhausted("every name in the pool has been tried")
    return choice(remaining)
