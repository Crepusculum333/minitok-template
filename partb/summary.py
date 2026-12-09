import html
from pathlib import Path
import sys
import streamlit as st

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from compare import (
    ROOT,
    SAMPLE_CASES,
    compute_text_stats,
    load_tokenizer_bundle,
    run_comparison,
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Comparison Summary",
    page_icon="🍓",
    layout="wide",
)


# ==================================================
# CUTE PASTEL & BERRY PALETTE
# ==================================================

WHITE = "#FFFFFF"
SOFT_CREAM = "#FFFDF9"

PERIWINKLE = "#8F9BF2"
LAVENDER = "#C89FF2"
COTTON_CANDY = "#F296D8"

BERRY_INK = "#3B2352"
PLUM_TEXT = "#5C3D7A"
SOFT_PLUM = "#8A6DA6"

TINT_LAVENDER = "#F8F3FF"
TINT_PINK = "#FFF2F9"
TINT_PERIWINKLE = "#F2F4FF"

BORDER_SOFT = "#ECDDF7"
ACCENT_LINE = "#E2B8F0"


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown(
    f"""
<style>
.stApp {{
    background: linear-gradient(180deg, {SOFT_CREAM} 0%, {TINT_LAVENDER} 55%, {TINT_PINK} 100%);
    color: {BERRY_INK};
}}

.block-container {{
    max-width: 1160px;
    padding-top: 2.2rem;
    padding-bottom: 4rem;
}}

html, body, [class*="css"] {{
    font-family: "Segoe UI", sans-serif;
}}

h1 {{
    color: {BERRY_INK} !important;
    font-weight: 800 !important;
    letter-spacing: -0.5px;
}}

h2, h3, h4 {{
    color: {PLUM_TEXT} !important;
    font-weight: 700 !important;
}}

p, label {{
    color: {BERRY_INK};
}}

.stButton > button {{
    background: linear-gradient(115deg, {PERIWINKLE}, {LAVENDER}, {COTTON_CANDY}) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 14px !important;
    font-weight: 700 !important;
    padding: 0.65rem 1.35rem !important;
    box-shadow: 0 4px 14px rgba(200, 159, 242, 0.35);
}}

.stButton > button:hover {{
    filter: brightness(1.04);
    box-shadow: 0 6px 18px rgba(242, 150, 216, 0.45);
}}

div[data-testid="stMetric"] {{
    background: rgba(255, 255, 255, 0.88) !important;
    border: 1.5px solid {BORDER_SOFT} !important;
    border-radius: 18px !important;
    padding: 18px 20px !important;
    box-shadow: 0 3px 12px rgba(200, 159, 242, 0.14);
}}

div[data-testid="stMetricLabel"] {{
    color: {SOFT_PLUM} !important;
    font-weight: 600 !important;
}}

div[data-testid="stMetricValue"] {{
    color: {BERRY_INK} !important;
    font-weight: 800 !important;
}}

div[data-testid="stExpander"] {{
    background: rgba(255, 255, 255, 0.82) !important;
    border: 1.5px solid {BORDER_SOFT} !important;
    border-radius: 16px !important;
}}

div[data-testid="stExpander"] summary {{
    color: {PLUM_TEXT} !important;
    font-weight: 700 !important;
}}

hr {{
    border-color: {BORDER_SOFT} !important;
}}

#MainMenu, footer, header {{
    visibility: hidden;
}}
</style>
""",
    unsafe_allow_html=True,
)


# ==================================================
# CACHED DATA LOADER (TRACKS BOTH CORPUS & SPEC)
# ==================================================

@st.cache_resource
def get_bundle(partb_dir_str: str, corpus_mtime_ns: int, spec_mtime_ns: int):
    _ = (corpus_mtime_ns, spec_mtime_ns)
    return load_tokenizer_bundle(Path(partb_dir_str))


partb_dir = ROOT / "partb"
corpus_file = partb_dir / "corpus.txt"
spec_file = partb_dir / "tokens.json"

corpus_mtime_ns = corpus_file.stat().st_mtime_ns
spec_mtime_ns = spec_file.stat().st_mtime_ns
bundle = get_bundle(str(partb_dir), corpus_mtime_ns, spec_mtime_ns)

corpus = bundle["corpus"]
spec = bundle["spec"]
dfa = bundle["dfa"]
encoding = bundle["encoding"]
corpus_bytes = bundle["corpus_bytes"]
corpus_chars = bundle["corpus_chars"]
corpus_lines = bundle["corpus_lines"]
corpus_minitok = bundle["corpus_minitok"]
corpus_tiktoken = bundle["corpus_tiktoken"]


# ==================================================
# UI HELPERS
# ==================================================

