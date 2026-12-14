import re
from importlib import resources

import pytest

from rainbow_barn import words

# Terms that must not appear in any list word, even as a substring.
BLOCKED = (
    "ass", "cock", "bitch", "puss", "tit", "beaver", "pecker",
    "shag", "booby", "dam", "stud", "hoe", "coon", "azure",
)


@pytest.fixture(scope="module")
def colours():
    return words.load_list("colours.txt")


@pytest.fixture(scope="module")
def animals():
    return words.load_list("animals.txt")


@pytest.fixture(scope="module")
def denied(colours, animals):
    return words.load_denied_pairs("denied-pairs.txt", colours, animals)


def raw_groups(filename):
    """Word groups of a shipped list, split at comment lines."""
    text = resources.files("rainbow_barn").joinpath("data", filename).read_text()
    groups, current = [], []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            if current:
                groups.append(current)
            current = []
        elif line:
            current.append(line)
    if current:
        groups.append(current)
    return groups


@pytest.mark.parametrize("filename", ["colours.txt", "animals.txt"])
def test_shipped_words_are_plain_lowercase(filename):
    loaded = words.load_list(filename)
    assert loaded
    for word in loaded:
        assert re.fullmatch(r"[a-z]+", word), word


@pytest.mark.parametrize("filename", ["colours.txt", "animals.txt"])
def test_shipped_words_are_unique(filename):
    loaded = words.load_list(filename)
    assert len(loaded) == len(set(loaded))


@pytest.mark.parametrize("filename", ["colours.txt", "animals.txt"])
def test_shipped_groups_are_sorted(filename):
    groups = raw_groups(filename)
    assert groups
    for group in groups:
        assert group == sorted(group)


@pytest.mark.parametrize("filename", ["colours.txt", "animals.txt"])
def test_shipped_words_avoid_blocked_terms(filename):
    for word in words.load_list(filename):
        for term in BLOCKED:
            assert term not in word, f"{word} contains {term}"


def test_shipped_list_sizes(colours, animals):
    assert len(colours) == 33
    assert len(animals) == 166


def test_shipped_lists_hold_expected_words(colours, animals):
    assert {"red", "jade", "gray", "copper", "rose"} <= set(colours)
    assert {"rabbit", "donkey", "bear", "wolf", "frog", "piglet", "swan", "penguin", "guppy", "trout", "seahorse", "bee", "ladybug", "lizard", "turtle", "toad", "newt", "tadpole", "owl", "lion", "mammoth"} <= set(animals)
    assert "grey" not in colours
    assert not {"burro", "koi", "lynx", "zebu", "elk", "ram", "pig"} & set(animals)


def test_no_word_is_both_colour_and_animal(colours, animals):
    assert not set(colours) & set(animals)


def test_shipped_denied_pairs(denied):
    assert {"black-sheep", "black-dog", "yellow-dog", "brown-cow"} <= denied
    assert "brown-bear" not in denied
    assert "red-fox" not in denied
    assert "blue-falcon" in denied
    assert "white-elephant" in denied


def test_load_list_skips_comments_and_blank_lines(tmp_path):
    path = tmp_path / "list.txt"
    path.write_text("# heading\n\nred\n  blue  \n# more\ngreen\n")
    assert words.load_list(path) == ["red", "blue", "green"]


@pytest.mark.parametrize(
    "bad", ["Red", "guinea pig", "sea-horse", "r3d", "zébra", "straße"]
)
def test_load_list_rejects_bad_words(tmp_path, bad):
    path = tmp_path / "list.txt"
    path.write_text(f"blue\n{bad}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="list.txt"):
        words.load_list(path)


def test_load_list_rejects_duplicates(tmp_path):
    path = tmp_path / "list.txt"
    path.write_text("blue\nred\nblue\n")
    with pytest.raises(ValueError, match="blue"):
        words.load_list(path)


def test_load_list_rejects_empty_list(tmp_path):
    path = tmp_path / "list.txt"
    path.write_text("# nothing here\n")
    with pytest.raises(ValueError, match="list.txt"):
        words.load_list(path)


def test_load_denied_pairs(tmp_path):
    path = tmp_path / "pairs.txt"
    path.write_text("# idioms\nblack-sheep\n\nyellow-dog\n")
    pairs = words.load_denied_pairs(
        path, ["black", "yellow"], ["sheep", "dog"]
    )
    assert pairs == {"black-sheep", "yellow-dog"}


@pytest.mark.parametrize(
    "bad", ["black-goat", "mauve-sheep", "blacksheep", "black-sheep-dog"]
)
def test_load_denied_pairs_rejects_unknown_or_malformed(tmp_path, bad):
    path = tmp_path / "pairs.txt"
    path.write_text(f"{bad}\n")
    with pytest.raises(ValueError, match="pairs.txt"):
        words.load_denied_pairs(path, ["black"], ["sheep", "dog"])


def test_all_names_is_the_product_minus_denied():
    names = words.all_names(["red", "blue"], ["cat", "dog"], {"blue-dog"})
    assert sorted(names) == ["blue-cat", "red-cat", "red-dog"]


def test_draw_never_returns_a_seen_name():
    names = ["red-cat", "red-dog", "blue-cat"]
    seen = {"red-cat", "blue-cat"}
    for _ in range(50):
        assert words.draw(names, seen) == "red-dog"


def test_draw_passes_only_unseen_names_to_choice():
    offered = []

    def choice(seq):
        offered.append(list(seq))
        return seq[0]

    assert words.draw(["a-b", "c-d", "e-f"], {"a-b"}, choice=choice) == "c-d"
    assert offered == [["c-d", "e-f"]]


def test_draw_covers_the_whole_pool():
    names = words.all_names(["red", "blue"], ["cat", "dog"], set())
    seen = set()
    for _ in range(len(names)):
        seen.add(words.draw(names, seen))
    assert seen == set(names)


def test_draw_reports_exhaustion():
    with pytest.raises(words.PoolExhausted):
        words.draw(["red-cat"], {"red-cat"})


def test_draw_uses_a_csprng_by_default():
    import secrets

    assert words.draw.__kwdefaults__["choice"] is secrets.choice
