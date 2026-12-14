from pathlib import Path
import requests

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

VECTOR_DB_DIR = PROJECT_DIR / "vector_db"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

LLM_API_URL = "http://127.0.0.1:8081/v1/chat/completions"

MODEL_NAME = "qwen3"

TOP_K = 3


# --------------------------------------------------
# Load embedding model
# --------------------------------------------------

print("\nLoading HELIOS embedding model...")

embeddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)


# --------------------------------------------------
# Load FAISS database
# --------------------------------------------------

print("Loading HELIOS knowledge base...")

vector_db = FAISS.load_local(
    str(VECTOR_DB_DIR),
    embeddings,
    allow_dangerous_deserialization=True
)

print("HELIOS knowledge base loaded successfully!")


# --------------------------------------------------
# Retrieve relevant documents
# --------------------------------------------------

def retrieve_context(question):

    results = vector_db.similarity_search_with_score(
        question,
        k=TOP_K
    )

    context_parts = []
    sources = []

    for index, (document, score) in enumerate(results, start=1):

        source = document.metadata.get("source", "Unknown")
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


# --------------------------------------------------
# Generate answer using local Qwen3
# --------------------------------------------------

def generate_answer(question, context):

    system_prompt = """
You are HELIOS, an embedded Linux diagnostic assistant.

Answer user questions using only the supplied HELIOS document context.

Rules:
1. Use the supplied documents as your primary source.
2. Do not invent technical details.
3. Do not assume information that is not present in the context.
4. If the context does not contain the answer, clearly say:
   "The provided HELIOS documents do not contain enough information
   to answer this question."
5. Explain technical concepts clearly.
6. Preserve Linux kernel terminology, metric names and platform names.
7. Distinguish documented facts from your own general knowledge.
"""

    user_prompt = f"""
HELIOS DOCUMENT CONTEXT:

{context}

USER QUESTION:

{question}

Provide a clear answer based on the supplied context.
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


# --------------------------------------------------
# Chat interface
# --------------------------------------------------

def main():

    print("\n========================================")
    print("       HELIOS LOCAL RAG CHATBOT")
    print("========================================")

    print("\nAsk questions about your HELIOS documents.")
    print("Type 'exit' to stop.\n")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit"]:
            print("\nHELIOS chatbot stopped.")
            break

        if not question:
            continue

        try:

            print("\nSearching HELIOS knowledge base...")

            context, sources = retrieve_context(question)

            print("Generating answer using local Qwen3...\n")

            answer = generate_answer(question, context)

            print("\nHELIOS:")
            print(answer)

            print("\nSources:")

            for source in sources:
                print(f"- {source}")

            print("\n" + "-" * 60)

        except requests.RequestException as error:

            print("\nLLM API error:", error)

        except Exception as error:

            print("\nError:", error)


if __name__ == "__main__":
    main()