def token_card(number: int, label: str, content: str, accent: str):
    safe_label = html.escape(str(label))
    safe_content = html.escape(str(content))
    st.markdown(
        f"""<div style="
            display:flex;
            align-items:center;
            gap:14px;
            background:{WHITE};
            border:1px solid {BORDER_SOFT};
            border-left:5px solid {accent};
            border-radius:12px;
            padding:11px 15px;
            margin:7px 0;
        ">
            <div style="
                color:{SOFT_PLUM};
                font-size:12px;
                font-weight:700;
                min-width:28px;
            ">#{number}</div>
            <div style="flex:1;">
                <div style="
                    color:{accent};
                    font-size:11px;
                    font-weight:800;
                    letter-spacing:0.4px;
                    margin-bottom:3px;
                ">{safe_label}</div>
                <div style="
                    color:{BERRY_INK};
                    font-size:14px;
                    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
                    overflow-wrap:anywhere;
                ">{safe_content}</div>
            </div>
        </div>""",
        unsafe_allow_html=True,
    )


def render_token_columns(own_tokens, ids, pieces, expanded: bool = False):
    left, right = st.columns(2)

    with left:
        st.markdown(
            f"**<span style='color:{PERIWINKLE}'>✦ MINITOK · {len(own_tokens)} TOKENS</span>**",
            unsafe_allow_html=True,
        )
        with st.expander("View Minitok tokens", expanded=expanded):
            for i, token in enumerate(own_tokens, 1):
                token_card(i, token.type, repr(token.lexeme), PERIWINKLE)

    with right:
        st.markdown(
            f"**<span style='color:{COTTON_CANDY}'>✿ TIKTOKEN · {len(ids)} TOKENS</span>**",
            unsafe_allow_html=True,
        )
        with st.expander("View Tiktoken tokens", expanded=expanded):
            for i, (token_id, piece) in enumerate(zip(ids, pieces), 1):
                token_card(i, f"ID {token_id}", repr(piece), COTTON_CANDY)


def show_comparison(name: str, sample: str):
    st.markdown(f"#### {html.escape(name)}")
    st.markdown(
        f"<div style='color:{SOFT_PLUM}; font-size:13px; margin-bottom:10px;'>"
        f"<strong>Input:</strong> <code>{html.escape(sample)}</code></div>",
        unsafe_allow_html=True,
    )
    try:
        own_tokens, ids, pieces = run_comparison(sample, dfa, spec, encoding)
        stats = compute_text_stats(sample, len(own_tokens), len(ids))
        st.caption(
            f"Size: {stats['bytes']:,} bytes · {stats['chars']:,} chars · "
            f"{stats['lines']:,} lines · Chars/tok: Minitok {stats['minitok_chars_per_tok']:.2f} / "
            f"Tiktoken {stats['tiktoken_chars_per_tok']:.2f}"
        )
        render_token_columns(own_tokens, ids, pieces, expanded=False)
    except Exception as error:
        st.error(f"Could not tokenize sample: {error}")


# ==================================================
# HEADER
# ==================================================

st.markdown(
    f"""<div style="
        text-align:center;
        background: linear-gradient(120deg, rgba(242,244,255,0.9), rgba(255,242,249,0.9));
        border: 1.5px solid {BORDER_SOFT};
        border-radius: 24px;
        padding: 28px 20px 24px;
        margin-bottom: 12px;
    ">
        <div style="font-size:44px; line-height:1.15;">🌷 🧠 🍓</div>
        <h1 style="font-size:40px; margin:8px 0 4px; color:{BERRY_INK};">
            Comparison Summary
        </h1>
        <div style="
            color:{PLUM_TEXT};
            font-size:14px;
            font-weight:700;
            letter-spacing:1.8px;
        ">MINITOK × TIKTOKEN</div>
        <div style="
            color:{SOFT_PLUM};
            font-size:14px;
            margin-top:6px;
        ">Corpus tokenization comparison: Rule-based lexer vs. Byte Pair Encoding</div>
    </div>""",
    unsafe_allow_html=True,
)

st.divider()


# ==================================================
# 01. CORPUS OVERVIEW
# ==================================================

st.markdown("## 01 · Corpus Overview")
top_left, top_right = st.columns([4, 1])
with top_left:
    st.caption(f"Calculated from `{corpus_file.name}` and `{spec_file.name}` in Part B.")
with top_right:
    if st.button("Reload Files 🔄", key="reload_corpus_btn"):
        get_bundle.clear()
        st.rerun()

r1_c1, r1_c2, r1_c3, r1_c4 = st.columns(4)
r1_c1.metric("Corpus size", f"{corpus_bytes:,} bytes")
r1_c2.metric("Characters", f"{corpus_chars:,}")
r1_c3.metric("Lines", f"{corpus_lines:,}")
r1_c4.metric("Minitok token classes", f"{len(spec.tokens):,}")

r2_c1, r2_c2, r2_c3 = st.columns(3)
r2_c1.metric("Minitok tokens", f"{len(corpus_minitok):,}")
r2_c2.metric("Tiktoken tokens", f"{len(corpus_tiktoken):,}")
r2_c3.metric("Tiktoken vocabulary", f"{encoding.n_vocab:,}")

