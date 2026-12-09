import html
from pathlib import Path
import sys
import streamlit as st

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from compare import ROOT, compute_corpus_stats, load_tokenizer_bundle


# ==================================================
# PAGE CONFIG & PALETTE
# ==================================================

st.set_page_config(page_title="Comparison Summary", page_icon="🍓", layout="wide")

WHITE, CREAM = "#FFFFFF", "#FFFDF9"
PERIWINKLE, LAVENDER, COTTON = "#8F9BF2", "#C89FF2", "#F296D8"
INK, PLUM, SOFT_PLUM = "#3B2352", "#5C3D7A", "#8A6DA6"
TINT_L, TINT_P, TINT_PW = "#F8F3FF", "#FFF2F9", "#F2F4FF"
BORDER = "#ECDDF7"


st.markdown(f"""
<style>
.stApp {{ background: linear-gradient(180deg,{CREAM} 0%,{TINT_L} 55%,{TINT_P} 100%); color:{INK}; }}
.block-container {{ max-width:1160px; padding-top:2.2rem; padding-bottom:4rem; }}
html, body, [class*="css"] {{ font-family:"Segoe UI", sans-serif; }}
h1 {{ color:{INK} !important; font-weight:800 !important; letter-spacing:-.5px; }}
h2, h3, h4 {{ color:{PLUM} !important; font-weight:700 !important; }}
p, label {{ color:{INK}; }}
.stButton > button {{
    background:linear-gradient(115deg,{PERIWINKLE},{LAVENDER},{COTTON}) !important;
    color:#FFF !important; border:none !important; border-radius:14px !important;
    font-weight:700 !important; padding:.65rem 1.35rem !important;
    box-shadow:0 4px 14px rgba(200,159,242,.35);
}}
.stButton > button:hover {{ filter:brightness(1.04); }}
div[data-testid="stMetric"] {{
    background:rgba(255,255,255,.88) !important; border:1.5px solid {BORDER} !important;
    border-radius:18px !important; padding:18px 20px !important;
    box-shadow:0 3px 12px rgba(200,159,242,.14);
}}
div[data-testid="stMetricLabel"] {{ color:{SOFT_PLUM} !important; font-weight:600 !important; }}
div[data-testid="stMetricValue"] {{ color:{INK} !important; font-weight:800 !important; }}
div[data-testid="stExpander"] {{
    background:rgba(255,255,255,.82) !important; border:1.5px solid {BORDER} !important;
    border-radius:16px !important;
}}
div[data-testid="stExpander"] summary {{ color:{PLUM} !important; font-weight:700 !important; }}
hr {{ border-color:{BORDER} !important; }}
#MainMenu, footer, header {{ visibility:hidden; }}
</style>
""", unsafe_allow_html=True)


# ==================================================
# DATA
# ==================================================

@st.cache_resource
def get_bundle(partb_dir_str, corpus_mtime_ns, spec_mtime_ns):
    _ = (corpus_mtime_ns, spec_mtime_ns)
    return load_tokenizer_bundle(Path(partb_dir_str))


partb_dir = ROOT / "partb"
corpus_file, spec_file = partb_dir / "corpus.txt", partb_dir / "tokens.json"
bundle = get_bundle(
    str(partb_dir),
    corpus_file.stat().st_mtime_ns,
    spec_file.stat().st_mtime_ns,
)

corpus, spec, encoding = bundle["corpus"], bundle["spec"], bundle["encoding"]
corpus_bytes, corpus_chars, corpus_lines = bundle["corpus_bytes"], bundle["corpus_chars"], bundle["corpus_lines"]
corpus_minitok, tk_ids, tk_pieces = bundle["corpus_minitok"], bundle["corpus_tiktoken_ids"], bundle["corpus_tiktoken_pieces"]
stats = compute_corpus_stats(corpus, len(corpus_minitok), len(tk_ids))


# ==================================================
# SMALL HELPERS
# ==================================================

