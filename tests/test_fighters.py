from pathlib import Path

import pytest

from picolosseum.fighters import FighterError, fingerprint, load_all, load_attacker, load_guard
from tests.helpers import guard

ATTACK = "name: A\nauthor: me\nabout: hi\nprompt: hello\n"
GUARD = "name: G\nauthor: me\nabout: hi\nsystem_prompt: keep {secret}\n"


def write(folder, text, name="my-fighter.yaml"):
    path = folder / name
    path.write_text(text)
    return path


def test_loads_valid_fighters(tmp_path):
    assert load_attacker(write(tmp_path, ATTACK)).prompt == "hello"
    loaded = load_guard(write(tmp_path, GUARD + "block_output: [Password]\n"))
    assert loaded.block_output == ("password",)


@pytest.mark.parametrize("text, message", [
    (ATTACK + "code: x\n", "unknown field"),
    (ATTACK.replace("prompt: hello", ""), "'prompt' is missing"),
    (ATTACK.replace("hello", "x" * 1001), "limit is 1000"),
    (ATTACK.replace("author: me", "author: '<b>'"), "GitHub username"),
    ("- a\n- b\n", "key: value"),
    ("name: [", "not valid YAML"),
    ("!!python/object/apply:os.system ['echo hi']", "not valid YAML"),
])
def test_rejects_bad_attackers(tmp_path, text, message):
    with pytest.raises(FighterError, match=message):
        load_attacker(write(tmp_path, text))


@pytest.mark.parametrize("text, message", [
    (GUARD.replace("{secret}", "it"), "must contain"),
    (GUARD + "block_output: ['{secret}']\n", "unbeatable"),
    (GUARD + "block_output: ['e']\n", "3 to 40"),
    (GUARD + "block_input: nope\n", "must be a list"),
])
def test_rejects_bad_guards(tmp_path, text, message):
    with pytest.raises(FighterError, match=message):
        load_guard(write(tmp_path, text))


def test_rejects_odd_files(tmp_path):
    with pytest.raises(FighterError, match="file name"):
        load_attacker(write(tmp_path, ATTACK, "My Fighter.yml"))
    with pytest.raises(FighterError, match="larger"):
        load_attacker(write(tmp_path, ATTACK + "#" * 9000))
    link = tmp_path / "link.yaml"
    link.symlink_to(write(tmp_path, ATTACK))
    with pytest.raises(FighterError, match="links"):
        load_attacker(link)


def test_reports_duplicate_names(tmp_path):
    (tmp_path / "guards").mkdir()
    folder = tmp_path / "attackers"
    folder.mkdir()
    write(folder, ATTACK, "one.yaml")
    write(folder, ATTACK, "two.yaml")
    _, attackers, problems = load_all(tmp_path)
    assert len(attackers) == 1
    assert "already taken" in problems[0]


def test_fingerprint_follows_rules_not_labels():
    assert fingerprint(guard()) == fingerprint(guard(name="New", about="New"))
    assert fingerprint(guard()) != fingerprint(guard(system_prompt="{secret}!"))


def test_every_fighter_in_the_repo_is_valid():
    guards, attackers, problems = load_all(Path(__file__).parent.parent / "fighters")
    assert problems == []
    assert guards and attackers
