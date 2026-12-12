from pathlib import Path
from minitok.bpe_from_scratch import train_bpe, encode, decode
import tiktoken

corpus = Path("partb/corpus.txt").read_text(encoding="utf-8")

enc = tiktoken.get_encoding("cl100k_base")
tk_ids = enc.encode(corpus)

print("Characters:", len(corpus))
print("Tiktoken tokens:", len(tk_ids))
print("Tiktoken roundtrip:", enc.decode(tk_ids) == corpus)

print("\nMerges | Scratch tokens | Tiktoken tokens | Roundtrip")

for n in [0, 10, 50, 100, 200, 500]:
    merges = train_bpe(corpus, n)
    tokens = encode(corpus, merges)

    print(len(merges), len(tokens), len(tk_ids),
          decode(tokens) == corpus, sep=" | ")
print("\n========== MERGE COMPARISON ==========")
merges = train_bpe(corpus, 500)

for i in [1, 2, 10, 25, 50]:
    a, b = merges[i - 1]
    merged = a + b

    ids = enc.encode(merged)
    pieces = [enc.decode_single_token_bytes(tid) for tid in ids]

    print(i, repr(a), repr(b), repr(merged), pieces)
print("\n========== OUTPUT COMPARISON ==========")

examples = [
    "imperturbable",
    "maximumEstimatedPathCost",
    "3.1415926535",
    "🧠"
]

for text in examples:
    scratch = encode(text, merges)
    ids = enc.encode(text)
    pieces = [enc.decode_single_token_bytes(tid) for tid in ids]

    print("\nInput:", text)
    print("Scratch BPE:", scratch)
    print("Tiktoken:", pieces)