
import os
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from pptx import Presentation

from langchain_core.documents import Document as LCDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

DOCUMENT_DIR = PROJECT_DIR / "documents" / "Helios_documents"
VECTOR_DB_DIR = PROJECT_DIR / "vector_db"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


# ==================================================
# SUPPORTED FILE EXTENSIONS
# ==================================================

SUPPORTED_EXTENSIONS = {

    # Documents
    ".pdf",
    ".docx",
    ".pptx",

    # Text and documentation
    ".md",
    ".markdown",
    ".txt",
    ".rst",
    ".csv",
    ".tsv",

    # Data formats
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".conf",
    ".cfg",
    ".properties",

    # Programming languages
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cc",
    ".hh",
    ".py",
    ".sh",
    ".bash",
    ".java",
    ".js",
    ".ts",
    ".go",
    ".rs",
    ".sql",
    ".html",
    ".htm",
    ".css",

    # Embedded Linux and Yocto
    ".bb",
    ".bbappend",
    ".bbclass",
    ".inc",
    ".dts",
    ".dtsi",
    ".config",
    ".mk",
    ".service",
    ".timer",
    ".conf",

    # Kernel and debugging
    ".log",
    ".patch",
    ".diff",
    ".map",
    ".sym",
    ".defconfig",
    ".def",
    ".rules",
    ".list",
    ".desktop",
    ".udev",
    ".mod",

    # Build and project files
    ".cmake",
    ".gradle",
    ".gradle.kts",
    ".xml",
    ".lock",
}

SPECIAL_FILENAMES = {
    "Makefile",
    "Kconfig",
    "Dockerfile",
    "Containerfile",
    "README",
    "LICENSE",
    "COPYING",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
}


# ==================================================
# COMMON DOCUMENT CREATOR
# ==================================================

def create_document(text, file_path, file_type, **extra_metadata):

    if not text or not text.strip():
        return None

    metadata = {
        "source": str(file_path.relative_to(DOCUMENT_DIR)),
        "file_type": file_type
    }

    metadata.update(extra_metadata)

    return LCDocument(
        page_content=text,
        metadata=metadata
    )


# ==================================================
# EXTRACT PDF TEXT
# ==================================================

def load_pdf(file_path):

    documents = []

    reader = PdfReader(str(file_path))

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""

        document = create_document(
            text,
            file_path,
            "pdf",
            page=page_number
        )

        if document:
            documents.append(document)

    return documents


# ==================================================
# EXTRACT DOCX TEXT
# ==================================================

def load_docx(file_path):

    doc = Document(str(file_path))

    content = []

    # Extract paragraphs
    for paragraph in doc.paragraphs:

        text = paragraph.text.strip()

        if text:
            content.append(text)

    # Extract tables
    for table in doc.tables:

        for row in table.rows:

            row_text = " | ".join(
                cell.text.strip()
                for cell in row.cells
            )

            if row_text.strip():
                content.append(row_text)

    text = "\n".join(content)

    document = create_document(
        text,
        file_path,
        "docx"
    )

    return [document] if document else []


# ==================================================
# EXTRACT PPTX TEXT
# ==================================================

def load_pptx(file_path):

    documents = []

    presentation = Presentation(str(file_path))

    for slide_number, slide in enumerate(
        presentation.slides, start=1
    ):

        slide_content = []

        for shape in slide.shapes:

            # Normal text
            if shape.has_text_frame:

                text = shape.text.strip()

                if text:
                    slide_content.append(text)

            # Tables
            if shape.has_table:

                for row in shape.table.rows:

                    row_text = " | ".join(
                        cell.text.strip()
                        for cell in row.cells
                    )

                    if row_text.strip():
                        slide_content.append(row_text)

        slide_text = "\n".join(slide_content)

        document = create_document(
            slide_text,
            file_path,
            "pptx",
            slide=slide_number
        )

        if document:
            documents.append(document)

    return documents


# ==================================================
# EXTRACT MARKDOWN, TXT, CSV, JSON, CODE AND CONFIG
# ==================================================

def load_text_file(file_path):

    try:

        text = None

        # Try common text encodings
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):

            try:

                text = file_path.read_text(
                    encoding=encoding
                )

                break

            except UnicodeDecodeError:
                continue

        if text is None:
            print("  Unable to decode text file")
            return []

        # Detect binary content
        if "\x00" in text:
            print("  Skipping binary-like file")
            return []

        if not text.strip():
            print("  Empty file - skipped")
            return []

        document = create_document(
            text,
            file_path,
            file_path.suffix.lower().lstrip(".") or "text"
        )

        return [document] if document else []

    except Exception as error:

        print(f"  Text extraction error: {error}")
        return []


