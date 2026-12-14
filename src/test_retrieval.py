from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
VECTOR_DB_DIR = PROJECT_DIR / "vector_db"

# Embedding model
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


print("Loading embedding model...")

embeddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)


print("\nLoading HELIOS FAISS database...")

vector_db = FAISS.load_local(
    str(VECTOR_DB_DIR),
    embeddings,
    allow_dangerous_deserialization=True
)


# Test question
query = "What causes high page fault thrashing in Linux?"

print("\nQuery:", query)
print("\nSearching HELIOS documents...\n")


results = vector_db.similarity_search_with_score(
    query,
    k=3
)


for index, (document, score) in enumerate(results, start=1):

    print("=" * 70)

    print(f"RESULT {index}")
    print("Source:", document.metadata.get("source"))
    print("Page:", document.metadata.get("page", "Not available"))
    print("Similarity distance:", score)

    print("\nRetrieved content:\n")
    print(document.page_content)

    print()


print("=" * 70)
print("RETRIEVAL TEST COMPLETED")
