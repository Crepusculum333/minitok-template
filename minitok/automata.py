"""Parts A3/A4 — Finite automata models, determinization, and the scanner.

Data model (plain Python, no external deps):

  - An NFA is a set of states with transitions
        nfa.transitions[state][symbol] -> set of states
    symbol is a single character, or EPS (epsilon).
  - A DFA has a total transition function
        dfa.transitions[state][symbol] -> state
  - Accepting states of a tokenizer DFA are *labeled* with the token-class
    name they recognize (dfa.accepts[state] == "IDENT"), because one DFA
    serves the whole token specification.

The scanner performs MAXIMAL MUNCH (longest match wins) with PRIORITY
tie-breaking: among equally-long matches at the same position, the token
class declared earliest in the spec wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field

EPS = ""  # epsilon-transition marker


class ScanError(ValueError):
    """Raised when no token class matches at the current input position.

    `position` is the 0-based character offset of the failure."""

    def __init__(self, message: str, position: int):
        super().__init__(message)
        self.position = position


@dataclass
class NFA:
    states: set[int] = field(default_factory=set)
    alphabet: set[str] = field(default_factory=set)  # excludes EPS
    transitions: dict[int, dict[str, set[int]]] = field(default_factory=dict)
    start: int = 0
    accepts: set[int] = field(default_factory=set)

    def simulate(self, s: str) -> bool:
        current_states = eps_closure(self, {self.start})

        for char in s:
            next_states = set()

            for state in current_states:
                destinations = self.transitions.get(state, {}).get(char, set())
                next_states.update(destinations)

            current_states = eps_closure(self, next_states)

            if not current_states:
              return False

        return bool(current_states & self.accepts)

@dataclass
class DFA:
    states: set[int] = field(default_factory=set)
    alphabet: set[str] = field(default_factory=set)
    transitions: dict[int, dict[str, int]] = field(default_factory=dict)
    start: int = 0
    # tokenizer DFAs label accepting states with token-class names:
    accepts: dict[int, str] = field(default_factory=dict)

    def simulate(self, s: str) -> str | None:
        current_state=self.start;
        
        for char in s:
            if char not in self.alphabet:
                return None
            
            current_state = self.transitions.get(current_state, {}).get(char)
            
            if current_state is None:
                return None
        return self.accepts.get(current_state)


@dataclass
class Token:
    type: str
    lexeme: str
    position: int  # 0-based offset of the first character of the lexeme


def eps_closure(nfa: NFA, states: set[int]) -> set[int]:
    closure = set(states)
    stack = list(states)

    while stack:
        state = stack.pop()

        next_states = nfa.transitions.get(state, {}).get(EPS, set())

        for next_state in next_states:
            if next_state not in closure:
                closure.add(next_state)
                stack.append(next_state)

    return closure




def determinize(nfa: NFA, label_of: dict[int, str], priority: list[str]) -> DFA:

    Q0 = frozenset(eps_closure(nfa, {nfa.start})) #start state of DFA+ q0 must be hashable 

    states_map = {Q0: 0} #lookup table for mapping sets of NFA states to DFA state IDs(numbers)
    stack = [Q0] #states to process, we will pop from this stack and add new states to it as we discover them

    dfa_states = {0} #we use this to fill in the states, sets of NFA states
    dfa_transitions = {}
    dfa_accepts = {}
    next_id = 1 #next available DFA state ID

    while stack:
        current = stack.pop()
        current_id = states_map[current] #DFA ID of the current set of NFA states

        dfa_transitions[current_id] = {}

        # Check if the current DFA state is accepting
        for state in current:
            if state in label_of:
                label = label_of[state]

                if current_id not in dfa_accepts:
                    dfa_accepts[current_id] = label #building dict of dfa accepts
                elif priority.index(label) < priority.index(dfa_accepts[current_id]):
                    dfa_accepts[current_id] = label #we want the label with the highest priority (lowest index) to be the one that is accepted

        # Try every character in the alphabet
        for char in nfa.alphabet:
            next_states = set() 

            for state in current: #union of all the states we can reach from the current set of NFA states on this character
                destinations = nfa.transitions.get(state, {}).get(char, set())
                next_states.update(destinations)

            next_states = frozenset(eps_closure(nfa, next_states)) 

            if not next_states: 
                dfa_transitions[current_id][char] = -1
                continue
            
            if next_states not in states_map: 
                states_map[next_states] = next_id
                dfa_states.add(next_id)
                stack.append(next_states)
                next_id += 1

            dfa_transitions[current_id][char] = states_map[next_states]

    # Add the dead state if needed- for complete DFA
    if any(-1 in transitions.values() for transitions in dfa_transitions.values()):
        dfa_states.add(-1)
        dfa_transitions[-1] = {char: -1 for char in nfa.alphabet}

    return DFA(
        states=dfa_states,
        alphabet=set(nfa.alphabet),
        transitions=dfa_transitions,
        start=0,
        accepts=dfa_accepts
    )



def build_token_dfa(spec: "TokenSpec") -> DFA:
    from .regex_compiler import compile_regex

    states = {0}
    alphabet = set()
    transitions = {}
    label_of = {}

    start = 0
    next_id = 1

    # Compile every token regex into an NFA
    for token in spec.tokens:
        nfa = compile_regex(token.regex)
        
    
        # Give every NFA state a unique number
        state_map = {}
        
    # Add the NFA alphabet
        alphabet.update(nfa.alphabet)
        
        for state in nfa.states:
            state_map[state] = next_id
            states.add(next_id)
            next_id += 1


        # Copy the NFA transitions
        for state in nfa.transitions:
            new_state = state_map[state]
            transitions[new_state] = {}

            for char in nfa.transitions[state]:
                destinations = nfa.transitions[state][char]

                transitions[new_state][char] = set()

                for destination in destinations:
                    transitions[new_state][char].add(
                        state_map[destination]
                    )

        # Connect the new start state to this NFA using epsilon
        transitions.setdefault(start, {})
        transitions[start].setdefault(EPS, set()).add(
            state_map[nfa.start]
        )

        # Remember the token name for accepting states
        for state in nfa.accepts:
            label_of[state_map[state]] = token.name

    # Create one combined NFA
    combined_nfa = NFA(
        states=states,
        alphabet=alphabet,
        transitions=transitions,
        start=start,
        accepts=set(label_of.keys())
    )

    # Convert the combined NFA into a DFA
    return determinize(combined_nfa, label_of, spec.names)


def scan(dfa: DFA, spec: "TokenSpec", text: str) -> list[Token]:
    tokens = []

    # Remember which token classes should be skipped
    skip_tokens = {}

    for token in spec.tokens:
        skip_tokens[token.name] = token.skip

    position = 0

    # Continue until we reach the end of the text
    while position < len(text):

        current_state = dfa.start
        last_label = None
        last_length = 0

        index = position

        # Follow DFA transitions
        while index < len(text):

            char = text[index]

            if char not in dfa.alphabet:
                break

            next_state = dfa.transitions.get(current_state, {}).get(char)

            if next_state is None or next_state == -1:
                break

            current_state = next_state
            index += 1

            # Remember the last accepting state
            if current_state in dfa.accepts:
                last_label = dfa.accepts[current_state]
                last_length = index - position

        # No token matched
        if last_label is None:
            raise ScanError(
                f"No token matches at position {position}",
                position
            )

        # Extract the matched text
        lexeme = text[position:position + last_length]

        # Add the token unless it should be skipped
        if not skip_tokens[last_label]:
            tokens.append(
                Token(
                    type=last_label,
                    lexeme=lexeme,
                    position=position
                )
            )

        # Move forward by the matched token length
        position += last_length

    return tokens