"""Command line interface."""

import argparse
import os
import secrets
import sys

from . import __version__, lookup, words

PROG = "rainbow-barn"
DEFAULT_MAX_TRIES = 20

RED = "\x1b[31m"
GREEN = "\x1b[32m"
RESET = "\x1b[0m"


def _positive_int(text):
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise argparse.ArgumentTypeError(f"not a positive integer: {text!r}")
    return value


def _parser():
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=(
            "Print a colour-animal hostname, such as red-rabbit, that does "
            "not exist in DNS in any domain of the resolver search list."
        ),
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="print only the selected hostname",
    )
    parser.add_argument(
        "--max-tries",
        type=_positive_int,
        default=DEFAULT_MAX_TRIES,
        metavar="N",
        help="give up after N names that exist (default: %(default)s)",
    )
    parser.add_argument(
        "--version", action="version", version=f"{PROG} {__version__}"
    )
    return parser


def _use_colour(stream):
    return (
        stream is not None
        and stream.isatty()
        and not os.environ.get("NO_COLOR")
    )


def _report(text):
    """Write a line to standard error, if there is one to write to.

    A closed or failing standard error must not stop the selected
    name from being delivered, and must not divert the line to
    standard output as print(file=None) would.
    """
    if sys.stderr is None:
        return
    try:
        print(text, file=sys.stderr)
        sys.stderr.flush()
    except OSError:
        _abandon(sys.stderr)


def _error(message):
    _report(f"{PROG}: {message}")


def _abandon(stream):
    """Point a standard stream at /dev/null after a failed write.

    Otherwise the interpreter fails again when it flushes the stream
    at exit, and replaces our exit status with its own.
    """
    try:
        os.dup2(os.open(os.devnull, os.O_WRONLY), stream.fileno())
    except (OSError, ValueError):
        pass


def _deliver(name):
    """Print the selected name; return whether it was written."""
    if sys.stdout is None:
        _error("cannot write the hostname: standard output is closed")
        return False
    try:
        print(name)
        sys.stdout.flush()
    except OSError as exc:
        _abandon(sys.stdout)
        _error(f"cannot write the hostname: {exc.strerror or exc}")
        return False
    return True


def main(argv=None, *, check=None, choice=secrets.choice):
    """Run the command; return its exit status.

    `check` maps a short name to the FQDN it exists under, or None;
    it defaults to the DNS lookup.
    """
    args = _parser().parse_args(argv)
    if check is None:
        check = lookup.find_existing

    cross, tick = "✘", "✔"
    if _use_colour(sys.stderr):
        cross = f"{RED}{cross}{RESET}"
        tick = f"{GREEN}{tick}{RESET}"

    def progress(glyph, text):
        if not args.quiet:
            _report(f"{glyph} {text}")

    colours = words.load_list("colours.txt")
    animals = words.load_list("animals.txt")
    denied = words.load_denied_pairs("denied-pairs.txt", colours, animals)
    names = words.all_names(colours, animals, denied)

    seen = set()
    for _ in range(args.max_tries):
        try:
            name = words.draw(names, seen, choice=choice)
        except words.PoolExhausted:
            _error(f"all {len(names)} names exist in DNS")
            return 1
        seen.add(name)
        try:
            fqdn = check(name)
        except lookup.LookupFailed as exc:
            _error(exc)
            return 2
        if fqdn is None:
            progress(tick, name)
            return 0 if _deliver(name) else 2
        progress(cross, fqdn)

    _error(
        f"no free name in {args.max_tries} tries; a wildcard record in a "
        "search domain makes every name exist"
    )
    return 1


def run():
    """Entry point for the console script."""
    try:
        status = main()
    except KeyboardInterrupt:
        status = 130
    sys.exit(status)
