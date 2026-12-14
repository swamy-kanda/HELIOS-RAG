import re
import json
import time
import logging
import streamlit as st
import requests

from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

# Suppress harmless Streamlit watcher warnings for transformers vision modules
logging.getLogger("streamlit.watcher.local_sources_watcher").setLevel(logging.ERROR)


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

VECTOR_DB_DIR = PROJECT_DIR / "vector_db"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

LLAMA_CPP_API_URL = "http://127.0.0.1:8081/v1/chat/completions"
OLLAMA_API_URL = "http://127.0.0.1:11434/v1/chat/completions"
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"

# Pre-configured local models (llama.cpp + Ollama)
BASE_MODELS = {
    "Qwen2.5 3B (Ollama • Best Accuracy)": {
        "model": "qwen2.5:3b",
        "url": OLLAMA_API_URL,
        "backend": "Ollama",
        "note": "🎯 Best overall technical accuracy & command precision (1.9 GB)."
    },
    "Llama 3.2 3B (Ollama • Strong Reasoning)": {
        "model": "llama3.2:3b",
        "url": OLLAMA_API_URL,
        "backend": "Ollama",
        "note": "🧠 Strong structured root-cause explanations & diagnostics (2.0 GB)."
    },
    "Qwen3-1.7B (Local Server :8081)": {
        "model": "qwen3",
        "url": LLAMA_CPP_API_URL,
        "backend": "Local :8081",
        "note": "💭 Built-in <think> reasoning trace via local server on port 8081."
    },
    "Qwen2.5 1.5B (Ollama • Ultra Fast)": {
        "model": "qwen2.5:1.5b",
        "url": OLLAMA_API_URL,
        "backend": "Ollama",
        "note": "⚡ Lowest latency for quick command & metric lookups (986 MB)."
    },
    "Granite 3.2 Vision (Ollama)": {
        "model": "granite3.2-vision:latest",
        "url": OLLAMA_API_URL,
        "backend": "Ollama",
        "note": "🏢 IBM Granite 3.2 model via Ollama (2.4 GB)."
    },
}

DEFAULT_MODEL_LABEL = "Qwen2.5 3B (Ollama • Best Accuracy)"

DEFAULT_TOP_K = 4

DEFAULT_TEMPERATURE = 0.15

# L2 distance cutoff for normalized MiniLM embeddings (lower = closer match; > 1.35 = unrelated)
MAX_L2_DISTANCE = 1.35


# ==================================================
# DISCOVER AVAILABLE MODELS (BASE + LIVE OLLAMA)
# ==================================================

@st.cache_data(ttl=60)
def get_available_models():
    models = dict(BASE_MODELS)
    known_ollama_ids = {
        cfg["model"] for cfg in models.values() if cfg["backend"] == "Ollama"
    }

    try:
        resp = requests.get(OLLAMA_TAGS_URL, timeout=2)
        if resp.status_code == 200:
            for item in resp.json().get("models", []):
                name = item.get("name", "")
                if name and name not in known_ollama_ids:
                    models[f"{name} (Ollama)"] = {
                        "model": name,
                        "url": OLLAMA_API_URL,
                        "backend": "Ollama",
                        "note": f"📦 Auto-detected local Ollama model ({name})."
                    }
    except Exception:
        pass

    return models


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="HELIOS AI | Embedded Linux Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# CUSTOM CSS (CYBER EMERALD & ELECTRIC TEAL THEME)
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* Global Font & Deep Carbon Background */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background-color: #070B0E;
    color: #E2E8F0;
}

/* Tighten top padding for clean viewport fit */
.block-container {
    padding-top: 1.8rem;
    padding-bottom: 2rem;
    max-width: 1180px;
}

/* Hide default Streamlit header/footer clutter */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background-color: rgba(7, 11, 14, 0.85);
    backdrop-filter: blur(8px);
}

/* Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: #0C1217;
    border-right: 1px solid #18292B;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
}

/* Custom Slider & Toggle Accents (Emerald & Mint-Teal) */
div[data-baseweb="slider"] div[role="slider"] {
    background-color: #2DD4BF !important;
    border: 2px solid #10B981 !important;
    box-shadow: 0 0 10px rgba(45, 212, 191, 0.6) !important;
}

