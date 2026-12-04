#!/bin/bash
# GLM-5.3-Flash on GPU 2 only (2026-12-03). The 147 GB model does not fit on one 80 GB H100, so the expert (MoE) weights of
# the first NCMOE layers stay in CPU RAM; all other weights, attention and the KV cache are on GPU 2. Same GGUF, sampler and
# per-slot context (65,536 tokens) as ops/serve_np8.sh, so outputs are drawn from the same model.
#   NCMOE=28 NP=6 bash ops/serve_gpu2.sh
export CUDA_VISIBLE_DEVICES=GPU-0c0ab026-2a09-0885-26d8-d57ef60cfcf2   # nvidia-smi index 2
NCMOE=${NCMOE:-28}; NP=${NP:-6}; T=${T:-32}; TB=${TB:-$T}; NUMA=${NUMA:-distribute}
M=/srv/data1/liangzhang/models/GLM-5.3-Flash-GGUF
while true; do t0=$(date +%s)
  /srv/data1/liangzhang/tools/llama.cpp/build/bin/llama-server -m $M/UD-IQ4_XS/GLM-5.3-Flash-UD-IQ4_XS-00001-of-00005.gguf \
    --mmproj $M/mmproj-F16.gguf --alias glm-5.3-flash -ngl 999 --n-cpu-moe $NCMOE -c $((65536*NP)) -np $NP -fa on --jinja \
    -b 4096 -ub 2048 -t $T -tb $TB --numa $NUMA -ctk f16 -ctv f16 --temp 1.0 --top-p 0.95 --host 127.0.0.1 --port ${PORT:-8002}
  rc=$?; echo "[serve.sh] server exited rc=$rc at $(date)"
  [ $(( $(date +%s) - t0 )) -lt 120 ] && exit $rc
  echo '[serve.sh] restarting in 10 s'; sleep 10
done
