The GLM llama-server was restarted with 8 parallel slots (-np 8) for the seed runs (2026-11-10).
To restore the original 2-slot server:
  pkill -f "serve_np8.sh"; pkill -f "llama-server.*--port 8002"
  nohup bash /srv/data1/liangzhang/Ambient_AI_3/ops/serve_original.sh > ~/glm_serve.log 2>&1 &

2026-12-03: only GPU 2 is available. GLM-5.3-Flash (147 GB) needs two or three H100s, so no GLM run is possible on GPU 2
alone (a GPU 2 + CPU split, ops/serve_gpu2.sh, was tried and is far too slow while the CPUs are busy).
The Qwen runs use two private Ollama instances pinned to GPU 2 (27 GB each), not the system Ollama service:
  PORT=11435 setsid nohup bash ops/serve_ollama_gpu2.sh > ops/ollama_gpu2.log 2>&1 &
  PORT=11436 setsid nohup bash ops/serve_ollama_gpu2.sh > ops/ollama_gpu2_b.log 2>&1 &
  python experiments/run_v2.py --plan qwen qwen12_open qwen12_closed --ollama-bases http://127.0.0.1:11435/v1,http://127.0.0.1:11436/v1
To free GPU 2 when the queue is done:  pkill -u $USER -f "ollama serve"   (check with: pgrep -u $USER -af "ollama serve")
Remaining GLM runs (need the multi-GPU server, ops/serve_np8.sh):  python experiments/run_v2.py --plan ablation core45 --glm 6

- 2026-12-04: the Qwen queue finished (27/27 `cas_ambient_qwen` runs, seeds 0-2); the two private Ollama servers were stopped and GPU 2 is free again.
