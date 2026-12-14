# HELIOS-RAG — Embedded Linux & Yocto Diagnostic Assistant

**HELIOS-RAG** is a local, offline-capable Retrieval-Augmented Generation (RAG) diagnostic assistant built for Embedded Linux, BSP, Kernel, and Yocto Project engineers. It indexes internal technical documentation, hardware bring-up logs, systemd references, and SoC manuals (including Qualcomm IQ-9075 / QCS9075 workflows) into a local vector store and pairs them with local Ollama LLMs through an interactive Streamlit dashboard.

---

## Key Features

* **100% Local & Air-Gapped Inference:** Powered by local Ollama models (`qwen2.5:3b`, `qwen2.5:1.5b`, `llama3.2:3b`, and `granite3.2-vision:latest`) with zero external cloud dependencies.
* **Domain-Tuned Technical Knowledge Base:** Indexes 59 curated Embedded Linux, Yocto/BitBake, Linux kernel, systemd, and hardware bring-up documents across 575 searchable semantic chunks.
* **Fast Vector Retrieval:** Uses `sentence-transformers/all-MiniLM-L6-v2` embeddings with a local **FAISS** vector index for sub-second context lookup.
* **Interactive Engineering UI:** Custom Streamlit interface featuring:
  * Dynamic **Ollama Model Selector** to switch between lightweight (`1.5B`), balanced (`3B`), and vision-capable models on the fly.
  * Real-time **Temperature** and **Top-K Retrieval** tuning sliders with built-in engineering guidance.
  * Source-grounded diagnostic responses with document citations.
* **Automated Vector DB Rebuild:** Includes a standalone ingestion pipeline (`src/ingest_documents.py` and `update_vector_db.py`) to re-index new logs, BSP notes, or documentation updates.

---

## Architecture Overview

```text
┌──────────────────────┐     ┌───────────────────────────┐     ┌───────────────────────┐
│  Technical Docs /    │────▶│  src/ingest_documents.py  │────▶│   Local FAISS Index   │
│  Yocto & BSP Logs    │     │  (all-MiniLM-L6-v2,       │     │   (575 Chunks /       │
│  (59 Source Files)   │     │   1000/150 Chunking)      │     │    59 Documents)      │
└──────────────────────┘     └───────────────────────────┘     └───────────┬───────────┘
                                                                           │
┌──────────────────────┐     ┌───────────────────────────┐                 │ Top-K Context
│   Engineer Query     │────▶│   Streamlit Diagnostic UI │◀────────────────┘
│   (Web Dashboard)    │     │   (src/app.py)            │
└──────────────────────┘     └─────────────┬─────────────┘
                                           │ Prompt + Retrieved Context
                                           ▼
                             ┌───────────────────────────┐
                             │   Local Ollama Runtime    │
                             │   • qwen2.5:3b            │
                             │   • qwen2.5:1.5b          │
                             │   • llama3.2:3b           │
                             │   • granite3.2-vision     │
                             └───────────────────────────┘


Repository Structure

HELIOS-RAG/
├── 1start_helios.sh          # Startup launcher script for the Streamlit dashboard
├── update_vector_db.py       # Utility script to rebuild/update the FAISS vector database
├── src/
│   ├── app.py                # Main Streamlit UI and Ollama RAG query pipeline
│   └── ingest_documents.py   # Document loader, text splitter, and FAISS index builder
├── .gitignore                # Ignores virtual environments, build artifacts, and caches
└── README.md                 # Project documentation



Prerequisites
OS: Ubuntu Linux (20.04 / 22.04 / 24.04) or Windows 11 with WSL2 (Ubuntu).

Python: Python 3.10+ (Conda/Miniconda environment recommended, e.g., rag_env).

Ollama: Installed and running locally (http://localhost:11434).



Installation & Setup

1. Clone the Repository

git clone [https://github.com/swamy-kanda/HELIOS-RAG.git](https://github.com/swamy-kanda/HELIOS-RAG.git)
cd HELIOS-RAG

2. Create and Activate Python Environment

python3 -m venv rag_env

source rag_env/bin/activate

pip install streamlit langchain langchain-community langchain-huggingface sentence-transformers faiss-cpu ollama pypdf


3. Install Ollama & Pull Supported Models
If Ollama is not installed yet:


curl -fsSL [https://ollama.com/install.sh](https://ollama.com/install.sh) | sh

Pull the models configured in the UI selector:

ollama pull qwen2.5:3b
ollama pull qwen2.5:1.5b
ollama pull llama3.2:3b
ollama pull granite3.2-vision:latest


How to Run the Project



Step 1: Build or Update the Vector Database
If you are setting up the project for the first time or have added new technical documents to your knowledge base directory, generate the FAISS index:

python update_vector_db.py
# Or run the ingestion module directly:
python src/ingest_documents.py


Step 2: Launch the HELIOS-RAG Dashboard
Make the startup script executable (first time only) and run it:


chmod +x 1start_helios.sh
./1start_helios.sh

Parameter Tuning Guide (UI Controls)
Model Selection:

qwen2.5:3b (Recommended) — Best balance of technical reasoning and speed for Yocto/kernel troubleshooting.

qwen2.5:1.5b — Ultra-fast responses on CPU-only or memory-constrained workstations.

llama3.2:3b — Strong general instruction following and log summarization.

granite3.2-vision:latest — Use when analyzing hardware diagrams, schematics, or UI screenshots.

Temperature (0.0 – 1.0): Keep low (0.1 – 0.2) for deterministic root-cause diagnostics, BitBake syntax fixes, and exact kernel configs.

Top-K Chunks (1 – 10): Controls how many retrieved documentation chunks are injected into the prompt (3 – 5 is ideal for focused error logs; 6 – 8 for cross-subsystem BSP issues).

Author
Swamy 

Embedded Linux & Edge AI Software Engineer

GitHub: @swamy-kanda






