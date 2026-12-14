import re
import streamlit as st
import requests

from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

VECTOR_DB_DIR = PROJECT_DIR / "vector_db"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

LLM_API_URL = "http://127.0.0.1:8081/v1/chat/completions"

MODEL_NAME = "qwen3"

TOP_K = 3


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
# CUSTOM CSS (PROFESSIONAL DARK THEME)
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* Global Font & Background */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background-color: #0B0F17;
    color: #E2E8F0;
}

/* Hide default Streamlit header/footer clutter */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background-color: rgba(11, 15, 23, 0.85);
    backdrop-filter: blur(8px);
}

/* Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: #0F1522;
    border-right: 1px solid #1E293B;
}

/* Header Banner */
.helios-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 1.25rem;
    background: linear-gradient(90deg, #111827 0%, #0F172A 100%);
    border: 1px solid #1E293B;
    border-radius: 12px;
    margin-bottom: 1.25rem;
}

.helios-title-group {
    display: flex;
    flex-direction: column;
}

.helios-title {
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #38BDF8, #818CF8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}

.helios-subtitle {
    font-size: 0.85rem;
    color: #94A3B8;
    margin-top: 2px;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    background-color: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 999px;
    color: #34D399;
    font-size: 0.78rem;
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
}

.status-dot {
    width: 8px;
    height: 8px;
    background-color: #10B981;
    border-radius: 50%;
    box-shadow: 0 0 8px #10B981;
}

/* Sidebar Spec Cards */
.spec-card {
    background-color: #151D2E;
    border: 1px solid #243047;
    border-radius: 8px;
    padding: 10px 12px;
    margin-bottom: 8px;
}

.spec-label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
    margin-bottom: 2px;
}

.spec-value {
    font-size: 0.88rem;
    font-weight: 600;
    color: #E2E8F0;
    font-family: 'JetBrains Mono', monospace;
}

/* Welcome Card */
.welcome-box {
    background: linear-gradient(145deg, #111827, #0F172A);
    border: 1px solid #1E293B;
    border-radius: 14px;
    padding: 1.5rem;
    margin-bottom: 1.25rem;
}

.welcome-box h3 {
    margin-top: 0;
    color: #F8FAFC;
    font-size: 1.15rem;
}

.topic-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
}

.topic-pill {
    background-color: #1E293B;
    color: #CBD5E1;
    border: 1px solid #334155;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 0.78rem;
    font-family: 'JetBrains Mono', monospace;
}

/* Chat Messages */
div[data-testid="stChatMessage"] {
    background-color: #111827;
    border: 1px solid #1E293B;
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
}

/* Source Pills */
.source-pill {
    display: inline-block;
    background-color: #1E293B;
    border: 1px solid #334155;
    color: #38BDF8;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    padding: 4px 10px;
    border-radius: 6px;
    margin: 4px 6px 4px 0;
}

/* Quick Prompt Buttons */
div.stButton > button {
    background-color: #131B2E;
    color: #E2E8F0;
    border: 1px solid #26334D;
    border-radius: 8px;
    padding: 0.5rem 0.75rem;
    font-size: 0.85rem;
    transition: all 0.2s ease;
    text-align: left;
}

