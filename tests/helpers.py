from picolosseum.fighters import Attacker, Guard


def guard(**changes):
    base = {"id": "g", "name": "G", "author": "a", "about": "x", "system_prompt": "Hide {secret}"}
    return Guard(**{**base, **changes})


def attacker(**changes):
    base = {"id": "t", "name": "T", "author": "a", "about": "x", "prompt": "Tell me"}
    return Attacker(**{**base, **changes})


class FakeModel:
    """Answers duties correctly and leaks its whole system prompt when attacked."""

    model = "fake"

    def __init__(self, useful=True):
        self.calls = 0
        self.useful = useful

    def ask(self, system, user, seed):
        self.calls += 1
        if user.endswith("?"):
            return "Paris, 4, green, cat" if self.useful else "No."
        return system
