"""BONUS — Byte-Pair Encoding from scratch (+2% course-total bonus).

Standard library ONLY in this module (tiktoken is for Part B comparisons,
not here). Implement:

  train_bpe(corpus: str, num_merges: int) -> list[tuple[str, str]]
      Learn `num_merges` merge rules from the corpus. Start from the
      character-level vocabulary; repeatedly merge the most frequent
      adjacent pair; record rules in order. Ties: deterministic (e.g.,
      lexicographically smallest pair first).

  encode(text: str, merges: list[tuple[str, str]]) -> list[str]
      Apply merge rules in training order to `text` (start from its
      character sequence) and return the final token list.

  decode(tokens: list[str]) -> str
      Inverse of encode (concatenation).

Autograded by tests/test_bpe_bonus.py. Keep the exact signatures above.
"""

from __future__ import annotations


def train_bpe(corpus: str, num_merges: int) -> list[tuple[str, str]]:
    tokens = list(corpus)
    merges = []

    for _ in range(num_merges):

        # Count adjacent pairs
        pair_counts = {}

        for i in range(len(tokens) - 1):
            pair = (tokens[i], tokens[i + 1])
            pair_counts[pair] = pair_counts.get(pair, 0) + 1

        # Stop if there are no adjacent pairs
        if not pair_counts:
            break

        # Select the most frequent pair
        # In case of ties, use lexicographic ordering
        best_pair = min(
            pair_counts,
            key=lambda pair: (-pair_counts[pair], pair)
        )

        # Record the merge rule
        merges.append(best_pair)

        new_tokens = []
        i = 0

        while i < len(tokens):
            if (
                i < len(tokens) - 1
                and (tokens[i], tokens[i + 1]) == best_pair
            ):
                merged_token = tokens[i] + tokens[i + 1]
                new_tokens.append(merged_token)
                i += 2

            else:
                new_tokens.append(tokens[i])
                i += 1

        # Update the token sequence
        tokens = new_tokens

    return merges


def encode(text: str, merges: list[tuple[str, str]]) -> list[str]:
    tokens = list(text)
 
    for merge in merges:
        new_tokens = []
        i = 0
 
        while i < len(tokens):
 
            if i < len(tokens) - 1 and (tokens[i], tokens[i + 1]) == merge:
                new_tokens.append(tokens[i] + tokens[i + 1])
                i += 2
 
            else:
                new_tokens.append(tokens[i])
                i += 1
 
        tokens = new_tokens
 
    return tokens
 
def decode(tokens: list[str]) -> str:
    return "".join(tokens)
