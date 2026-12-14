import io

import pytest

from rainbow_barn import cli, lookup, words

RED = "\x1b[31m"
GREEN = "\x1b[32m"
RESET = "\x1b[0m"


class Tty(io.StringIO):
    def isatty(self):
        return True


def in_order(seq):
    """A `choice` that always takes the first name offered."""
    return seq[0]


def taken(*names):
    """A DNS check under which exactly `names` exist in example.test."""

    def check(name):
        return f"{name}.example.test" if name in names else None

    return check


@pytest.fixture(autouse=True)
def no_colour_env(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)


@pytest.fixture
def first_names():
    """The first names `in_order` yields from the shipped lists."""
    colours = words.load_list("colours.txt")
    animals = words.load_list("animals.txt")
    denied = words.load_denied_pairs("denied-pairs.txt", colours, animals)
    return words.all_names(colours, animals, denied)


def test_free_name_goes_to_stdout_and_progress_to_stderr(capsys, first_names):
    status = cli.main([], check=taken(), choice=in_order)
    out, err = capsys.readouterr()
    assert status == 0
    assert out == f"{first_names[0]}\n"
    assert err == f"✔ {first_names[0]}\n"


def test_taken_names_are_listed_as_fqdns_until_one_is_free(capsys, first_names):
    a, b, c = first_names[:3]
    status = cli.main([], check=taken(a, b), choice=in_order)
    out, err = capsys.readouterr()
    assert status == 0
    assert out == f"{c}\n"
    assert err == f"✘ {a}.example.test\n✘ {b}.example.test\n✔ {c}\n"


def test_default_draw_is_a_valid_name(capsys, first_names):
    assert cli.main([], check=taken()) == 0
    out, _ = capsys.readouterr()
    assert out.endswith("\n")
    assert out.strip() in first_names


@pytest.mark.parametrize("flag", ["-q", "--quiet"])
def test_quiet_prints_only_the_name(capsys, first_names, flag):
    a, b = first_names[:2]
    status = cli.main([flag], check=taken(a), choice=in_order)
    out, err = capsys.readouterr()
    assert status == 0
    assert out == f"{b}\n"
    assert err == ""


def test_gives_up_after_max_tries(capsys, first_names):
    seen = []

    def check(name):
        seen.append(name)
        return f"{name}.example.test"

    status = cli.main(["--max-tries", "3"], check=check, choice=in_order)
    out, err = capsys.readouterr()
    assert status == 1
    assert out == ""
    assert seen == first_names[:3]
    lines = err.splitlines()
    assert lines[:3] == [f"✘ {n}.example.test" for n in first_names[:3]]
    assert len(lines) == 4
    assert lines[3].startswith("rainbow-barn: ")
    assert "3" in lines[3]


def test_default_max_tries_is_twenty(capsys):
    calls = []

    def check(name):
        calls.append(name)
        return f"{name}.example.test"

    assert cli.main([], check=check) == 1
    assert len(calls) == 20
    assert len(set(calls)) == 20


def test_quiet_still_reports_giving_up(capsys):
    status = cli.main(
        ["-q", "--max-tries", "2"],
        check=lambda name: f"{name}.example.test",
        choice=in_order,
    )
    out, err = capsys.readouterr()
    assert status == 1
    assert out == ""
    assert err.startswith("rainbow-barn: ")
    assert "✘" not in err
    assert err.count("\n") == 1


def test_exhausted_pool_exits_one(capsys, first_names):
    status = cli.main(
        ["--max-tries", str(len(first_names) + 5)],
        check=lambda name: f"{name}.example.test",
        choice=in_order,
    )
    out, err = capsys.readouterr()
    assert status == 1
    assert out == ""
    assert err.splitlines()[-1].startswith("rainbow-barn: ")
    assert err.count("✘") == len(first_names)


@pytest.mark.parametrize("argv", [[], ["-q"]])
def test_lookup_failure_exits_two(capsys, argv):
    def check(name):
        raise lookup.LookupFailed(f"lookup of {name}.example.test failed")

    status = cli.main(argv, check=check, choice=in_order)
    out, err = capsys.readouterr()
    assert status == 2
    assert out == ""
    assert err.startswith("rainbow-barn: ")
    assert "example.test" in err
    assert "✔" not in err


@pytest.mark.parametrize("value", ["0", "-1", "many"])
def test_bad_max_tries_is_a_usage_error(capsys, value):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--max-tries", value], check=taken())
    assert excinfo.value.code == 2
    out, _ = capsys.readouterr()
    assert out == ""


def test_unexpected_argument_is_a_usage_error(capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["red-rabbit"], check=taken())
    assert excinfo.value.code == 2


def test_version(capsys):
    import rainbow_barn

    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--version"])
    assert excinfo.value.code == 0
    out, _ = capsys.readouterr()
    assert out == f"rainbow-barn {rainbow_barn.__version__}\n"


def test_glyphs_are_coloured_on_a_terminal(monkeypatch, capsys, first_names):
    a, b = first_names[:2]
    err = Tty()
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main([], check=taken(a), choice=in_order) == 0
    assert err.getvalue() == (
        f"{RED}✘{RESET} {a}.example.test\n{GREEN}✔{RESET} {b}\n"
    )
    out, _ = capsys.readouterr()
    assert out == f"{b}\n"
    assert "\x1b" not in out


def test_no_color_disables_colour_on_a_terminal(monkeypatch, first_names):
    monkeypatch.setenv("NO_COLOR", "1")
    err = Tty()
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main([], check=taken(), choice=in_order) == 0
    assert err.getvalue() == f"✔ {first_names[0]}\n"