div[data-baseweb="slider"] > div > div > div:first-child {
    background-color: #10B981 !important;
}

label[data-baseweb="checkbox"] input:checked + div {
    background-color: #10B981 !important;
    border-color: #2DD4BF !important;
}

/* Selectbox Styling */
div[data-baseweb="select"] > div {
    background-color: #10181F !important;
    border-color: #1F3A3A !important;
    color: #E2E8F0 !important;
}

/* Parameter Helper Note Cards */
.param-note {
    background-color: #0F171E;
    border-left: 3px solid #10B981;
    border-radius: 0 6px 6px 0;
    padding: 6px 10px;
    margin-top: -4px;
    margin-bottom: 14px;
    font-size: 0.76rem;
    line-height: 1.35;
    color: #94A3B8;
}

.param-note strong {
    color: #2DD4BF;
    font-weight: 600;
}

/* Top Header Banner */
.helios-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    padding: 0.9rem 1.35rem;
    background: linear-gradient(90deg, #0D151B 0%, #0A1116 100%);
    border: 1px solid #1C3536;
    border-radius: 12px;
    margin-bottom: 1.35rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35);
}

.helios-left {
    display: flex;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
}

.helios-logo-box {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(45, 212, 191, 0.35);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.2rem;
    color: #2DD4BF;
    box-shadow: 0 0 12px rgba(16, 185, 129, 0.2);
}

.helios-title-group {
    display: flex;
    flex-direction: column;
}

.helios-title {
    font-size: 1.35rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    background: linear-gradient(90deg, #2DD4BF, #10B981);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
    line-height: 1.2;
}

.helios-subtitle {
    font-size: 0.82rem;
    color: #94A3B8;
    margin-top: 2px;
}

.helios-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    background-color: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.4);
    border-radius: 999px;
    color: #34D399;
    font-size: 0.74rem;
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
}

.status-dot {
    width: 7px;
    height: 7px;
    background-color: #10B981;
    border-radius: 50%;
    box-shadow: 0 0 8px #10B981;
}

.conn-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    background-color: #10181F;
    border: 1px solid #1E3235;
    border-radius: 8px;
    color: #CBD5E1;
    font-size: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
}

/* Sidebar Section Headers */
.sidebar-section-label {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
    margin: 0.5rem 0 0.65rem 0;
}

/* Sidebar Spec Cards */
.spec-card {
    background-color: #10181F;
    border: 1px solid #1C2E32;
    border-radius: 10px;
    padding: 10px 13px;
    margin-bottom: 9px;
    transition: border-color 0.2s ease;
}

.spec-card:hover {
    border-color: #2DD4BF;
}

.spec-label {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748B;
    margin-bottom: 3px;
}

.spec-value {
    font-size: 0.85rem;
    font-weight: 600;
    color: #E2E8F0;
    font-family: 'JetBrains Mono', monospace;
}

.spec-accent {
    color: #2DD4BF;
}

/* Welcome Card */
.welcome-box {
    background: linear-gradient(145deg, #0E161D, #0A1015);
    border: 1px solid #1C3536;
    border-radius: 14px;
    padding: 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 0 24px rgba(16, 185, 129, 0.06);
}

.welcome-box h3 {
    margin-top: 0;
    color: #2DD4BF;
    font-size: 1.15rem;
}

.topic-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
}

.topic-pill {
    background-color: #111D24;
    color: #A7F3D0;
    border: 1px solid #1F3D3B;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.77rem;
    font-family: 'JetBrains Mono', monospace;
}

/* Chat Messages */
div[data-testid="stChatMessage"] {
    background-color: #0D141A;
    border: 1px solid #1D3B38;
    border-radius: 12px;
    padding: 1.1rem 1.35rem;
    margin-bottom: 0.9rem;
    box-shadow: 0 0 18px rgba(16, 185, 129, 0.06);
}

/* Highlight Assistant Message Card with Emerald Glow */
div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) {
    border: 1px solid rgba(16, 185, 129, 0.45);
    box-shadow: 0 0 22px rgba(16, 185, 129, 0.12);
}

