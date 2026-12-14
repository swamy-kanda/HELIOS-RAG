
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
    page_title="HELIOS AI Assistant",
    page_icon="🤖",
    layout="wide"
)


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #0E1117;
}

.main-title {
    font-size: 38px;
    font-weight: bold;
    color: #00D4FF;
    text-align: center;
}

.subtitle {
    font-size: 16px;
    color: #AAAAAA;
    text-align: center;
}

.stChatMessage {
    border-radius: 12px;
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
Hello! 👋 Welcome to **HELIOS Linux Intelligence Assistant**.

I am ready to help you with:

- Linux kernel debugging
- Embedded Linux troubleshooting
- Linux Device Driver development
- Device Tree debugging
- Yocto Project
- Memory and CPU analysis
- DMA-BUF and kernel slab
- Storage and filesystem debugging
- Network diagnostics
- Systemd services

You can ask me technical questions related to your HELIOS knowledge base.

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

        with st.expander("📚 Source Documents"):

            for source in sources:

                st.write(f"📄 {source}")


# ==================================================
# MAIN APPLICATION
# ==================================================

def main():

    # ----------------------------------------------
    # HEADER
    # ----------------------------------------------

    st.markdown(
        '<div class="main-title">HELIOS AI ASSISTANT</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Embedded Linux Diagnostic Intelligence'
        '</div>',
        unsafe_allow_html=True
    )

    st.divider()

    # ----------------------------------------------
    # SIDEBAR
    # ----------------------------------------------

    with st.sidebar:

        st.title("⚙️ HELIOS Settings")

        st.success("Local RAG Engine")

        st.info("LLM: Qwen3-1.7B")

        st.info("Vector DB: FAISS")

        st.info("Embedding: MiniLM")

        st.divider()

        if st.button("🗑️ Clear Conversation"):

            st.session_state.messages = []

            st.rerun()

    # ----------------------------------------------
    # INITIALIZE CHAT HISTORY
    # ----------------------------------------------

    if "messages" not in st.session_state:

        st.session_state.messages = []

    # ----------------------------------------------
    # WELCOME MESSAGE
    # ----------------------------------------------

    if not st.session_state.messages:

        with st.chat_message("assistant"):

            st.markdown("""
Hello! 👋

I am **HELIOS & YOCTO AI Assistant**.

I can help you understand your HELIOS embedded Linux documents.

You can ask me about:

- Linux kernel diagnostics
- Memory and page-fault analysis
- Cgroup throttling
- DMA-BUF
- Kernel slab allocation
- Inode depletion
- Systemd services
- OOM protection
- system corruption
- Yocto Project

**How can I help you today?**
""")

    # ----------------------------------------------
    # DISPLAY CONVERSATION HISTORY
    # ----------------------------------------------

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message["role"] == "assistant":

                display_sources(
                    message.get("sources", [])
                )

    # ----------------------------------------------
    # USER INPUT
    # ----------------------------------------------

    question = st.chat_input(
        "Ask your HELIOS question..."
    )

    if question:

        # Display user message
        with st.chat_message("user"):

            st.markdown(question)

        # Save user message
        st.session_state.messages.append(
            {
                "role": "user",
                "content": question
            }
        )

        # ------------------------------------------
        # ASSISTANT RESPONSE
        # ------------------------------------------

        with st.chat_message("assistant"):

            try:

                # ==================================
                # CASE 1: GREETING
                # ==================================

                if is_greeting(question):

                    answer = get_greeting_response()

                    sources = []

                    st.markdown(answer)

                # ==================================
                # CASE 2: TECHNICAL QUESTION
                # ==================================

                else:

                    with st.spinner(
                        "Searching HELIOS documents and generating answer..."
                    ):

                        # Load FAISS database
                        vector_db = load_vector_database()

                        # Retrieve document context
                        context, sources = retrieve_context(
                            question,
                            vector_db
                        )

                        # Generate Qwen3 response
                        answer = generate_answer(
                            question,
                            context
                        )

                    st.markdown(answer)

                    # Display source documents
                    display_sources(sources)

                # ----------------------------------
                # SAVE ASSISTANT RESPONSE
                # ----------------------------------

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    }
                )

            # --------------------------------------
            # ERROR HANDLING
            # --------------------------------------

            except requests.RequestException as error:

                st.error(
                    f"Qwen3 server connection failed: {error}"
                )

            except Exception as error:

                st.error(
                    f"HELIOS Error: {error}"
                )


# ==================================================
# APPLICATION ENTRY
# ==================================================

if __name__ == "__main__":

    main()

