from pathlib import Path
import subprocess
import sys
import tiktoken

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from minitok.automata import build_token_dfa, scan
from minitok.spec import load_spec

SAMPLE_CASES = {
    "Rare words": "imperturbable sanctimonious peradventure promulgate abstruse",
    "Long identifiers": (
        "maximumEstimatedPathCost "
        "extraordinarilyUncharacteristicIdentifier"
    ),
    "Numbers": "987654321 3.1415926535 -42 0.000001",
    "Emoji": "🦉 🕯️ 🖤 😂",
}


def load_tokenizer_bundle(partb_dir: Path = ROOT / "partb"):
    corpus_path = partb_dir / "corpus.txt"
    spec_path = partb_dir / "tokens.json"

    corpus = corpus_path.read_text(encoding="utf-8")
    corpus_bytes = corpus_path.stat().st_size
    corpus_mtime_ns = corpus_path.stat().st_mtime_ns
    spec_mtime_ns = spec_path.stat().st_mtime_ns

    spec = load_spec(str(spec_path))
    dfa = build_token_dfa(spec)
    encoding = tiktoken.get_encoding("cl100k_base")

    corpus_minitok = scan(dfa, spec, corpus)
    corpus_tiktoken = encoding.encode(corpus)

    return {
        "corpus": corpus,
        "corpus_bytes": corpus_bytes,
        "corpus_chars": len(corpus),
        "corpus_lines": len(corpus.splitlines()),
        "corpus_mtime_ns": corpus_mtime_ns,
        "spec_mtime_ns": spec_mtime_ns,
        "spec": spec,
        "dfa": dfa,
        "encoding": encoding,
        "corpus_minitok": corpus_minitok,
        "corpus_tiktoken": corpus_tiktoken,
    }


def run_comparison(sample: str, dfa, spec, encoding):
    minitok_tokens = scan(dfa, spec, sample)
    token_ids = encoding.encode(sample)
    token_pieces = [
        encoding.decode_single_token_bytes(token_id)
        for token_id in token_ids
    ]
    return minitok_tokens, token_ids, token_pieces


def compute_text_stats(text: str, minitok_count: int, tiktoken_count: int):
    byte_size = len(text.encode("utf-8"))
    char_count = len(text)
    line_count = len(text.splitlines())
    minitok_chars_per_tok = char_count / max(minitok_count, 1)
    tiktoken_chars_per_tok = char_count / max(tiktoken_count, 1)

    return {
        "bytes": byte_size,
        "chars": char_count,
        "lines": line_count,
        "minitok_chars_per_tok": minitok_chars_per_tok,
        "tiktoken_chars_per_tok": tiktoken_chars_per_tok,
    }


def launch_streamlit_app(app_filename: str = "summary.py") -> None:
    app_path = Path(__file__).resolve().with_name(app_filename)
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path)]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    launch_streamlit_app("summary.py")