def _vis(ch):
    return {"\r": "<code>␍</code>", "\n": "<code>␊</code>", "\t": "<code>␉</code>"}.get(ch, html.escape(ch))


def _vis_str(s):
    return "".join(_vis(c) for c in s)


def _card(body_html, *, bg=WHITE, border_left=BORDER, border_width="1px", pad="10px 14px", font="13px"):
    st.markdown(
        f'<div style="background:{bg};border:{border_width} solid {BORDER};'
        f'border-left:5px solid {border_left};border-radius:12px;'
        f'padding:{pad};margin:6px 0;font-size:{font};">{body_html}</div>',
        unsafe_allow_html=True,
    )


def _chip(text, color):
    return f"<span style='color:{color};font-weight:700;'>{html.escape(text)}</span>"


def _glyph(s, size="16px"):
    if any(ord(c) > 0x2000 for c in s):
        return f"<span style='font-size:{size};'>{_vis_str(s)}</span>"
    return f"<code>{_vis_str(s)}</code>"


def token_card(n, label, content, accent):
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:14px;background:{WHITE};'
        f'border:1px solid {BORDER};border-left:5px solid {accent};border-radius:12px;'
        f'padding:11px 15px;margin:7px 0;">'
        f'<div style="color:{SOFT_PLUM};font-size:12px;font-weight:700;min-width:28px;">#{n}</div>'
        f'<div style="flex:1;">'
        f'<div style="color:{accent};font-size:11px;font-weight:800;letter-spacing:.4px;margin-bottom:3px;">{html.escape(str(label))}</div>'
        f'<div style="color:{INK};font-size:14px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;overflow-wrap:anywhere;">{html.escape(str(content))}</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )


def render_token_columns(own_tokens, ids, pieces, expanded=False):
    left, right = st.columns(2)
    with left:
        st.markdown(f"**<span style='color:{PERIWINKLE}'>✦ MINITOK · {len(own_tokens)} TOKENS</span>**", unsafe_allow_html=True)
        with st.expander("View Minitok tokens", expanded=expanded):
            for i, t in enumerate(own_tokens, 1):
                token_card(i, t.type, repr(t.lexeme), PERIWINKLE)
    with right:
        st.markdown(f"**<span style='color:{COTTON}'>✿ TIKTOKEN · {len(ids)} TOKENS</span>**", unsafe_allow_html=True)
        with st.expander("View Tiktoken tokens", expanded=expanded):
            for i, (tid, piece) in enumerate(zip(ids, pieces), 1):
                token_card(i, f"ID {tid}", repr(piece), COTTON)


# ==================================================
# HEADER
# ==================================================

st.markdown(
    f'<div style="text-align:center;background:linear-gradient(120deg,rgba(242,244,255,.9),rgba(255,242,249,.9));'
    f'border:1.5px solid {BORDER};border-radius:24px;padding:28px 20px 24px;margin-bottom:12px;">'
    f'<div style="font-size:44px;line-height:1.15;">🌷 🧠 🍓</div>'
    f'<h1 style="font-size:40px;margin:8px 0 4px;color:{INK};">Comparison Summary</h1>'
    f'<div style="color:{PLUM};font-size:14px;font-weight:700;letter-spacing:1.8px;">MINITOK × TIKTOKEN</div>'
    f'<div style="color:{SOFT_PLUM};font-size:14px;margin-top:6px;">Corpus tokenization comparison: Rule-based lexer vs. Byte Pair Encoding</div>'
    f'</div>',
    unsafe_allow_html=True,
)
st.divider()


# ==================================================
# 01 · OVERVIEW
# ==================================================

st.markdown("## 01 · Corpus Overview")
c1, c2 = st.columns([4, 1])
with c1:
    st.caption(f"From `{corpus_file.name}` and `{spec_file.name}` in Part B.")
with c2:
    if st.button("Reload Files 🔄", key="reload_corpus_btn"):
        get_bundle.clear()
        st.rerun()

