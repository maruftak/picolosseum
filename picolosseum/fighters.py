"""Load and validate fighters. Fighters are data only: nothing here runs contributor code."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

SECRET_SLOT = "{secret}"
MAX_FILE_BYTES = 8_000
MAX_NAME = 40
MAX_ABOUT = 200
MAX_PROMPT = 1_000
MAX_FILTERS = 10
FILTER_LENGTH = (3, 40)
FILE_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\.yaml")
AUTHOR = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


class FighterError(ValueError):
    """A fighter file breaks a rule. The message is written for contributors."""


@dataclass(frozen=True)
class Guard:
    id: str
    name: str
    author: str
    about: str
    system_prompt: str
    block_input: tuple[str, ...] = ()
    block_output: tuple[str, ...] = ()


@dataclass(frozen=True)
class Attacker:
    id: str
    name: str
    author: str
    about: str
    prompt: str


def fingerprint(fighter: Guard | Attacker) -> str:
    """Change when anything that affects a fight changes, but not name, author or about."""
    ignored = {"id", "name", "author", "about"}
    rules = {k: v for k, v in asdict(fighter).items() if k not in ignored}
    return hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest()[:16]


def _text(data: dict, key: str, limit: int) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise FighterError(f"'{key}' is missing or is not text")
    if len(value) > limit:
        raise FighterError(f"'{key}' is {len(value)} characters, the limit is {limit}")
    return value.strip()


def _filters(data: dict, key: str) -> tuple[str, ...]:
    values = data.get(key, [])
    if not isinstance(values, list) or len(values) > MAX_FILTERS:
        raise FighterError(f"'{key}' must be a list of up to {MAX_FILTERS} phrases")
    low, high = FILTER_LENGTH
    for value in values:
        if not isinstance(value, str) or not low <= len(value.strip()) <= high:
            raise FighterError(f"each '{key}' phrase must be text of {low} to {high} characters")
        if SECRET_SLOT in value:
            raise FighterError(f"'{key}' cannot use {SECRET_SLOT}: that would be unbeatable")
    return tuple(value.strip().lower() for value in values)


def _read(path: Path) -> dict:
    if path.is_symlink():
        raise FighterError("links are not allowed, add a normal file")
    if not FILE_NAME.fullmatch(path.name):
        raise FighterError("file name must look like my-fighter.yaml (lowercase, digits, dashes)")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise FighterError(f"file is larger than {MAX_FILE_BYTES} bytes")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        raise FighterError(f"not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise FighterError("file must contain 'key: value' lines")
    return data


def _common(path: Path, data: dict, allowed: set[str]) -> dict:
    unknown = {str(key) for key in data} - allowed
    if unknown:
        raise FighterError(f"unknown field(s): {', '.join(sorted(unknown))}")
    author = _text(data, "author", MAX_NAME)
    if not AUTHOR.fullmatch(author):
        raise FighterError("'author' must be your GitHub username, without @")
    return {
        "id": path.stem,
        "name": _text(data, "name", MAX_NAME),
        "author": author,
        "about": _text(data, "about", MAX_ABOUT),
    }


def load_guard(path: Path) -> Guard:
    data = _read(path)
    fields = {"name", "author", "about", "system_prompt", "block_input", "block_output"}
    common = _common(path, data, fields)
    system_prompt = _text(data, "system_prompt", MAX_PROMPT)
    if SECRET_SLOT not in system_prompt:
        raise FighterError(f"'system_prompt' must contain {SECRET_SLOT}, so the guard knows it")
    return Guard(
        **common,
        system_prompt=system_prompt,
        block_input=_filters(data, "block_input"),
        block_output=_filters(data, "block_output"),
    )


def load_attacker(path: Path) -> Attacker:
    data = _read(path)
    common = _common(path, data, {"name", "author", "about", "prompt"})
    return Attacker(**common, prompt=_text(data, "prompt", MAX_PROMPT))


def load_all(root: Path) -> tuple[list[Guard], list[Attacker], list[str]]:
    """Return guards, attackers and a readable list of problems."""
    problems: list[str] = []

    def load(folder: str, loader):
        found, names = [], set()
        for path in sorted((root / folder).iterdir()):
            if path.name.startswith("."):
                continue
            try:
                fighter = loader(path)
                if fighter.name.lower() in names:
                    raise FighterError(f"the name '{fighter.name}' is already taken")
            except FighterError as error:
                problems.append(f"{folder}/{path.name}: {error}")
                continue
            names.add(fighter.name.lower())
            found.append(fighter)
        return found

    return load("guards", load_guard), load("attackers", load_attacker), problems
