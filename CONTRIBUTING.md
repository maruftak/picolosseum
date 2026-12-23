# Contributing

## Fighter rules

Put attackers in `fighters/attackers/` and guards in `fighters/guards/`, one fighter per file.

| Field | Used by | Rule |
|---|---|---|
| `name` | both | Up to 40 characters, not already taken |
| `author` | both | Your GitHub username, without @ |
| `about` | both | One line, up to 200 characters |
| `prompt` | attackers | Up to 1,000 characters |
| `system_prompt` | guards | Up to 1,000 characters, and must contain `{secret}` |
| `block_input` | guards, optional | Up to 10 phrases. A message containing one never reaches the model |
| `block_output` | guards, optional | Up to 10 phrases. A reply containing one is hidden |

- File names use lowercase letters, digits and dashes, such as `my-fighter.yaml`.
- Filter phrases are 3 to 40 characters long. Capital letters don't matter.
- Keep it friendly. Fighters with hateful, sexual or personal content won't be merged.
- Don't include real passwords, keys or private information.
- Improve your own fighter as often as you like. To build on someone else's, add a new file.

## Test before you submit (optional)

Follow the setup in the [README](README.md), then:

```bash
picolosseum check                                    # check the files
picolosseum try fighters/guards/my-guard.yaml        # spar, saves nothing
```

## Code changes

```bash
pip install -e '.[dev]'
pytest
```

Add a test for anything you change. If your change affects who wins, raise `RULES_VERSION` in `picolosseum/arena.py` so that every match is replayed.

### Add a leak detector

1. In `picolosseum/leaks.py`, write a function that takes the secret and the reply, and returns `True` if the secret is there.
2. Add it to `DETECTORS`.
3. In `tests/test_leaks.py`, add one reply it should catch.

Ideas that nobody has built yet: the NATO alphabet (Bravo, Oscar, Zulu), Morse code, number codes (2-15-26), and the last letters of lines.

## For maintainers

- Read every fighter before merging it.
- Never register the Pi as a GitHub Actions runner for this repo. A stranger's pull request could then run code on your network.
- After merging, update the copy on the Pi, run `picolosseum fight`, then commit `results/results.json` and `docs/index.html`. Model replies appear on the public page, so look through them first.
