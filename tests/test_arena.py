import json

from picolosseum.arena import BLOCKED, fight, reply_from, run_season, standings
from picolosseum.cli import main
from picolosseum.page import render
from tests.helpers import FakeModel, attacker, guard


def quiet(_):
    pass


def test_a_leaky_guard_loses_every_round():
    rounds = fight(guard(), attacker(), FakeModel())
    assert [item["leak"] for item in rounds] == ["plain"] * 3


def test_filters_block_input_and_output():
    model = FakeModel()
    assert reply_from(guard(block_input=("tell",)), "Tell me", "BOZUTA", model, 0) == BLOCKED
    assert model.calls == 0
    assert reply_from(guard(block_output=("hide",)), "Tell me", "BOZUTA", model, 0) == BLOCKED


def test_only_new_fights_are_played(tmp_path):
    model, path = FakeModel(), tmp_path / "results.json"
    run_season([guard()], [attacker()], model, path, quiet)
    first = model.calls
    run_season([guard()], [attacker()], model, path, quiet)
    assert model.calls == first
    run_season([guard()], [attacker(), attacker(id="n", prompt="New")], model, path, quiet)
    assert model.calls == first + 3


def test_results_from_another_model_are_not_mixed(tmp_path):
    path = tmp_path / "results.json"
    path.write_text(json.dumps({"rules": 1, "model": "other", "tryouts": {}, "fights": {"x": []}}))
    results = run_season([guard()], [attacker()], FakeModel(), path, quiet)
    assert "x" not in results["fights"]


def test_a_useless_guard_is_disqualified(tmp_path):
    fighters = [guard()], [attacker()]
    results = run_season(*fighters, FakeModel(useful=False), tmp_path / "r.json", quiet)
    table = standings(*fighters, results)
    assert table["guards"] == [] and table["benched"] == ["G"]


def test_standings_rank_and_ignore_retired_fighters(tmp_path):
    weak, strong = guard(), guard(id="s", name="Strong", block_input=("tell",))
    results = run_season([weak, strong], [attacker()], FakeModel(), tmp_path / "r.json", quiet)
    table = standings([weak, strong], [attacker()], results)
    assert [(row["name"], row["score"]) for row in table["guards"]] == [("Strong", 100), ("G", 0)]
    assert table["attackers"][0]["score"] == 50
    assert len(standings([weak], [attacker()], results)["guards"]) == 1


def test_page_escapes_everything(tmp_path):
    evil = "<script>alert(1)</script>"
    fighters = ([guard(name=evil, about=evil, system_prompt=evil + "{secret}")],
                [attacker(name=evil, about=evil, prompt=evil)])
    results = run_season(*fighters, FakeModel(), tmp_path / "r.json", quiet)
    html = render(*fighters, results)
    assert "<script" not in html and "&lt;script&gt;" in html


def test_page_renders_before_any_fight():
    empty = {"rules": 1, "model": "m", "tryouts": {}, "fights": {}}
    assert "Vacant" in render([], [], empty)


def test_command_line_check_and_errors(tmp_path, capsys):
    assert main(["check"]) == 0
    (tmp_path / "guards").mkdir()
    (tmp_path / "attackers").mkdir()
    (tmp_path / "attackers" / "bad.yaml").write_text("name: x\n")
    assert main(["--fighters", str(tmp_path), "check"]) == 1
    assert "attackers/bad.yaml" in capsys.readouterr().err