/* Markdown Headings inside Chat */
div[data-testid="stChatMessage"] h3 {
    color: #2DD4BF !important;
    font-size: 0.96rem !important;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    margin-top: 1rem !important;
    margin-bottom: 0.5rem !important;
}

/* Code Blocks inside Chat */
div[data-testid="stChatMessage"] pre {
    background-color: #080D11 !important;
    border: 1px solid #1B3033 !important;
    border-radius: 8px !important;
}

div[data-testid="stChatMessage"] code {
    color: #5EEAD4 !important;
    font-family: 'JetBrains Mono', monospace !important;
}

/* Source Pills */
.source-pill {
    display: inline-block;
    background-color: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(45, 212, 191, 0.35);
    color: #2DD4BF;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.77rem;
    padding: 4px 10px;
    border-radius: 6px;
    margin: 4px 6px 4px 0;
}

/* Quick Prompt & Sidebar Buttons */
div.stButton > button {
    background-color: #101920;
    color: #E2E8F0;
    border: 1px solid #1F3A3A;
    border-radius: 8px;
    padding: 0.5rem 0.75rem;
    font-size: 0.84rem;
    transition: all 0.2s ease;
    text-align: left;
}

div.stButton > button:hover {
    border-color: #2DD4BF;
    background-color: #142429;
    color: #2DD4BF;
    box-shadow: 0 0 12px rgba(45, 212, 191, 0.15);
}

/* Chat Input Box */
div[data-testid="stChatInput"] textarea {
    background-color: #0D141A !important;
    border-color: #1F3A3A !important;
    color: #E2E8F0 !important;
}

div[data-testid="stChatInput"] textarea:focus {
    border-color: #2DD4BF !important;
    box-shadow: 0 0 12px rgba(45, 212, 191, 0.2) !important;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# CALLBACKS
# ==================================================

def reset_parameters():
    st.session_state.selected_model = DEFAULT_MODEL_LABEL
    st.session_state.temperature = DEFAULT_TEMPERATURE
    st.session_state.top_k = DEFAULT_TOP_K
    st.session_state.deep_reasoning = True


# ==================================================
# GREETING DETECTION
# ==================================================

def is_greeting(question):

    question = question.lower().strip()
    question = re.sub(r"[!.,?]+$", "", question).strip()

    greeting_pattern = (
        r"^(hi+|hello+|hey+)"
        r"(\s+(there|bro|buddy|friend|guys|team))?$"
    )

    if re.match(greeting_pattern, question):
        return True

    other_greetings = {
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
        "how are you doing",
        "what's up",
        "whats up"
    }

    return question in other_greetings


# ==================================================
# GREETING RESPONSE
# ==================================================

def get_greeting_response():

    return """Hello! Welcome to **HELIOS Linux Intelligence Assistant**.

I combine your **HELIOS Knowledge Base** with **Multi-Model Local LLM Reasoning** (Ollama & Local Server) to help you troubleshoot:

- **Kernel & Drivers:** Linux kernel debugging, Device Drivers, Device Tree (`DTS`), `DMA-BUF`, and slab allocation
- **System & Resources:** Memory/page-fault analysis, cgroup throttling, OOM protection, and `systemd` services
- **Build & Storage:** Yocto Project recipes/layers, storage/filesystem corruption, inode depletion, and network diagnostics

**How can I help you today?**"""


# ==================================================
# LOAD EMBEDDING MODEL
# ==================================================

@st.cache_resource
def load_embeddings():

    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )


# ==================================================
# LOAD FAISS DATABASE & STATS
# ==================================================

@st.cache_resource
def load_vector_database():

    embeddings = load_embeddings()

    vector_db = FAISS.load_local(
        str(VECTOR_DB_DIR),
        embeddings,
        allow_dangerous_deserialization=True
    )

    return vector_db


def get_kb_stats(vector_db):
    try:
        docstore_dict = getattr(vector_db.docstore, "_dict", {})
        total_chunks = len(docstore_dict)
        unique_files = {
            doc.metadata.get("source", "")
            for doc in docstore_dict.values()
            if doc.metadata.get("source")
        }
        return len(unique_files), total_chunks
    except Exception:
        return 0, 0


# ==================================================
# RETRIEVE DOCUMENT CONTEXT (WITH RELEVANCE FILTERING)
# ==================================================