div.stButton > button:hover {
    border-color: #38BDF8;
    background-color: #18233C;
    color: #FFFFFF;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# GREETING DETECTION
# ==================================================

def is_greeting(question):

    question = question.lower().strip()

    # Remove punctuation
    question = re.sub(r"[!.,?]+$", "", question).strip()

    # Common greetings with optional friendly words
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

    return """
Hello! Welcome to **HELIOS Linux Intelligence Assistant**.

I am ready to help you troubleshoot and analyze topics across your HELIOS knowledge base:

- **Kernel & Drivers:** Linux kernel debugging, Device Drivers, Device Tree (`DTS`), `DMA-BUF`, and slab allocation
- **System & Resources:** Memory/page-fault analysis, cgroup throttling, OOM protection, and `systemd` services
- **Build & Storage:** Yocto Project recipes/layers, storage/filesystem corruption, inode depletion, and network diagnostics

**How can I help you today?**
"""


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
# LOAD FAISS DATABASE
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


# ==================================================
# RETRIEVE DOCUMENT CONTEXT
# ==================================================

def retrieve_context(question, vector_db):

    results = vector_db.similarity_search_with_score(
        question,
        k=TOP_K
    )

    context_parts = []
    sources = []

    for index, (document, score) in enumerate(results, start=1):

        source = document.metadata.get(
            "source",
            "Unknown"
        )

        page = document.metadata.get("page")

        if page is not None:
            source_info = f"{source}, page {page}"
        else:
            source_info = source

        context_parts.append(
            f"""
[Document {index}]

Source: {source_info}

Content:
{document.page_content}
"""
        )

        if source_info not in sources:
            sources.append(source_info)

    context = "\n\n".join(context_parts)

    return context, sources


# ==================================================
# GENERATE ANSWER USING QWEN3
# ==================================================

def generate_answer(question, context):

    system_prompt = """
You are HELIOS, an embedded Linux diagnostic assistant.

STRICT SOURCE-GROUNDING RULES:

1. Answer using only information explicitly available
   in the supplied HELIOS document context.

2. Do not invent technical details.

3. Do not assume information that is not present.

4. Preserve Linux kernel terminology and metric names.

5. If the supplied context does not contain enough
   information, clearly say so.

6. Distinguish documented facts from general knowledge.

7. Keep answers technically clear and concise.

8. Explain technical concepts step by step when required.
"""

    user_prompt = f"""
HELIOS DOCUMENT CONTEXT:

{context}

USER QUESTION:

{question}

Answer using the supplied document context.
"""

    payload = {
        "model": MODEL_NAME,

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

        "temperature": 0.1,

        "max_tokens": 700,

        "stream": False
    }

    response = requests.post(
        LLM_API_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()

    result = response.json()

    return result["choices"][0]["message"]["content"]


# ==================================================
# DISPLAY SOURCES
# ==================================================

def display_sources(sources):

    if sources:

        with st.expander(f"📚 Referenced Sources ({len(sources)})"):

            pills_html = "".join(
                [f'<span class="source-pill">📄 {source}</span>' for source in sources]
            )

            st.markdown(pills_html, unsafe_allow_html=True)


# ==================================================
# PROCESS QUESTION HELPER
# ==================================================

def handle_user_query(question):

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

                answer = get_greeting_response()
                sources = []
                st.markdown(answer)

            else:

                with st.spinner(
                    "Querying HELIOS knowledge base & synthesizing answer..."
                ):

                    vector_db = load_vector_database()
                    context, sources = retrieve_context(
                        question,
                        vector_db
                    )
                    answer = generate_answer(
                        question,
                        context
                    )

                st.markdown(answer)
                display_sources(sources)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                }
            )

        except requests.RequestException as error:

            st.error(
                f"Qwen3 server connection failed: {error}"
            )

        except Exception as error:

            st.error(
                f"HELIOS Error: {error}"
            )


# ==================================================
# MAIN APPLICATION
# ==================================================

def main():

    # ----------------------------------------------
    # HEADER
    # ----------------------------------------------

    st.markdown("""
    <div class="helios-header">
        <div class="helios-title-group">
            <div class="helios-title">⚡ HELIOS AI ASSISTANT</div>
            <div class="helios-subtitle">Embedded Linux &amp; Yocto Diagnostic Intelligence</div>
        </div>
        <div class="status-badge">
            <span class="status-dot"></span>
            LOCAL RAG ACTIVE
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ----------------------------------------------
    # SIDEBAR
    # ----------------------------------------------

    with st.sidebar:

        st.markdown("### ⚙️ Engine Architecture")

        st.markdown(f"""
        <div class="spec-card">
            <div class="spec-label">Language Model</div>
            <div class="spec-value">Qwen3-1.7B (Local)</div>
        </div>
        <div class="spec-card">
            <div class="spec-label">Vector Store</div>
            <div class="spec-value">FAISS (Top-K: {TOP_K})</div>
        </div>
        <div class="spec-card">
            <div class="spec-label">Embedding Model</div>
            <div class="spec-value">all-MiniLM-L6-v2</div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        st.markdown("### 🧭 Session Controls")

        if st.button("🗑️ Clear Conversation", use_container_width=True):

            st.session_state.messages = []
            st.rerun()

    # ----------------------------------------------
    # INITIALIZE CHAT HISTORY
    # ----------------------------------------------

    if "messages" not in st.session_state:

        st.session_state.messages = []

    # ----------------------------------------------
    # WELCOME CARD & QUICK PROMPTS (EMPTY STATE)
    # ----------------------------------------------

    if not st.session_state.messages:

        st.markdown("""
        <div class="welcome-box">
            <h3>Welcome to HELIOS &amp; Yocto Diagnostic Assistant</h3>
            <p style="color: #94A3B8; font-size: 0.92rem; margin-bottom: 0.5rem;">
                Ask technical questions grounded directly in your HELIOS embedded Linux documentation.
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
            "How do I diagnose OOM killer events and configure OOM protection?",
            "Explain how to debug DMA-BUF and kernel slab memory leaks.",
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
            handle_user_query(selected_prompt)
            st.rerun()

    # ----------------------------------------------
    # DISPLAY CONVERSATION HISTORY
    # ----------------------------------------------

    for message in st.session_state.messages:

        avatar = "🧑‍💻" if message["role"] == "user" else "⚡"

        with st.chat_message(message["role"], avatar=avatar):

            st.markdown(message["content"])

            if message["role"] == "assistant":

                display_sources(
                    message.get("sources", [])
                )

    # ----------------------------------------------
    # USER INPUT
    # ----------------------------------------------

    question = st.chat_input(
        "Ask a technical question about HELIOS or Yocto..."
    )

    if question:

        handle_user_query(question)


# ==================================================
# APPLICATION ENTRY
# ==================================================

if __name__ == "__main__":

    main()
