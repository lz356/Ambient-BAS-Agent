"""Throughput check of an OpenAI-compatible endpoint: N concurrent requests, ~3k-token fresh prompts, 150 new tokens.
python ops/bench_llm.py [n_parallel] [base] [model]"""
import json, random, sys, threading, time
import httpx
n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
base = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8002/v1"
model = sys.argv[3] if len(sys.argv) > 3 else "glm-5.3-flash"
extra = {"chat_template_kwargs": {"reasoning_effort": "low"}} if "glm" in model else {"reasoning_effort": "none"}
words = "zone supply air temperature damper valve reheat chiller boiler schedule occupancy fault alarm trend setpoint fan".split()
res = []
def one(i):
    rnd = random.Random(time.time() + i)
    txt = " ".join(f"{rnd.choice(words)} {rnd.randint(0, 9999)}" for _ in range(700))
    body = {"model": model, "temperature": 0.2, "max_tokens": 150, **extra, "messages": [
        {"role": "user", "content": f"Log:\n{txt}\n\nWrite a 100-word summary of what a building operator should check first."}]}
    t0 = time.time()
    d = httpx.post(f"{base}/chat/completions", json=body, timeout=1800).json()
    res.append((time.time() - t0, d.get("usage", {}), d.get("timings", {})))
th = [threading.Thread(target=one, args=(i,)) for i in range(n)]
t0 = time.time(); [t.start() for t in th]; [t.join() for t in th]; wall = time.time() - t0
pt = sum(r[1].get("prompt_tokens", 0) for r in res); ct = sum(r[1].get("completion_tokens", 0) for r in res)
print(f"n={n} wall={wall:.1f}s prompt_tok={pt} completion_tok={ct} aggregate={(pt+ct)/wall:.0f} tok/s")
for w, u, t in res:
    print(f"  {w:.1f}s  prompt {t.get('prompt_per_second', 0):.0f} tok/s  gen {t.get('predicted_per_second', 0):.1f} tok/s")