st.markdown(
    f"""<div style="
        background:{WHITE};
        border:1.5px solid {BORDER_SOFT};
        border-left:5px solid {LAVENDER};
        border-radius:14px;
        padding:16px 20px;
        margin-top:16px;
    ">
        <div style="color:{PLUM_TEXT}; font-weight:700; margin-bottom:5px;">
            ✨ A note about vocabulary size
        </div>
        <div style="color:{BERRY_INK}; font-size:14px; line-height:1.6;">
            Minitok uses token classes defined by your token specification and does not
            have a fixed learned vocabulary like Tiktoken. Comparing token class count
            directly to Tiktoken's vocabulary size is apples-to-oranges.
        </div>
    </div>""",
    unsafe_allow_html=True,
)

st.divider()


# ==================================================
# 02. CORPUS SAMPLE BREAKDOWN
# ==================================================

st.markdown("## 02 · Corpus Token Breakdown")
st.caption("Inspect how both tokenizers split sample patterns from the corpus.")

for name, example in SAMPLE_CASES.items():
    with st.expander(f"✦ {name}"):
        show_comparison(name, example)

st.divider()


# ==================================================
# 03. THEORY TO PRACTICE
# ==================================================

st.markdown("## 03 · Theory Meets Practice")

theory_cards = [
    (
        "01 · Regular Expressions and Hand-written Lexers",
        TINT_PERIWINKLE,
        PERIWINKLE,
        "Regular expressions describe patterns used to recognize lexical units. "
        "In Minitok, these patterns are converted into finite automata and used "
        "by a lexer to identify tokens such as identifiers, numbers, and punctuation.",
    ),
    (
        "02 · BPE and Learned Subword Tokens",
        TINT_PINK,
        COTTON_CANDY,
        "Byte Pair Encoding (BPE) learns frequent adjacent byte sequences from "
        "training data. Instead of relying solely on manually written token classes, "
        "Tiktoken segments text using a learned subword vocabulary.",
    ),
    (
        "03 · Why are they finite-state-flavored?",
        TINT_LAVENDER,
        LAVENDER,
        "Both approaches deal with finite sets and sequential text processing. "
        "Minitok's lexer runs on a finite automaton with states and transitions, "
        "whereas BPE applies learned merge rules over a finite vocabulary rather "
        "than acting as a pure DFA itself.",
    ),
]

for title, bg, border_col, body in theory_cards:
    with st.expander(title):
        st.markdown(
            f"""<div style="
                background:{bg};
                border-left:4px solid {border_col};
                padding:15px 18px;
                border-radius:12px;
                color:{BERRY_INK};
                font-size:14px;
                line-height:1.65;
            ">{html.escape(body)}</div>""",
            unsafe_allow_html=True,
        )

st.divider()


# ==================================================
# 04. OVERALL OBSERVATION
# ==================================================

st.markdown("## 04 · Overall Observation")

minitok_len = len(corpus_minitok)
tiktoken_len = len(corpus_tiktoken)
difference = tiktoken_len - minitok_len

if difference > 0:
    observation = f"Tiktoken produced {difference:,} more tokens than Minitok on corpus.txt."
elif difference < 0:
    observation = f"Minitok produced {abs(difference):,} more tokens than Tiktoken on corpus.txt."
else:
    observation = "Both tokenizers produced the exact same number of tokens on corpus.txt."

corpus_stats = compute_text_stats(corpus, minitok_len, tiktoken_len)

st.markdown(
    f"<h3 style='color:{PLUM_TEXT}; margin-bottom:12px;'>Corpus Comparison</h3>",
    unsafe_allow_html=True,
)

st.markdown(
    f"""<div style="
        background: linear-gradient(125deg, {TINT_LAVENDER}, {TINT_PINK});
        border: 1.5px solid {BORDER_SOFT};
        border-left: 5px solid {COTTON_CANDY};
        border-radius: 18px;
        padding: 22px 26px;
        box-shadow: 0 4px 16px rgba(242, 150, 216, 0.16);
    ">
        <p style="
            color: {BERRY_INK};
            font-size: 16px;
            font-weight: 700;
            margin: 0 0 10px 0;
        ">{html.escape(observation)}</p>
        <p style="
            color: {PLUM_TEXT};
            font-size: 14px;
            font-weight: 600;
            margin: 0 0 12px 0;
        ">Average characters per token on corpus.txt — Minitok: {corpus_stats['minitok_chars_per_tok']:.2f} · Tiktoken: {corpus_stats['tiktoken_chars_per_tok']:.2f}</p>
        <p style="
            color: {SOFT_PLUM};
            font-size: 15px;
            line-height: 1.75;
            margin: 0;
        ">A rule-based DFA lexer groups characters into explicit syntactic classes, while BPE merges frequent byte pairs into subwords—leading to noticeably different token counts and boundaries on corpus.txt.</p>
    </div>""",
    unsafe_allow_html=True,
)


# ==================================================
# FOOTER
# ==================================================

st.markdown(
    f"""<div style="
        text-align:center;
        padding-top:34px;
        color:{SOFT_PLUM};
        font-size:12px;
        font-weight:600;
        letter-spacing:2px;
    ">✦ COMPARISON SUMMARY · MINITOK × TIKTOKEN ✦</div>""",
    unsafe_allow_html=True,
)