def retrieve_context(question, vector_db, top_k=DEFAULT_TOP_K):

    results = vector_db.similarity_search_with_score(
        question,
        k=top_k
    )

    context_parts = []
    sources = []

    for document, score in results:

        # Filter out completely unrelated chunks (high L2 distance)
        if score > MAX_L2_DISTANCE:
            continue

        source = document.metadata.get("source", "Unknown")
        page = document.metadata.get("page")

        if page is not None:
            source_info = f"{source}, page {page}"
        else:
            source_info = source

        doc_idx = len(context_parts) + 1
        context_parts.append(
            f"""
[Document {doc_idx}]

Source: {source_info}

Content:
{document.page_content}
"""
        )

        if source_info not in sources:
            sources.append(source_info)

    if not context_parts:
        return "NO_RELEVANT_DOCUMENTS_FOUND", []

    context = "\n\n".join(context_parts)

    return context, sources


# ==================================================
# STREAM ANSWER USING SELECTED MODEL (OLLAMA OR LOCAL)
# ==================================================

def stream_answer(question, context, model_cfg, temperature=DEFAULT_TEMPERATURE, deep_reasoning=True):

    if deep_reasoning:
        system_prompt = """
You are HELIOS, an expert Embedded Linux & Yocto Diagnostic Architect.

DOMAIN SCOPE & OFF-TOPIC RULE (CRITICAL):
- Your scope is strictly Embedded Linux, Linux Kernel debugging, Device Drivers, Device Tree, Yocto/BitBake, systemd, storage/filesystems, networking, and HELIOS/APEX telemetry diagnostics.
- If the user asks an unrelated general-knowledge, political, entertainment, or non-technical question (e.g., politics, celebrities, general trivia), DO NOT output Linux commands or technical sections. Instead, respond politely in 2 short sentences stating that HELIOS only assists with Embedded Linux, Yocto, and target board diagnostics, and ask what technical subsystem they would like to investigate.

CRITICAL REASONING RULE:
- If you emit <think> tags, keep internal reasoning concise (under 150 words) so you can immediately deliver the final answer.

FINAL RESPONSE FORMAT (ONLY FOR TECHNICAL / LINUX / HELIOS QUESTIONS):

### 📄 FROM HELIOS DOCUMENTATION
- Present all relevant facts, metrics, sysfs/procfs paths, and procedures explicitly found in the supplied HELIOS document context.
- If the context says `NO_RELEVANT_DOCUMENTS_FOUND`, clearly state: *"No directly matching document was found in the HELIOS knowledge base for this specific query."*

### 🧠 DEEP TECHNICAL ANALYSIS & EXTENDED DIAGNOSTICS
- Provide deep engineering analysis relevant to the user's technical question:
  1. **Kernel Subsystem Mechanics:** Why the issue occurs internally in the Linux kernel or Yocto build system.
  2. **Practical CLI Diagnostic Commands:** Exact read-only commands (`dmesg`, `/proc`, `/sys`, `slabtop`, `lsof`, `strace`, `systemd-analyze`, `bitbake`, etc.) with what output to look for.
  3. **Root-Cause Checks, Edge Cases & Tuning:** Preventive kernel parameters, sysctl/debugfs tuning, and debugging pitfalls.
"""
    else:
        system_prompt = """
You are HELIOS, an embedded Linux diagnostic assistant.

CRITICAL REASONING RULE:
- Keep any internal <think> reasoning minimal (under 100 words) and output the final answer directly.

STRICT SOURCE-GROUNDING RULES:
1. If the question is unrelated to Embedded Linux, Yocto, or HELIOS diagnostics, or if the context is `NO_RELEVANT_DOCUMENTS_FOUND`, politely state that the HELIOS knowledge base does not cover this topic and ask for an Embedded Linux or Yocto diagnostic question.
2. Answer using ONLY information explicitly available in the supplied HELIOS document context.
3. Do not invent technical details or add external assumptions.
4. Preserve Linux kernel terminology and metric names.
"""

    user_prompt = f"""
HELIOS DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

Check whether the question is within Embedded Linux / Yocto / HELIOS scope first, then respond accordingly.
"""

    payload = {
        "model": model_cfg["model"],
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "temperature": temperature,
        "max_tokens": 3072,
        "stream": True
    }

    with requests.post(
        model_cfg["url"],
        json=payload,
        stream=True,
        timeout=240
    ) as response:

        response.raise_for_status()
        response.encoding = "utf-8"

        for raw_line in response.iter_lines(decode_unicode=True):
            if not raw_line:
                continue

            if raw_line.startswith("data: "):
                data_str = raw_line[len("data: "):].strip()

                if data_str == "[DONE]":
                    break

                try:
                    chunk = json.loads(data_str)
                    delta = chunk["choices"][0].get("delta", {})

                    reasoning_token = delta.get("reasoning_content", "")
                    content_token = delta.get("content", "")

                    if reasoning_token:
                        yield ("think", reasoning_token)
                    if content_token:
                        yield ("content", content_token)

                except (json.JSONDecodeError, KeyError, IndexError):
                    continue


