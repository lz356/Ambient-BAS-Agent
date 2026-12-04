#!/bin/bash
# GLM scheduling, 8 server slots:
#  (a) when the capped v1 seed-1 LLM runs are gone: ablations with 2 workers (6 after core finishes is not needed);
#  (b) when the core plan (pid 2479788) is done: seeds 3-4 of the core comparison with 6 workers.
cd /srv/data1/liangzhang/Ambient_AI_3
export OMP_NUM_THREADS=1
(
  while pgrep -f "Ambient_AI_3_v1frozen/experiments/run.py .*--config (reactive|polling|ambient) " >/dev/null; do sleep 60; done
  echo "v1 GLM runs done $(date)"
  .venv/bin/python experiments/run_v2.py --plan ablation --glm 2 --ollama 0 --cpu 0 >> logs/v2_ablation.log 2>&1
  echo "ablation done $(date)"
) &
while kill -0 2479788 2>/dev/null; do sleep 60; done
echo "core done $(date)"
.venv/bin/python experiments/run_v2.py --plan core45 --glm 6 --ollama 0 --cpu 0 >> logs/v2_core45.log 2>&1
echo "core45 done $(date)"
wait
