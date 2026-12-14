
import subprocess
import sys
from pathlib import Path

# Project paths
RAG_DIR = Path(__file__).resolve().parent
INGEST_SCRIPT = RAG_DIR / "src/ingest_documents.py"

def update_database():

    print("\n===================================")
    print("    HELIOS VECTOR DATABASE UPDATE")
    print("===================================")

    print("\nStarting document ingestion...")

    if not INGEST_SCRIPT.exists():
        print("ERROR: ingest_documents.py not found!")
        sys.exit(1)

    # Execute ingestion script
    result = subprocess.run(
        [sys.executable, str(INGEST_SCRIPT)],
        cwd=str(RAG_DIR)
    )

    if result.returncode == 0:

        print("\n===================================")
        print(" FAISS VECTOR DATABASE UPDATED!")
        print("===================================")

    else:

        print("\nERROR: Vector database update failed!")
        sys.exit(result.returncode)


if __name__ == "__main__":
    update_database()

