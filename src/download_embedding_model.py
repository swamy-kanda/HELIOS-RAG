from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("Downloading HELIOS embedding model...")

model = SentenceTransformer(
    MODEL_NAME,
    device="cpu"
)

print("\nEmbedding model loaded successfully!")

print("Model:", MODEL_NAME)
print("Embedding dimension:", model.get_sentence_embedding_dimension())

test_text = [
    "Qualcomm IQ-9075 embedded Linux platform",
    "Linux kernel device driver initialization"
]

embeddings = model.encode(test_text)

print("Embedding shape:", embeddings.shape)

print("\nEmbedding model test completed!")