# ==================================================
# DISCOVER ALL SUPPORTED FILES
# ==================================================

def discover_documents():

    files = []

    for file_path in DOCUMENT_DIR.rglob("*"):

        if not file_path.is_file():
            continue

        # Ignore hidden files and common generated folders
        if any(
            part.startswith(".")
            or part in {
                "__pycache__",
                "node_modules",
                "venv",
                "rag_env",
                ".git"
            }
            for part in file_path.relative_to(DOCUMENT_DIR).parts
        ):
            continue

        if (
            file_path.suffix.lower() in SUPPORTED_EXTENSIONS
            or file_path.name in SPECIAL_FILENAMES
        ):
            files.append(file_path)

    return sorted(files)


# ==================================================
# LOAD ALL DOCUMENTS
# ==================================================

def load_documents():

    all_documents = []

    files = discover_documents()

    print("\n====================================")
    print(" HELIOS DOCUMENT DISCOVERY")
    print("====================================")

    print(f"Document directory: {DOCUMENT_DIR}")
    print(f"Found {len(files)} supported files.")

    extension_counts = {}

    for file_path in files:

        extension = file_path.suffix.lower() or "no_extension"

        extension_counts[extension] = (
            extension_counts.get(extension, 0) + 1
        )

    print("\nFiles by extension:")

    for extension, count in sorted(extension_counts.items()):
        print(f"  {extension}: {count}")

    # Process files
    for file_path in files:

        print(f"\nProcessing: {file_path.name}")

        try:

            extension = file_path.suffix.lower()

            if extension == ".pdf":

                extracted = load_pdf(file_path)

            elif extension == ".docx":

                extracted = load_docx(file_path)

            elif extension == ".pptx":

                extracted = load_pptx(file_path)

            else:

                extracted = load_text_file(file_path)

            all_documents.extend(extracted)

            print(
                f"  Extracted sections/pages/slides: "
                f"{len(extracted)}"
            )

        except Exception as error:

            print(f"  ERROR: {error}")

    print("\n====================================")
    print(" DOCUMENT EXTRACTION SUMMARY")
    print("====================================")

    print(f"Files discovered: {len(files)}")
    print(f"Documents extracted: {len(all_documents)}")

    return all_documents


# ==================================================
# SPLIT DOCUMENTS INTO CHUNKS
# ==================================================

def split_documents(documents):

    print("\nSplitting documents into chunks...")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=[
            "\n## ",
            "\n### ",
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ]
    )

    chunks = splitter.split_documents(documents)

    for chunk in chunks:
        src = chunk.metadata.get("source", "")
        chunk.page_content = f"Source: {src}\n{chunk.page_content}"

    print(f"\nTotal extracted documents: {len(documents)}")
    print(f"Total text chunks created: {len(chunks)}")

    return chunks

# ==================================================
# CREATE FAISS VECTOR DATABASE
# ==================================================


# ==================================================
# CREATE FAISS VECTOR DATABASE
# ==================================================

def create_vector_database(chunks):

    if not chunks:
        raise SystemExit("ERROR: No chunks available for FAISS.")

    print("\nLoading embedding model...")

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )

    print("\nCreating FAISS vector database...")

    vector_db = FAISS.from_documents(
        documents=chunks,
        embedding=embeddings
    )

    VECTOR_DB_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    vector_db.save_local(str(VECTOR_DB_DIR))

    # Calculate statistics
    indexed_files = set(
        doc.metadata.get("source", "")
        for doc in chunks
    )

    total_files = len(indexed_files)
    total_chunks = len(chunks)

    print("\n====================================")
    print(" FAISS DATABASE SAVED SUCCESSFULLY")
    print("====================================")

    print(f"Database location: {VECTOR_DB_DIR}")
    print(f"Total indexed chunks: {total_chunks}")
    print(f"Total indexed files: {total_files}")


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":

    print("\n====================================")
    print(" HELIOS RAG DOCUMENT INGESTION")
    print("====================================")

    if not DOCUMENT_DIR.exists():

        raise SystemExit(
            f"Document directory not found: {DOCUMENT_DIR}"
        )

    documents = load_documents()

    if not documents:

        raise SystemExit(
            "No text extracted. Check document directory and file formats."
        )

    chunks = split_documents(documents)

    if not chunks:

        raise SystemExit(
            "No chunks were generated."
        )

    create_vector_database(chunks)

    print("\n====================================")
    print(" INGESTION COMPLETED SUCCESSFULLY")
    print("====================================")