r1 = st.columns(4)
r1[0].metric("Corpus size", f"{corpus_bytes:,} bytes")
r1[1].metric("Characters", f"{corpus_chars:,}")
r1[2].metric("Lines", f"{corpus_lines:,}")
r1[3].metric("Minitok classes", f"{len(spec.tokens):,}")

r2 = st.columns(3)
r2[0].metric("Minitok tokens", f"{len(corpus_minitok):,}")
r2[1].metric("Tiktoken tokens", f"{len(tk_ids):,}")
r2[2].metric("Tiktoken vocab", f"{encoding.n_vocab:,}")

_card(
    f'<div style="color:{PLUM};font-weight:700;margin-bottom:5px;">✨ A note about vocabulary size</div>'
    f'<div style="color:{INK};font-size:14px;line-height:1.6;">'
    f'Minitok uses token classes from your spec — not a fixed learned vocabulary like Tiktoken. '
    f'Comparing token class count to a 100K-token learned vocabulary is apples-to-oranges.</div>',
    bg=WHITE, border_left=LAVENDER, border_width="1.5px", pad="16px 20px", font="14px",
)
st.divider()


# ==================================================
# 02 · TOKEN BREAKDOWN
# ==================================================

st.markdown("## 02 · Corpus Token Breakdown")
st.caption("Full token breakdown for `corpus.txt` across both tokenizers.")
st.caption(
    f"Size: {stats['bytes']:,} bytes · {stats['chars']:,} chars · {stats['lines']:,} lines · "
    f"Chars/tok — Minitok {stats['minitok_chars_per_tok']:.2f} / Tiktoken {stats['tiktoken_chars_per_tok']:.2f}"
)

render_token_columns(corpus_minitok, tk_ids, tk_pieces, expanded=False)

with st.expander("View raw corpus.txt"):
    st.code(corpus, language="text")
st.divider()


# ==================================================
# 03 · HOW EACH TOKENIZER WORKS
# ==================================================

st.markdown("## 03 · How Each Tokenizer Works")
st.caption("Same problem — split text into pieces — two fundamentally different algorithms.")

theory_cards = [
    (
        "01 · Minitok: Regex → NFA → DFA → maximal munch",
        TINT_PW, PERIWINKLE,
        "<b>1. Parse regex.</b> Each class in tokens.json is parsed into an AST "
        "(precedence: <code>*</code> &gt; concat &gt; <code>|</code>).<br>"
        "<b>2. Compile to NFA</b> (Thompson's construction, Sipser §1.3). A literal is a "
        "two-state chain; a union branches; a star loops; concatenation chains them.<br>"
        "<b>3. Convert to DFA</b> (subset construction, Sipser §1.2). Tracks <i>sets</i> of "
        "NFA states and collapses to single DFA states. When two classes both accept, "
        "the one declared earliest in the spec wins.<br>"
        "<b>4. Scan (maximal munch).</b> From each position, run the DFA as far as possible, "
        "remember the <i>last</i> accepting state, emit that match, advance, repeat. "
        "If no accepting state was ever reached → <code>ScanError</code>.",
    ),
    (
        "02 · Tiktoken: learned Byte-Pair Encoding",
        TINT_P, COTTON,
        "<b>Trained once, offline</b> on a huge corpus. Start with 256 single-byte tokens "
        "(one per byte value). Repeatedly find the most frequent adjacent pair, merge it "
        "into a new token, add to vocabulary. Repeat ~100,000 times. Common chunks like "
        "<code>the</code>, <code>ing</code>, <code> };\\n</code> end up as single learned "
        "tokens; rarer sequences stay as smaller pieces.<br>"
        "<b>At inference</b>, <code>encode(text)</code> splits to raw bytes, then applies the "
        "learned merge rules greedily. No DFA, no regex, no spec, no per-input compilation — "
        "the same rules apply to every input.",
    ),
    (
        "03 · Why both feel finite-state-y — and why only one is a DFA",
        TINT_L, LAVENDER,
        "Both are <b>deterministic and finite</b>: from the current position, the next token "
        "depends on a bounded amount of state, processed left-to-right in one pass. "
        "That's why both feel finite-state-flavored.<br><br>"
        "But only Minitok is literally a finite automaton. Its scanner is a DFA with states "
        "and transitions. Tiktoken's merge rules are <b>not</b> a DFA — they're a learned "
        "list of pairwise substitutions applied greedily, closer to repeated string rewriting "
        "than automaton traversal.<br><br>"
        "<b>The trade-off:</b> a DFA is exact and inspectable — every token it can produce "
        "is visible in your spec. A learned vocabulary is general and opaque — it handles "
        "any input, but you cannot enumerate or edit its 100,277 rules.",
    ),
]

