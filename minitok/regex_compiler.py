"""Part A2 — Regular-expression compiler: regex -> NFA (Thompson's construction).

Grammar you must support (see spec.py for the surface syntax):

    union   := concat ('|' concat)*
    concat  := star+
    star    := atom '*'*
    atom    := LITERAL | CLASS | '(' union ')'
    CLASS   := '<letter>' | '<digit>'
    LITERAL := alnum | escaped operator char | space | '_' | '.' etc.

Design guidance:
  - Parse to an AST (or postfix) with correct precedence (* > concat > |).
  - Compile each AST node to an NFA fragment following Sipser's inductive
    construction (§1.3): one start state, one accept state per fragment.
  - Remember: postfix '*' in THIS spec means "one or more" (a+), so
    `a*` compiles as concat(a, closure(a)). Empty matches must be impossible.
"""

from __future__ import annotations

import string
from dataclasses import dataclass

from .automata import NFA, EPS


class RegexSyntaxError(ValueError):
    """Raised for malformed regular expressions."""


@dataclass
class _Node:
    """Suggested AST node. You may use your own representation."""

    kind: str  # 'literal' | 'class' | 'union' | 'concat' | 'plus'
    value: str = ""
    children: list["_Node"] | None = None

def parse(regex: str) -> _Node:
    i = 0

    def peek():
        if i < len(regex):
            return regex[i]
        return None

    def consume():
        nonlocal i
        char = peek()

        if char is not None:
            i += 1

        return char

    def parse_atom():
        char = peek()

        # End of input
        if char is None:
            raise RegexSyntaxError("Unexpected end of regex")

        # Parenthesized expressions
        if char == "(":
            consume()
            node = parse_union()

            if peek() != ")":
                raise RegexSyntaxError("Missing closing parenthesis")

            consume()
            return node

        # Escaped characters
        if char == "\\":
            consume()
            escaped = consume()

            if escaped is None:
                raise RegexSyntaxError("Incomplete escape sequence")

            return _Node(kind="literal", value=escaped)

        # Shorthand classes
        if char == "<":
            consume()
            name = ""

            while peek() is not None and peek() != ">":
                name += consume()

            if peek() != ">":
                raise RegexSyntaxError("Unclosed shorthand class")

            consume()

            if name not in {"digit", "letter"}:
                raise RegexSyntaxError("Unknown shorthand class")

            return _Node(kind="class", value=name)

        # Unexpected operators
        if char in {"*", "|", ")"}:
            raise RegexSyntaxError("Unexpected character")

        # Ordinary literal characters
        literal = consume()
        return _Node(kind="literal", value=literal)

    def parse_star():
        node = parse_atom()

        while peek() == "*":
            consume()
            node = _Node(kind="plus", children=[node])

        return node

    def parse_concat():
        nodes = [parse_star()]

        while peek() not in {None, "|", ")"}:
            nodes.append(parse_star())

        if len(nodes) == 1:
            return nodes[0]

        return _Node(kind="concat", children=nodes)

    def parse_union():
        nodes = [parse_concat()]

        while peek() == "|":
            consume()
            nodes.append(parse_concat())

        if len(nodes) == 1:
            return nodes[0]

        return _Node(kind="union", children=nodes)

    # Start parsing
    root = parse_union()

    # Ensure the entire regex has been consumed
    if peek() is not None:
        raise RegexSyntaxError("Unexpected trailing character")

    return root

def compile_regex(regex: str) -> NFA:
    root = parse(regex)

    states = set()
    alphabet = set()
    transitions = {}
    next_id = 0

    def new_state():
        nonlocal next_id

        state = next_id
        states.add(state)
        next_id += 1

        return state

    def add_transition(src, symbol, dst):
        transitions.setdefault(src, {}).setdefault(symbol, set()).add(dst)

        if symbol != EPS:
            alphabet.add(symbol)

    def build(node):

        # Case 1: Literal
        if node.kind == "literal":
            start = new_state()
            end = new_state()

            add_transition(start, node.value, end)

            return start, end

        # Case 2: Shorthand class
        if node.kind == "class":
            start = new_state()
            end = new_state()

            if node.value == "digit":
                symbols = string.digits

            elif node.value == "letter":
                symbols = string.ascii_letters

            else:
                raise ValueError("Unknown shorthand class")

            for symbol in symbols:
                add_transition(start, symbol, end)

            return start, end

        # Case 3: Concatenation
        if node.kind == "concat":
            start, end = build(node.children[0])

            for child in node.children[1:]:
                child_start, child_end = build(child)

                add_transition(end, EPS, child_start)

                end = child_end

            return start, end

        # Case 4: Union
        if node.kind == "union":
            start = new_state()
            end = new_state()

            for child in node.children:
                child_start, child_end = build(child)

                add_transition(start, EPS, child_start)
                add_transition(child_end, EPS, end)

            return start, end

        # Case 5: One or more repetitions
        if node.kind == "plus":
            start = new_state()
            end = new_state()

            child_start, child_end = build(node.children[0])

            add_transition(start, EPS, child_start)
            add_transition(child_end, EPS, child_start)
            add_transition(child_end, EPS, end)

            return start, end

        raise ValueError("Unknown node kind")

    # Construct the entire NFA
    start, end = build(root)

    return NFA(
        states=states,
        alphabet=alphabet,
        transitions=transitions,
        start=start,
        accepts={end}
    )