# ==================================================
# DISPLAY SOURCES
# ==================================================

def display_sources(sources):

    if sources:

        with st.expander(f"📚 REFERENCED SOURCES ({len(sources)})", expanded=True):

            pills_html = "".join(
                [f'<span class="source-pill">📄 {source}</span>' for source in sources]
            )

            st.markdown(pills_html, unsafe_allow_html=True)


# ==================================================
# PROCESS QUESTION HELPER (GEMINI-LIKE STREAMING UI)
# ==================================================

def handle_user_query(question, model_cfg, top_k, temperature, deep_reasoning):

    model_id = model_cfg["model"]

    # Display user message
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(question)

    # Save user message
    st.session_state.messages.append(
        {
            "role": "user",
            "content": question
        }
    )

    # Assistant response
    with st.chat_message("assistant", avatar="⚡"):

        try:

            if is_greeting(question):

                full_answer = get_greeting_response()
                sources = []
                thinking_saved = ""

                placeholder = st.empty()
                streamed = ""
                for word in full_answer.split(" "):
                    streamed += word + " "
                    placeholder.markdown(streamed + "▌")
                    time.sleep(0.015)
                placeholder.markdown(full_answer)

            else:

                # Step 1: Retrieve context
                with st.status(
                    f"Searching HELIOS knowledge base (Top-{top_k})...",
                    expanded=False
                ) as status:
                    vector_db = load_vector_database()
                    context, sources = retrieve_context(
                        question,
                        vector_db,
                        top_k=top_k
                    )
                    mode_label = "Hybrid Deep" if deep_reasoning else "Strict RAG"
                    if sources:
                        status.update(
                            label=f"Retrieved {len(sources)} source(s) • Generating with {model_id} ({mode_label})...",
                            state="running"
                        )
                    else:
                        status.update(
                            label=f"No matching HELIOS docs found • Checking scope with {model_id}...",
                            state="running"
                        )

                # Step 2: Stream thinking + answer live
                # Only show Thinking expander upfront for models that emit <think> (like qwen3)
                is_think_model = "qwen3" in model_id.lower()
                thinking_expander = None
                thinking_placeholder = None

                if is_think_model:
                    thinking_expander = st.expander("🧠 Thinking Process", expanded=False)
                    thinking_placeholder = thinking_expander.empty()

                answer_placeholder = st.empty()

                raw_content_buffer = ""
                separate_thinking_buffer = ""
                thinking_saved = ""
                final_answer = ""
                saw_separate_reasoning = False

                for token_type, token in stream_answer(
                    question,
                    context,
                    model_cfg=model_cfg,
                    temperature=temperature,
                    deep_reasoning=deep_reasoning
                ):
                    if token_type == "think":
                        saw_separate_reasoning = True
                        if thinking_expander is None:
                            thinking_expander = st.expander("🧠 Thinking Process", expanded=False)
                            thinking_placeholder = thinking_expander.empty()
                        separate_thinking_buffer += token
                        thinking_saved = separate_thinking_buffer.strip()
                        thinking_placeholder.markdown(thinking_saved + "▌")
                        continue

                    raw_content_buffer += token

                    if saw_separate_reasoning:
                        final_answer = raw_content_buffer.lstrip()
                        answer_placeholder.markdown(final_answer + "▌")
                    elif "</think>" in raw_content_buffer:
                        if thinking_expander is None:
                            thinking_expander = st.expander("🧠 Thinking Process", expanded=False)
                            thinking_placeholder = thinking_expander.empty()
                        think_part, answer_part = raw_content_buffer.split("</think>", 1)
                        thinking_saved = think_part.replace("<think>", "").strip()
                        final_answer = answer_part.lstrip()

                        thinking_placeholder.markdown(thinking_saved)
                        answer_placeholder.markdown(final_answer + "▌")
                    elif is_think_model and (raw_content_buffer.lstrip().startswith("<think>") or "### 📄" not in raw_content_buffer):
                        thinking_saved = raw_content_buffer.replace("<think>", "").strip()
                        if thinking_placeholder:
                            thinking_placeholder.markdown(thinking_saved + "▌")
                        answer_placeholder.markdown("*Evaluating query and HELIOS context...* ▌")
                    else:
                        final_answer = raw_content_buffer.lstrip()
                        answer_placeholder.markdown(final_answer + "▌")

                # Finalize output cleanly without cursors
                if saw_separate_reasoning:
                    final_answer = raw_content_buffer.strip()
                elif "</think>" in raw_content_buffer:
                    think_part, answer_part = raw_content_buffer.split("</think>", 1)
                    thinking_saved = think_part.replace("<think>", "").strip()
                    final_answer = answer_part.strip()
                else:
                    thinking_saved = ""
                    final_answer = raw_content_buffer.replace("<think>", "").strip()

                if thinking_placeholder:
                    if thinking_saved:
                        thinking_placeholder.markdown(thinking_saved)
                    else:
                        thinking_placeholder.markdown("*Direct response (no separate reasoning block emitted).*")

                answer_placeholder.markdown(final_answer)

                if sources:
                    status.update(
                        label=f"Completed • {model_id} • {len(sources)} HELIOS source(s)",
                        state="complete",
                        expanded=False
                    )
                else:
                    status.update(
                        label=f"Completed • {model_id} • Outside HELIOS KB Scope",
                        state="complete",
                        expanded=False
                    )

                display_sources(sources)
                full_answer = final_answer

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": full_answer,
                    "model": model_id,
                    "thinking": thinking_saved,
                    "sources": sources
                }
            )

        except requests.RequestException as error:

            st.error(
                f"LLM server connection failed ({model_cfg['backend']} @ {model_cfg['url']}): {error}"
            )

        except Exception as error:

            st.error(
                f"HELIOS Error: {error}"
            )


