#!/bin/bash
# Private Ollama instance for the Qwen runs, pinned to GPU 2 (2026-12-03). The system Ollama service (port 11434) places
# models on whatever GPU it likes, so the runs use this instance on port 11435 instead. Same binary and same model store
# (read-only) as the system service. Use: OLLAMA_BASE=http://127.0.0.1:11435/v1 python experiments/run_v2.py --plan ...
export CUDA_VISIBLE_DEVICES=GPU-0c0ab026-2a09-0885-26d8-d57ef60cfcf2   # nvidia-smi index 2
export HOME=/srv/data1/liangzhang/Ambient_AI_3/ops/ollama_home
export OLLAMA_HOST=127.0.0.1:${PORT:-11435} OLLAMA_MODELS=/srv/data1/ollama/models OLLAMA_NOPRUNE=1
export OLLAMA_NUM_PARALLEL=${NPAR:-4} OLLAMA_CONTEXT_LENGTH=65536 OLLAMA_KEEP_ALIVE=48h OLLAMA_MAX_LOADED_MODELS=1
exec /usr/local/bin/ollama serve