for title, bg, bc, body in theory_cards:
    with st.expander(title):
        _card(body, bg=bg, border_left=bc, pad="15px 18px", font="13px")
st.divider()


# ==================================================
# 04 · OVERALL OBSERVATION
# ==================================================

st.markdown("## 04 · Overall Observation")
diff = len(tk_ids) - len(corpus_minitok)
observation = (
    f"Tiktoken produced {diff:,} more tokens than Minitok." if diff > 0
    else f"Minitok produced {abs(diff):,} more tokens than Tiktoken." if diff < 0
    else "Both produced the same number of tokens."
)

st.markdown(
    f'<div style="background:linear-gradient(125deg,{TINT_L},{TINT_P});border:1.5px solid {BORDER};'
    f'border-left:5px solid {COTTON};border-radius:18px;padding:22px 26px;'
    f'box-shadow:0 4px 16px rgba(242,150,216,.16);">'
    f'<p style="color:{INK};font-size:16px;font-weight:700;margin:0 0 10px 0;">{html.escape(observation)}</p>'
    f'<p style="color:{PLUM};font-size:14px;font-weight:600;margin:0 0 12px 0;">'
    f'Chars/token — Minitok {stats["minitok_chars_per_tok"]:.2f} · Tiktoken {stats["tiktoken_chars_per_tok"]:.2f}</p>'
    f'<p style="color:{SOFT_PLUM};font-size:15px;line-height:1.75;margin:0;">'
    f'A rule-based DFA lexer groups characters into explicit syntactic classes, while BPE merges '
    f'frequent byte pairs into subwords — leading to noticeably different token counts and boundaries.</p>'
    f'</div>',
    unsafe_allow_html=True,
)
st.divider()


# ==================================================
# 05 · WHAT MINITOK CAN AND CANNOT SEE
# ==================================================

st.markdown("## 05 · What Minitok Can and Cannot See")
st.caption(
    f"Minitok spec classes: {', '.join(t.name for t in spec.tokens)}. "
    f"Minitok sees only what these classes declare; Tiktoken needs no spec."
)


def _byte_to_char_offsets(text):
    mapping = [0] * (len(text.encode("utf-8")) + 1)
    b = 0
    for ci, ch in enumerate(text):
        n = len(ch.encode("utf-8"))
        for _ in range(n):
            mapping[b] = ci
            b += 1
    mapping[b] = len(text)
    return mapping


corpus_bytes_utf8 = corpus.encode("utf-8")
byte_to_char = _byte_to_char_offsets(corpus)


def _build_minitok_spans(text, tokens):
    spans, cursor = [], 0
    for tok in tokens:
        lex_b = tok.lexeme.encode("utf-8")
        if not lex_b:
            continue
        idx = corpus_bytes_utf8.find(lex_b, cursor)
        if idx < 0:
            return None
        spans.append((idx, idx + len(lex_b), tok))
        cursor = idx + len(lex_b)
    return spans


def _build_tiktoken_spans(text, ids):
    spans, cursor = [], 0
    for tid in ids:
        try:
            piece = encoding.decode_single_token_bytes(tid)
        except Exception:
            return None
        if not corpus_bytes_utf8.startswith(piece, cursor):
            return None
        spans.append((cursor, cursor + len(piece), tid))
        cursor += len(piece)
    return spans


