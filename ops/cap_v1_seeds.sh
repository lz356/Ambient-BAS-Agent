#!/bin/bash
# Stop the v1 seed launcher (pid 1915512) once it starts seed-2 LLM jobs, so GLM capacity goes to the v2 matrix.
# Finished/running seed-1 runs are kept (v1 trigger comparison: seeds 0-1).
L=/srv/data1/liangzhang/Ambient_AI_3_v1frozen/logs/seeds
until ls $L/seed2__*__reactive.log >/dev/null 2>&1; do sleep 30; done
kill 1915512
sleep 2
for p in $(pgrep -f "run.py --scenario .* --config (reactive|polling|ambient) .*seeds/seed2"); do kill $p; done
echo "capped at $(date)"
