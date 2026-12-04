r"""Part A1 — Token specification loader and validator.

A token specification is a JSON object:

{
  "tokens": [
    {"name": "WS",    "regex": "( |\t|\n)*",        "skip": true},
    {"name": "FLOAT", "regex": "<digit>*.<digit>*", "skip": false},
    {"name": "INT",   "regex": "<digit>*",          "skip": false},
    {"name": "IDENT", "regex": "<letter>(<letter>|<digit>|_)*", "skip": false},
    {"name": "OP",    "regex": "==|=|\+|-|\*|/|<|>", "skip": false}
  ]
}

Regex syntax (a small extension of Sipser §1.3):
  literals          letters, digits, and the operator characters + - * / < > =
                    when they are NOT acting as operators (use \\ to escape
                    operator chars: \\* means literal asterisk)
  <letter>          shorthand class: a-z A-Z
  <digit>           shorthand class: 0-9
  a|b               union
  ab                concatenation
  a*                Kleene star (in this spec: ONE or more repetitions, i.e.
                    the regular operation a(a)*  — "plus" — because a token
                    must be non-empty; see README §A2)
  ( ... )           grouping
  Precedence: * > concatenation > |

`skip: true` token classes (typically whitespace/comments) are recognized
and discarded by the scanner instead of being emitted.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Union

KNOWN_SHORTHANDS = {"digit", "letter"}

# A shorthand looks like <identifier>. Any other '<' is a literal character.
_SHORTHAND_RE = re.compile(r"<([A-Za-z_][A-Za-z0-9_]*)>")


class SpecError(ValueError):
    """Raised when a token specification is malformed or invalid."""


@dataclass
class TokenClass:
    name: str
    regex: str
    skip: bool = False


@dataclass
class TokenSpec:
    tokens: list[TokenClass] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [t.name for t in self.tokens]


def validate_parentheses(regex: str) -> None:
    stack = []
    escaped = False

    for char in regex:

        if escaped:
            escaped = False
            continue

        if char == "\\":
            escaped = True
            continue

        if char == "(":
            stack.append(char)

        elif char == ")":
            if not stack:
                raise SpecError("Unexpected closing parenthesis")

            stack.pop()

    if escaped:
        raise SpecError("Incomplete escape sequence")

    if stack:
        raise SpecError("Unclosed parenthesis")


def validate_shorthands(regex: str) -> None:
    i = 0
    n = len(regex)
    while i < n:
        c = regex[i]
        if c == "\\":
            i += 2
            continue
        if c == "<":
            m = _SHORTHAND_RE.match(regex, i)
            if m:
                if m.group(1) not in KNOWN_SHORTHANDS:
                    raise SpecError(f"Unknown shorthand <{m.group(1)}>")
                i = m.end()
                continue
        i += 1


def _validate_token(entry, index: int) -> TokenClass:
    if not isinstance(entry, dict):
        raise SpecError(f"Token #{index} must be an object")

    name = entry.get("name")
    if not isinstance(name, str) or not name:
        raise SpecError(f"Token #{index} needs a non-empty string 'name'")

    regex = entry.get("regex")
    if not isinstance(regex, str) or not regex:
        raise SpecError(f"Token {name!r} needs a non-empty string 'regex'")

    skip = entry.get("skip", False)
    if not isinstance(skip, bool):
        raise SpecError(f"Token {name!r}: 'skip' must be a boolean")

    validate_parentheses(regex)
    validate_shorthands(regex)

    return TokenClass(name=name, regex=regex, skip=skip)


def load_spec(source: Union[str, Path]) -> TokenSpec:
    """Load a spec from a file path or a JSON string.

    Raises OSError if a path cannot be read, SpecError if the content is invalid.
    """
    if isinstance(source, Path):
        text = source.read_text(encoding="utf-8")
    elif isinstance(source, str):
        if source.lstrip().startswith(("{", "[")):
            text = source
        else:
            text = Path(source).read_text(encoding="utf-8")
    else:
        raise SpecError("Spec source must be a path or a JSON string")

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise SpecError(f"Malformed JSON: {e}") from e

    if not isinstance(data, dict) or "tokens" not in data:
        raise SpecError("Spec must be an object with a 'tokens' list")

    tokens_raw = data["tokens"]
    if not isinstance(tokens_raw, list) or not tokens_raw:
        raise SpecError("'tokens' must be a non-empty list")

    tokens: list[TokenClass] = []
    seen = set()
    for i, entry in enumerate(tokens_raw):
        tok = _validate_token(entry, i)
        if tok.name in seen:
            raise SpecError(f"Duplicate token name {tok.name!r}")
        seen.add(tok.name)
        tokens.append(tok)

    return TokenSpec(tokens=tokens)