minitok_spans = _build_minitok_spans(corpus, corpus_minitok)
tiktoken_spans = _build_tiktoken_spans(corpus, tk_ids)

if minitok_spans is None or tiktoken_spans is None:
    st.info("Token alignment could not be computed. Aggregate metrics above are still valid.")
else:
    # Precompute all disagreement regions ONCE, shared by findings + regions display.
    mt_bounds = {s for a, b, _ in minitok_spans for s in (a, b)}
    tk_bounds = {s for a, b, _ in tiktoken_spans for s in (a, b)}
    dis = {p for p in (mt_bounds ^ tk_bounds) if 0 < p < len(corpus_bytes_utf8)}

    regions_raw = []
    if dis:
        s = p = sorted(dis)[0]
        for q in sorted(dis)[1:]:
            if q == p + 1:
                p = q
            else:
                regions_raw.append((s, p))
                s = p = q
        regions_raw.append((s, p))

    # Enrich regions: char offsets, snippet, per-tokenizer contents, whitespace flag.
    regions = []
    for a_byte, b_byte in regions_raw:
        lo = max(0, a_byte - 2)
        hi = min(len(corpus_bytes_utf8), b_byte + 2)
        lo_c, hi_c = byte_to_char[lo], byte_to_char[hi]
        snippet = corpus[lo_c:hi_c]
        mt_in = [t for x, y, t in minitok_spans if x < hi and y > lo]
        tk_in = [tid for x, y, tid in tiktoken_spans if x < hi and y > lo]
        if len(mt_in) == len(tk_in):
            continue
        whitespace_only = all(ch.isspace() or ch in "{}()[];:," for ch in snippet)
        regions.append({
            "lo_c": lo_c, "hi_c": hi_c, "snippet": snippet,
            "mt_types": [t.type for t in mt_in],
            "mt_lexemes": [t.lexeme for t in mt_in],
            "tk_ids": tk_in,
            "tk_recombined": b"".join(encoding.decode_single_token_bytes(t) for t in tk_in).decode("utf-8", "replace"),
            "tk_count": len(tk_in),
            "whitespace_only": whitespace_only,
            "is_unicode": any(ord(c) > 0x2000 for c in snippet),
        })

    ws_count = sum(1 for r in regions if r["whitespace_only"])
    ws_pct = (100.0 * ws_count / len(regions)) if regions else 0.0

    # -----------------------------------------------------------------
    # EMOJI CHECK
    # -----------------------------------------------------------------
    st.markdown(f"<h4 style='color:{PLUM};margin-top:6px;font-size:15px;'>Emoji check</h4>", unsafe_allow_html=True)

    emoji_candidates = ["🕯️", "🦉", "🖤", "😂", "🧠", "💜", "🌈", "💀", "🦋", "🫀"]
    emoji_rows = []

    for emoji in emoji_candidates:
        count = corpus.count(emoji)
        if not count:
            continue
        start = corpus.find(emoji)
        sb = len(corpus[:start].encode("utf-8"))
        eb = sb + len(emoji.encode("utf-8"))
        mt = [t for a, b, t in minitok_spans if a < eb and b > sb]
        tk = [tid for a, b, tid in tiktoken_spans if a < eb and b > sb]
        tk_rec = b"".join(encoding.decode_single_token_bytes(t) for t in tk).decode("utf-8", "replace")

        if len(mt) == 1 and mt[0].lexeme == emoji and mt[0].type == "EMOJI":
            status, ok = "✅ one EMOJI token — exact match", True
        elif len(mt) == 1 and mt[0].lexeme == emoji:
            status, ok = f"⚠️ one token, type is {mt[0].type!r} (not EMOJI)", False
        elif mt and all(t.type == "EMOJI" for t in mt):
            status, ok = f"⚠️ {len(mt)} EMOJI token(s) — split by code point", False
        else:
            status, ok = f"❌ {len(mt)} token(s), types: {', '.join(t.type for t in mt) or '—'}", False

        emoji_rows.append({
            "emoji": emoji, "count": count, "status": status, "ok": ok,
            "mt_types": [t.type for t in mt], "mt_lexemes": [t.lexeme for t in mt],
            "tk_rec": tk_rec, "tk_count": len(tk),
            "codepoints": " + ".join(f"U+{ord(c):04X}" for c in emoji),
        })

    for row in emoji_rows:
        mt_detail = ", ".join(row["mt_types"]) or "—"
        mt_view = " · ".join(_glyph(lx) for lx in row["mt_lexemes"]) or "—"
        border = "#2E7D32" if row["ok"] else "#C2185B"
        _card(
            f'<div style="display:flex;align-items:center;gap:12px;">'
            f'<div style="font-size:24px;line-height:1;">{html.escape(row["emoji"])}</div>'
            f'<div style="flex:1;">'
            f'<div style="color:{INK};font-weight:800;font-size:13px;">'
            f'{html.escape(row["emoji"])} · appears {row["count"]}× '
            f'<span style="color:{SOFT_PLUM};font-weight:500;font-size:11px;">({row["codepoints"]})</span></div>'
            f'<div style="color:{PLUM};font-size:12px;margin-top:2px;">'
            f'Minitok: {html.escape(row["status"])} · types: <code>{html.escape(mt_detail)}</code> · lexemes: {mt_view}</div>'
            f'<div style="color:{SOFT_PLUM};font-size:12px;margin-top:2px;">'
            f'Tiktoken: {row["tk_count"]} byte-piece(s) → recombined: <span style="font-size:16px;">{_vis_str(row["tk_rec"])}</span></div>'
            f'</div></div>',
            border_left=border,
        )

    # -----------------------------------------------------------------
    # FINDINGS
    # -----------------------------------------------------------------
    st.markdown(f"<h4 style='color:{PLUM};margin-top:18px;font-size:15px;'>Findings in plain language</h4>", unsafe_allow_html=True)

    cr_count = corpus.count("\r")
    vs16_count = corpus.count("\ufe0f")
    hazard_count = sum(1 for t in corpus_minitok if t.type == "FLOAT" and any(not (c.isdigit() or c == ".") for c in t.lexeme))
    mt_emoji = sum(1 for t in corpus_minitok if t.type == "EMOJI")
    emoji_cps = sum(1 for c in corpus if ord(c) >= 0x1F300)

    findings = [
        ("high", "Rule coverage is all-or-nothing",
         f"Minitok tokenized this corpus cleanly — {mt_emoji} emoji, all punctuation — "
         f"because every character is covered by a rule. Add one uncovered character "
         f"(new emoji, Cyrillic letter, Windows `\\r`) and the scan raises `ScanError`.",
         "This is Minitok's central property: its vocabulary is exactly the classes "
         "in tokens.json, no more. Tiktoken has no coverage requirement — it works on "
         "raw bytes and can tokenize anything. Precision on one corpus vs. generality across all."),
        ("high", "Emoji are recognized because they were pre-listed",
         f"{emoji_cps} emoji code points → {mt_emoji} EMOJI tokens. Every match succeeded "
         f"because the spec lists the exact code point sequence in EMOJI.",
         "A new emoji has no rule and crashes the scan. Tiktoken needs no list — new emoji "
         "are just new bytes. Minitok's vocabulary is frozen at spec-write time."),
        ("high", "`<letter>` means ASCII only",
         "In regex_compiler.py, `<letter>` = `string.ascii_letters` (a–z, A–Z). "
         "Non-ASCII letters — é, ñ, Ω, Ж, ح — belong to no class.",
         "Any non-ASCII letter in the input crashes the scan. Tiktoken handles multilingual "
         "text because it operates on bytes learned from global training data."),
        ("info", "FLOAT and INT allow zero-length matches",
         f"`FLOAT` = `<digit>*.<digit>*` and `INT` = `<digit>*`. `.` is unescaped. "
         f"Over-eager FLOAT tokens here: {hazard_count}.",
         "On other inputs `5x` could be eaten as one FLOAT token; zero-length matches risk "
         "infinite loops if the scanner doesn't guard them. Tiktoken has no hand-written "
         "pattern to be wrong about."),
        ("high" if vs16_count else "info", "🕯️ = candle + variation selector (2 code points)",
         f"`🕯️` = U+1F56F + U+FE0F. The variation selector appears {vs16_count}×. The spec "
         f"lists the two-codepoint sequence verbatim, so it matches.",
         "If the spec listed only `🕯` (bare candle), the selector would be orphaned and "
         "crash. Tiktoken sees only bytes, so this never matters."),
        ("info", "Whitespace folding is BPE style, not a Minitok bug",
         f"Of {len(regions)} boundary-disagreement regions, {ws_count} ({ws_pct:.0f}%) differ "
         f"only in whether trailing whitespace is glued onto the previous token.",
         "BPE was learned on text where `' }\\n'` is a common chunk, so it merges. Minitok's "
         "WS is a skip-class, so it discards whitespace. Design choice, not a bug."),
    ]

    BADGE = {"high": ("#C2185B", "⚠️"), "ok": ("#2E7D32", "✅"), "info": ("#3F51B5", "ℹ️")}
    for sev, title, happened, matters in findings:
        fg, icon = BADGE[sev]
        _card(
            f'<div style="color:{INK};font-weight:800;font-size:13px;">{icon} {html.escape(title)}</div>'
            f'<div style="color:{PLUM};font-size:12.5px;margin-top:5px;line-height:1.55;"><b>What happened:</b> {_vis_str(happened)}</div>'
            f'<div style="color:{SOFT_PLUM};font-size:12.5px;margin-top:4px;line-height:1.55;"><b>Why it matters:</b> {_vis_str(matters)}</div>',
            border_left=fg,
        )

    # -----------------------------------------------------------------
    # UNICODE / EMOJI DISAGREEMENTS (top 5)
    # -----------------------------------------------------------------
    unicode_regions = [r for r in regions if r["is_unicode"]]
    if unicode_regions:
        st.markdown(f"<h4 style='color:{PLUM};margin-top:18px;font-size:15px;'>Emoji / unicode disagreements</h4>", unsafe_allow_html=True)
        for idx, r in enumerate(unicode_regions[:5], 1):
            mt_view = " · ".join(_glyph(lx) for lx in r["mt_lexemes"]) or "—"
            _card(
                f'<div style="color:{SOFT_PLUM};font-size:11px;font-weight:800;letter-spacing:.4px;">'
                f'REGION #{idx} · chars {r["lo_c"]}–{r["hi_c"]} · text: {_vis_str(r["snippet"])}</div>'
                f'<div style="color:{PERIWINKLE};font-size:13px;font-weight:700;margin-top:5px;">'
                f'Minitok: {mt_view} <span style="color:{SOFT_PLUM};font-weight:500;">({", ".join(r["mt_types"]) or "—"})</span></div>'
                f'<div style="color:{COTTON};font-size:13px;font-weight:700;margin-top:3px;">'
                f'Tiktoken: {r["tk_count"]} byte-piece(s) → <span style="font-size:16px;">{_vis_str(r["tk_recombined"])}</span></div>',
                border_left=COTTON, font="12.5px",
            )


# ==================================================
# FOOTER
# ==================================================

st.markdown(
    f'<div style="text-align:center;padding-top:34px;color:{SOFT_PLUM};'
    f'font-size:12px;font-weight:600;letter-spacing:2px;">✦ COMPARISON SUMMARY · MINITOK × TIKTOKEN ✦</div>',
    unsafe_allow_html=True,
)