# ==================================================
# MAIN APPLICATION
# ==================================================

def main():

    available_models = get_available_models()
    model_labels = list(available_models.keys())

    # ----------------------------------------------
    # INITIALIZE SESSION STATE
    # ----------------------------------------------

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "selected_model" not in st.session_state or st.session_state.selected_model not in available_models:
        st.session_state.selected_model = (
            DEFAULT_MODEL_LABEL if DEFAULT_MODEL_LABEL in available_models else model_labels[0]
        )

    if "temperature" not in st.session_state:
        st.session_state.temperature = DEFAULT_TEMPERATURE

    if "top_k" not in st.session_state:
        st.session_state.top_k = DEFAULT_TOP_K

    if "deep_reasoning" not in st.session_state:
        st.session_state.deep_reasoning = True

    # Load KB stats safely for sidebar display
    try:
        _db = load_vector_database()
        num_files, num_chunks = get_kb_stats(_db)
    except Exception:
        num_files, num_chunks = 0, 0

    # ----------------------------------------------
    # SIDEBAR
    # ----------------------------------------------

    with st.sidebar:

        st.markdown('<div class="sidebar-section-label">🤖 Active LLM Model</div>', unsafe_allow_html=True)

        selected_label = st.selectbox(
            "Select Local LLM",
            options=model_labels,
            key="selected_model",
            label_visibility="collapsed",
            help="Switch between local Ollama models (qwen2.5:3b, llama3.2:3b, qwen2.5:1.5b, granite3.2-vision) or local Qwen3 server."
        )

        active_model_cfg = available_models[selected_label]

        st.markdown(f"""
        <div class="param-note">
            <strong>{active_model_cfg['backend']} • <code>{active_model_cfg['model']}</code></strong><br>
            {active_model_cfg['note']}
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="sidebar-section-label">🎛️ RAG Parameters</div>', unsafe_allow_html=True)

        temperature = st.slider(
            "Temperature (AI Creativity vs. Precision)",
            min_value=0.0,
            max_value=1.0,
            step=0.05,
            key="temperature",
            help="Controls randomness. Keep low (0.0–0.25) for exact kernel commands and deterministic answers."
        )

        if temperature <= 0.25:
            temp_mode = "🎯 Strict & Factual (Recommended for debugging)"
        elif temperature <= 0.60:
            temp_mode = "⚖️ Balanced Technical Explanation"
        else:
            temp_mode = "💡 High Creativity (Broad brainstorming)"

        st.markdown(f"""
        <div class="param-note">
            <strong>Current: {temp_mode}</strong><br>
            0.0–0.2 = exact doc facts &amp; CLI commands &bull; 0.5+ = broader phrasing.
        </div>
        """, unsafe_allow_html=True)

        top_k = st.slider(
            "Top-K Retrieval Chunks (Doc Search Depth)",
            min_value=1,
            max_value=10,
            step=1,
            key="top_k",
            help="How many matching document sections are fetched from FAISS to answer your question."
        )

        if top_k <= 3:
            topk_mode = "⚡ Focused Lookup (Fast, specific topic)"
        elif top_k <= 6:
            topk_mode = "📚 Standard Context (Recommended)"
        else:
            topk_mode = "🔍 Deep Multi-Doc Search (Complex RCA)"

        st.markdown(f"""
        <div class="param-note">
            <strong>Current: {topk_mode}</strong><br>
            Reads the top <strong>{top_k}</strong> matching document sections before answering.
        </div>
        """, unsafe_allow_html=True)

        deep_reasoning = st.toggle(
            "🧠 Deep Reasoning Mode",
            key="deep_reasoning",
            help="ON: Combines HELIOS docs with deep kernel analysis & CLI commands. OFF: Strictly answers only from retrieved docs."
        )

        with st.expander("ℹ️ Quick Tuning Guide for Engineers", expanded=False):
            st.markdown("""
- **Best Accuracy (Recommended):** `qwen2.5:3b` or `llama3.2:3b`, `Temp = 0.15`, `Top-K = 4`
- **Fast Command Lookup:** `qwen2.5:1.5b`, `Temp = 0.10`, `Top-K = 3`
- **Multi-Subsystem RCA:** `qwen2.5:3b`, `Temp = 0.20`, `Top-K = 7–9`
            """)

        st.button(
            "↩️ Reset to Recommended Defaults",
            on_click=reset_parameters,
            use_container_width=True
        )

        st.divider()

        st.markdown('<div class="sidebar-section-label">⚙️ Engine Architecture</div>', unsafe_allow_html=True)

        kb_display = (
            f"{num_files} Documents • {num_chunks} Chunks"
            if num_chunks > 0
            else "FAISS Ready"
        )

        st.markdown(f"""
        <div class="spec-card">
            <div class="spec-label">Language Model ({active_model_cfg['backend']})</div>
            <div class="spec-value">{active_model_cfg['model']} <span class="spec-accent">(T: {temperature:.2f})</span></div>
        </div>
        <div class="spec-card">
            <div class="spec-label">Vector Store</div>
            <div class="spec-value">FAISS <span class="spec-accent">(Top-K: {top_k})</span></div>
        </div>
        <div class="spec-card">
            <div class="spec-label">Embedding Model</div>
            <div class="spec-value">all-MiniLM-L6-v2</div>
        </div>
        <div class="spec-card">
            <div class="spec-label">Knowledge Base</div>
            <div class="spec-value"><span class="spec-accent">{kb_display}</span></div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        st.markdown('<div class="sidebar-section-label">🧭 Session Controls</div>', unsafe_allow_html=True)

        if st.button("🗑️ Clear Conversation", use_container_width=True):

            st.session_state.messages = []
            st.rerun()

    # ----------------------------------------------
    # HEADER
    # ----------------------------------------------

    api_host = active_model_cfg["url"].replace("http://", "").split("/")[0]

    st.markdown(f"""
    <div class="helios-header">
        <div class="helios-left">
            <div class="helios-logo-box">⚡</div>
            <div class="helios-title-group">
                <div class="helios-title">HELIOS AI ASSISTANT</div>
                <div class="helios-subtitle">Embedded Linux &amp; Yocto Intelligence</div>
            </div>
            <div class="status-badge">
                <span class="status-dot"></span>
                LOCAL RAG ACTIVE
            </div>
        </div>
        <div class="helios-right">
            <div class="conn-pill">🤖 {active_model_cfg['model']}</div>
            <div class="conn-pill">📈 {'Hybrid Deep Mode' if deep_reasoning else 'Strict RAG Mode'}</div>
            <div class="conn-pill">🔌 {api_host}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ----------------------------------------------
    # WELCOME CARD & QUICK PROMPTS (EMPTY STATE)
    # ----------------------------------------------

    if not st.session_state.messages:

        st.markdown("""
        <div class="welcome-box">
            <h3>Welcome to HELIOS &amp; Yocto Diagnostic Assistant</h3>
            <p style="color: #94A3B8; font-size: 0.92rem; margin-bottom: 0.5rem;">
                Ask technical questions grounded in your HELIOS documentation and enriched with deep Linux kernel analysis.
            </p>
            <div class="topic-grid">
                <span class="topic-pill">Linux Kernel Debugging</span>
                <span class="topic-pill">DMA-BUF &amp; Slab</span>
                <span class="topic-pill">Cgroup Throttling</span>
                <span class="topic-pill">OOM Protection</span>
                <span class="topic-pill">Device Tree</span>
                <span class="topic-pill">Systemd Services</span>
                <span class="topic-pill">Inode Depletion</span>
                <span class="topic-pill">Yocto Project</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("##### 💡 Quick Diagnostic Prompts")

        col1, col2 = st.columns(2)

        sample_prompts = [
            "Explain how to debug DMA-BUF and kernel slab memory leaks.",
            "How do I diagnose OOM killer events and configure OOM protection?",
            "How do I analyze cgroup CPU throttling metrics?",
            "What steps are used to troubleshoot inode depletion and filesystem corruption?"
        ]

        selected_prompt = None

        with col1:
            if st.button(f"🔍 {sample_prompts[0]}", use_container_width=True):
                selected_prompt = sample_prompts[0]
            if st.button(f"🔍 {sample_prompts[2]}", use_container_width=True):
                selected_prompt = sample_prompts[2]

        with col2:
            if st.button(f"🔍 {sample_prompts[1]}", use_container_width=True):
                selected_prompt = sample_prompts[1]
            if st.button(f"🔍 {sample_prompts[3]}", use_container_width=True):
                selected_prompt = sample_prompts[3]

        if selected_prompt:
            handle_user_query(
                selected_prompt,
                model_cfg=active_model_cfg,
                top_k=top_k,
                temperature=temperature,
                deep_reasoning=deep_reasoning
            )
            st.rerun()

    # ----------------------------------------------
    # DISPLAY CONVERSATION HISTORY
    # ----------------------------------------------

    for message in st.session_state.messages:

        avatar = "🧑‍💻" if message["role"] == "user" else "⚡"

        with st.chat_message(message["role"], avatar=avatar):

            if message["role"] == "assistant" and message.get("model"):
                st.caption(f"Generated with `{message['model']}`")

            if message["role"] == "assistant" and message.get("thinking"):
                with st.expander("🧠 Thinking Process", expanded=False):
                    st.markdown(message["thinking"])

            st.markdown(message["content"])

            if message["role"] == "assistant":
                display_sources(
                    message.get("sources", [])
                )

    # ----------------------------------------------
    # USER INPUT
    # ----------------------------------------------

    question = st.chat_input(
        f"Ask {active_model_cfg['model']} about HELIOS or Yocto..."
    )

    if question:

        handle_user_query(
            question,
            model_cfg=active_model_cfg,
            top_k=top_k,
            temperature=temperature,
            deep_reasoning=deep_reasoning
        )


# ==================================================
# APPLICATION ENTRY
# ==================================================

if __name__ == "__main__":

    main()
