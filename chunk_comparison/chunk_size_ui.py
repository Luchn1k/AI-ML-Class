import html
import io
import re
import streamlit as st
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

st.set_page_config(page_title="Visual Chunk Size, Overlap & Top-K Comparison", layout="wide")
st.title("Visual Comparison: Config 1 vs Config 2 (Chunk Size, Overlap & Top-K)")


# 1. Extract text from uploaded PDF
@st.cache_data
def extract_pdf_text(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text = text + "\n\n" + page_text
    return text.strip()


# Helper: Find exact character overlap between adjacent chunks
def get_overlap_length(prev_chunk: str, curr_chunk: str) -> int:
    max_len = min(len(prev_chunk), len(curr_chunk))
    for length in range(max_len, 0, -1):
        if prev_chunk.endswith(curr_chunk[:length]):
            return length
    return 0


# Helper: Score chunks against the search query to pick Top-K instantly
def retrieve_top_k(chunks: list[str], query: str, top_k: int) -> list[int]:
    if not query.strip():
        return []
    query_words = [w.lower() for w in re.findall(r"\w+", query) if len(w) > 1]
    if not query_words:
        return []
    scored = []
    for idx, chunk in enumerate(chunks):
        chunk_lower = chunk.lower()
        score = sum(chunk_lower.count(w) for w in query_words)
        scored.append((score, idx))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [idx for _, idx in scored[:top_k]]


# Helper: Render a chunk with colored visual highlights for overlap with previous & next chunk
def render_highlighted_chunk(chunks: list[str], idx: int) -> str:
    chunk = chunks[idx]
    prev_overlap = get_overlap_length(chunks[idx - 1], chunk) if idx > 0 else 0
    next_overlap = get_overlap_length(chunk, chunks[idx + 1]) if idx < len(chunks) - 1 else 0

    if prev_overlap + next_overlap > len(chunk):
        next_overlap = max(0, len(chunk) - prev_overlap)

    start_part = html.escape(chunk[:prev_overlap])
    middle_part = html.escape(chunk[prev_overlap : len(chunk) - next_overlap])
    end_part = html.escape(chunk[len(chunk) - next_overlap :]) if next_overlap > 0 else ""

    html_out = '<div style="font-family:monospace; white-space:pre-wrap; background:#1e1e1e; color:#e0e0e0; padding:12px; border-radius:8px; border:1px solid #333; line-height:1.5; margin-bottom:10px;">'
    if start_part:
        html_out += f'<span style="background:#854d0e; color:#fef08a; padding:2px 4px; border-radius:4px;" title="Overlap repeated from previous chunk">{start_part}</span>'
    html_out += middle_part
    if end_part:
        html_out += f'<span style="background:#1e3a8a; color:#bfdbfe; padding:2px 4px; border-radius:4px;" title="Overlap repeated into next chunk">{end_part}</span>'
    html_out += "</div>"
    return html_out


# Helper: Split text and compute stats for a config
def run_config(pdf_text: str, chunk_size: int, chunk_overlap: int, top_k: int, query: str):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split_text(pdf_text)
    top_indices = retrieve_top_k(chunks, query, min(top_k, len(chunks)))
    retrieved_chars = sum(len(chunks[i]) for i in top_indices)
    avg_len = sum(len(c) for c in chunks) // max(len(chunks), 1)
    return {
        "chunks": chunks,
        "total_chunks": len(chunks),
        "avg_len": avg_len,
        "top_indices": top_indices,
        "retrieved_chars": retrieved_chars,
    }


# 2. PDF Uploader & Empty Default Search Query
uploaded_pdf = st.file_uploader("Upload a PDF file to compare chunking configurations", type=["pdf"])

query = st.text_input(
    "Search Query (for Top-K Retrieval Comparison)",
    value="",
    placeholder="Enter a question or keywords to test Top-K retrieval...",
)

st.markdown(
    "**Visual Overlap Legend:** "
    '<span style="background:#854d0e; color:#fef08a; padding:3px 8px; border-radius:4px; font-family:monospace;">Yellow = Overlap from Previous Chunk</span> &nbsp; '
    '<span style="background:#1e3a8a; color:#bfdbfe; padding:3px 8px; border-radius:4px; font-family:monospace;">Blue = Overlap into Next Chunk</span> &nbsp; '
    '<span style="background:#16a34a; color:white; padding:3px 8px; border-radius:4px; font-family:monospace;">Green Box = Selected by Top-K</span>',
    unsafe_allow_html=True,
)
st.divider()

if not uploaded_pdf:
    st.info("Please upload a PDF file above to start comparing Config 1 and Config 2.")
    st.stop()

pdf_text = extract_pdf_text(uploaded_pdf.getvalue())

if not pdf_text:
    st.warning("Could not extract any text from the uploaded PDF.")
    st.stop()

# 3. Side-by-Side Config 1 vs Config 2 Controls
col1, col2 = st.columns(2)

with col1:
    st.subheader("Config 1")
    c1_size = st.slider("chunk_size (Config 1)", min_value=100, max_value=3000, value=300, step=50)
    c1_overlap = st.slider("chunk_overlap (Config 1)", min_value=0, max_value=c1_size - 20, value=0, step=20)
    c1_topk = st.slider("top_k (Config 1)", min_value=1, max_value=10, value=2, step=1)

with col2:
    st.subheader("Config 2")
    c2_size = st.slider("chunk_size (Config 2)", min_value=100, max_value=3000, value=1000, step=50)
    c2_overlap = st.slider("chunk_overlap (Config 2)", min_value=0, max_value=c2_size - 20, value=200, step=20)
    c2_topk = st.slider("top_k (Config 2)", min_value=1, max_value=10, value=2, step=1)

res1 = run_config(pdf_text, c1_size, c1_overlap, c1_topk, query)
res2 = run_config(pdf_text, c2_size, c2_overlap, c2_topk, query)


# 4. Side-by-Side Visual Comparison
def render_config_column(res, top_k, other_res):
    # Metrics row
    m1, m2, m3 = st.columns(3)
    m1.metric(
        "Total PDF Chunks",
        res["total_chunks"],
        delta=res["total_chunks"] - other_res["total_chunks"],
    )
    m2.metric(
        "Avg Chunk Length",
        f"{res['avg_len']} chars",
        delta=f"{res['avg_len'] - other_res['avg_len']} chars",
    )
    m3.metric(
        f"Top-{top_k} Context Size",
        f"{res['retrieved_chars']} chars",
        delta=f"{res['retrieved_chars'] - other_res['retrieved_chars']} chars",
    )

    # Visual Chunk Map showing all chunks and which ones Top-K picked
    st.markdown(f"**Visual Map of All {res['total_chunks']} Chunks (Green = Retrieved by Top-{top_k}):**")
    top_set = set(res["top_indices"])
    pills_html = '<div style="display:flex; flex-wrap:wrap; gap:4px; margin-bottom:16px;">'
    for idx, c in enumerate(res["chunks"]):
        is_top = idx in top_set
        bg = "#16a34a" if is_top else "#374151"
        border = "2px solid #86efac" if is_top else "1px solid #4b5563"
        pills_html += (
            f'<div style="background:{bg}; color:white; border:{border}; border-radius:4px; '
            f'padding:2px 6px; font-size:11px; font-family:monospace;" '
            f'title="Chunk #{idx + 1} ({len(c)} chars)">'
            f'#{idx + 1} ({len(c)}c)</div>'
        )
    pills_html += "</div>"
    st.markdown(pills_html, unsafe_allow_html=True)

    # Inspect Consecutive Chunks to see how chunk_overlap connects boundaries
    with st.expander("Inspect Consecutive Chunks (See Boundary Overlap)", expanded=not bool(query.strip())):
        for idx in range(min(5, len(res["chunks"]))):
            c_text = res["chunks"][idx]
            prev_ov = get_overlap_length(res["chunks"][idx - 1], c_text) if idx > 0 else 0
            next_ov = get_overlap_length(c_text, res["chunks"][idx + 1]) if idx < len(res["chunks"]) - 1 else 0
            st.caption(
                f"**Chunk #{idx + 1}** ({len(c_text)} chars) — "
                f"Yellow overlap from Chunk #{idx}: `{prev_ov}` chars | "
                f"Blue overlap into Chunk #{idx + 2}: `{next_ov}` chars"
            )
            st.markdown(render_highlighted_chunk(res["chunks"], idx), unsafe_allow_html=True)

    # Top-K Retrieved Chunks with Overlap Highlighted
    st.markdown(f"#### Top-{top_k} Retrieved Chunks")
    if not query.strip():
        st.info("Enter a search query above to see the Top-K retrieved chunks.")
    else:
        for rank, chunk_idx in enumerate(res["top_indices"], start=1):
            c_text = res["chunks"][chunk_idx]
            prev_ov = get_overlap_length(res["chunks"][chunk_idx - 1], c_text) if chunk_idx > 0 else 0
            next_ov = get_overlap_length(c_text, res["chunks"][chunk_idx + 1]) if chunk_idx < len(res["chunks"]) - 1 else 0
            st.caption(
                f"**Match #{rank}** -> **Chunk #{chunk_idx + 1}** | "
                f"Length: `{len(c_text)}` chars | "
                f"Overlap from prev: `{prev_ov}` chars | Overlap into next: `{next_ov}` chars"
            )
            st.markdown(render_highlighted_chunk(res["chunks"], chunk_idx), unsafe_allow_html=True)


with col1:
    render_config_column(res1, c1_topk, res2)

with col2:
    render_config_column(res2, c2_topk, res1)

