from pathlib import Path
import subprocess
import sys
import tiktoken

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from minitok.automata import build_token_dfa, scan
from minitok.spec import load_spec


def load_tokenizer_bundle(partb_dir: Path = ROOT / "partb"):
    partb_dir = Path(partb_dir)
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
    corpus_tiktoken_ids = encoding.encode(corpus)
    corpus_tiktoken_pieces = [
        encoding.decode_single_token_bytes(token_id).decode("utf-8", errors="replace")
        for token_id in corpus_tiktoken_ids
    ]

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
        "corpus_tiktoken_ids": corpus_tiktoken_ids,
        "corpus_tiktoken_pieces": corpus_tiktoken_pieces,
    }


def compute_corpus_stats(text: str, minitok_count: int, tiktoken_count: int):
    byte_size = len(text.encode("utf-8"))
    char_count = len(text)
    line_count = len(text.splitlines())

    return {
        "bytes": byte_size,
        "chars": char_count,
        "lines": line_count,
        "minitok_chars_per_tok": char_count / max(minitok_count, 1),
        "tiktoken_chars_per_tok": char_count / max(tiktoken_count, 1),
    }


def launch_streamlit_app(app_filename: str = "summary.py") -> None:
    app_path = Path(__file__).resolve().with_name(app_filename)
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path)]
    subprocess.run(cmd)


if __name__ == "__main__":
    launch_streamlit_app("summary.py")