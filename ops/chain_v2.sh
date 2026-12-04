#!/bin/bash
# After the core plan finishes: ablations, then seeds 3-4 of the core comparison.
cd /srv/data1/liangzhang/Ambient_AI_3
export OMP_NUM_THREADS=1
while kill -0 2479788 2>/dev/null; do sleep 60; done
echo "core done $(date)"
.venv/bin/python experiments/run_v2.py --plan ablation --glm 6 --ollama 0 --cpu 0 >> logs/v2_ablation.log 2>&1
echo "ablation done $(date)"
.venv/bin/python experiments/run_v2.py --plan core45 --glm 6 --ollama 0 --cpu 0 >> logs/v2_core45.log 2>&1
echo "core45 done $(date)"