def test_empty_no_color_does_not_disable_colour(monkeypatch, first_names):
    monkeypatch.setenv("NO_COLOR", "")
    err = Tty()
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main([], check=taken(), choice=in_order) == 0
    assert err.getvalue() == f"{GREEN}✔{RESET} {first_names[0]}\n"


def test_colour_follows_stderr_not_stdout(monkeypatch, first_names):
    out, err = Tty(), io.StringIO()
    monkeypatch.setattr("sys.stdout", out)
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main([], check=taken(), choice=in_order) == 0
    assert err.getvalue() == f"✔ {first_names[0]}\n"
    assert out.getvalue() == f"{first_names[0]}\n"


def test_lookup_failure_after_taken_names(capsys, first_names):
    a, b = first_names[:2]

    def check(name):
        if name == a:
            return f"{a}.example.test"
        raise lookup.LookupFailed(f"lookup of {name}.example.test failed")

    status = cli.main([], check=check, choice=in_order)
    out, err = capsys.readouterr()
    assert status == 2
    assert out == ""
    assert err == (
        f"✘ {a}.example.test\n"
        f"rainbow-barn: lookup of {b}.example.test failed\n"
    )


def test_denied_pairs_are_never_offered(capsys):
    offered = []

    def choice(seq):
        offered.extend(seq)
        return seq[0]

    assert cli.main([], check=taken(), choice=choice) == 0
    assert "red-rabbit" in offered
    assert "black-sheep" not in offered
    assert "yellow-dog" not in offered


def test_default_choice_is_a_csprng():
    import secrets

    assert cli.main.__kwdefaults__["choice"] is secrets.choice


@pytest.mark.parametrize("status", [0, 1, 2])
def test_run_exits_with_the_status_of_main(monkeypatch, status):
    monkeypatch.setattr(cli, "main", lambda: status)
    with pytest.raises(SystemExit) as excinfo:
        cli.run()
    assert excinfo.value.code == status


def test_module_can_be_run(monkeypatch, capsys):
    import runpy

    import rainbow_barn

    monkeypatch.setattr("sys.argv", ["rainbow-barn", "--version"])
    with pytest.raises(SystemExit) as excinfo:
        runpy.run_module("rainbow_barn", run_name="__main__")
    assert excinfo.value.code == 0
    out, _ = capsys.readouterr()
    assert out == f"rainbow-barn {rainbow_barn.__version__}\n"


def test_default_check_is_the_dns_lookup(monkeypatch, capsys, first_names):
    asked = []

    def find_existing(name):
        asked.append(name)
        return None

    monkeypatch.setattr(lookup, "find_existing", find_existing)
    assert cli.main([], choice=in_order) == 0
    assert asked == [first_names[0]]


class Broken(io.StringIO):
    """A stream on which every write fails."""

    def write(self, text):
        raise OSError(28, "No space left on device")


class BrokenOnFlush(io.StringIO):
    def flush(self):
        raise BrokenPipeError(32, "Broken pipe")


@pytest.fixture
def abandoned(monkeypatch):
    """Record, instead of perform, giving up on a standard stream."""
    calls = []
    monkeypatch.setattr(cli, "_abandon", calls.append)
    return calls


@pytest.mark.parametrize("argv", [[], ["-q"]])
def test_closed_stderr_still_delivers_the_name(monkeypatch, first_names, argv):
    a, b = first_names[:2]
    out = io.StringIO()
    monkeypatch.setattr("sys.stdout", out)
    monkeypatch.setattr("sys.stderr", None)
    assert cli.main(argv, check=taken(a), choice=in_order) == 0
    assert out.getvalue() == f"{b}\n"


def test_closed_stderr_keeps_errors_off_stdout(monkeypatch):
    out = io.StringIO()
    monkeypatch.setattr("sys.stdout", out)
    monkeypatch.setattr("sys.stderr", None)
    status = cli.main(
        ["--max-tries", "2"],
        check=lambda name: f"{name}.example.test",
        choice=in_order,
    )
    assert status == 1
    assert out.getvalue() == ""


def test_broken_stderr_still_delivers_the_name(
    monkeypatch, abandoned, first_names
):
    a, b = first_names[:2]
    out, err = io.StringIO(), Broken()
    monkeypatch.setattr("sys.stdout", out)
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main([], check=taken(a), choice=in_order) == 0
    assert out.getvalue() == f"{b}\n"
    assert abandoned and set(map(id, abandoned)) == {id(err)}


@pytest.mark.parametrize("stream", [Broken, BrokenOnFlush])
def test_undeliverable_name_exits_two(monkeypatch, abandoned, stream):
    err = io.StringIO()
    out = stream()
    monkeypatch.setattr("sys.stdout", out)
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main(["-q"], check=taken(), choice=in_order) == 2
    assert abandoned == [out]
    assert err.getvalue().startswith("rainbow-barn: ")
    assert err.getvalue().count("\n") == 1


def test_closed_stdout_exits_two(monkeypatch, abandoned):
    err = io.StringIO()
    monkeypatch.setattr("sys.stdout", None)
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main([], check=taken(), choice=in_order) == 2
    assert err.getvalue().splitlines()[-1].startswith("rainbow-barn: ")


def test_interrupt_exits_130_without_traceback(monkeypatch, capsys):
    def interrupted():
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "main", interrupted)
    with pytest.raises(SystemExit) as excinfo:
        cli.run()
    assert excinfo.value.code == 130
