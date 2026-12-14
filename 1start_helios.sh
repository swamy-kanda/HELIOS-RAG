
#!/bin/bash

# ==========================================
# HELIOS RAG - One Click Startup
# Qwen3 LLM + Streamlit RAG Application
# ==========================================

set -u

PROJECT_DIR="$HOME/18_Qween/Qwen3-IQ9075/HELIOS_RAG"
LLAMA_SERVER="$HOME/18_Qween/Qwen3-IQ9075/llama.cpp/build-rag/bin/llama-server"
MODEL="$HOME/18_Qween/Qwen3-IQ9075/models/Qwen3-1.7B-Q4_K_M.gguf"

LLM_PORT=8081
APP_PORT=8501
LLM_PID=""

cd "$PROJECT_DIR" || exit 1

echo "======================================"
echo "       HELIOS RAG STARTUP"
echo "======================================"

# Check required files
if [ ! -x "$LLAMA_SERVER" ]; then
    echo "ERROR: llama-server executable not found!"
    exit 1
fi

if [ ! -f "$MODEL" ]; then
    echo "ERROR: Qwen3 model not found!"
    exit 1
fi

if [ ! -f "$PROJECT_DIR/rag_env/bin/activate" ]; then
    echo "ERROR: Python virtual environment not found!"
    exit 1
fi

# Activate Python environment
echo "[1/4] Activating Python environment..."
source "$PROJECT_DIR/rag_env/bin/activate"

# Check whether Qwen3 server is already running
echo "[2/4] Checking Qwen3 LLM server..."

if curl -fsS "http://127.0.0.1:$LLM_PORT/health" >/dev/null 2>&1; then
    echo "Qwen3 server is already running."
else
    # Check whether port is occupied by another service
    if ss -lnt | grep -q ":$LLM_PORT "; then
        echo "ERROR: Port $LLM_PORT is occupied by another service."
        exit 1
    fi

    echo "Starting Qwen3 LLM server..."

    "$LLAMA_SERVER" \
        -m "$MODEL" \
        --host 127.0.0.1 \
        --port "$LLM_PORT" \
        > "$PROJECT_DIR/llama-server.log" 2>&1 &

    LLM_PID=$!

    # Cleanup on exit
    cleanup() {
        echo ""
        echo "Stopping HELIOS RAG..."

        if [ -n "$LLM_PID" ]; then
            kill "$LLM_PID" 2>/dev/null || true
            wait "$LLM_PID" 2>/dev/null || true
        fi

        echo "HELIOS RAG stopped."
    }

    trap cleanup EXIT INT TERM

    # Wait for LLM readiness
    READY=0

    for i in $(seq 1 90); do
        if curl -fsS "http://127.0.0.1:$LLM_PORT/health" >/dev/null 2>&1; then
            READY=1
            break
        fi

        if ! kill -0 "$LLM_PID" 2>/dev/null; then
            echo "ERROR: Qwen3 server stopped unexpectedly."
            tail -40 "$PROJECT_DIR/llama-server.log"
            exit 1
        fi

        echo "Waiting for Qwen3... ($i/90)"
        sleep 2
    done

    if [ "$READY" -ne 1 ]; then
        echo "ERROR: Qwen3 server startup timed out."
        tail -40 "$PROJECT_DIR/llama-server.log"
        exit 1
    fi
fi

echo "Qwen3 LLM server is READY."

# Check Streamlit port
echo "[3/4] Checking Streamlit port..."

if ss -lnt | grep -q ":$APP_PORT "; then
    echo "ERROR: Port $APP_PORT is already occupied."
    echo "Stop the existing Streamlit application first."
    exit 1
fi

# Start Streamlit
echo "[4/4] Starting HELIOS RAG application..."

echo ""
echo "======================================"
echo "       HELIOS RAG IS READY"
echo "======================================"
echo "Local URL:   http://localhost:$APP_PORT"
echo "Network URL: http://192.168.4.146:$APP_PORT"
echo ""
echo "Colleagues can access using the Network URL."
echo "Press CTRL+C to stop the application."
echo "======================================"

streamlit run "$PROJECT_DIR/src/app.py" \
    --server.address 0.0.0.0 \
    --server.port "$APP_PORT" \
    --server.headless true

