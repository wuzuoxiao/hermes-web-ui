"""测试 worker 是否有 403 错误"""
import json, os, re, subprocess, time

env_path = os.path.expanduser("~/.hermes/.env")
with open(env_path) as f:
    c = f.read()
m = re.search(r'DEEPSEEK_API_KEY=[\"\']?([^\"\'\n]+)', c)
api_key = m.group(1) if m else ""

hermes_py = r"C:\Users\91010\AppData\Local\hermes\hermes-agent\.venv\Scripts\python.exe"
worker_py = r"E:\hermes-web-ui\agent_worker.py"

proc = subprocess.Popen(
    [hermes_py, worker_py],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    env={**os.environ, "HERMES_API_KEY": api_key, "HERMES_MODEL": "deepseek-chat",
         "HERMES_PROVIDER": "deepseek"},
    text=True, bufsize=1,
)

ready = proc.stdout.readline()
print("READY:", ready.strip()[:60])

# 带 capability 的消息
proc.stdin.write(json.dumps({"id": "1", "message": "请分析以下内容", "capability": "0"}) + "\n")
proc.stdin.flush()

t0 = time.time()
line = proc.stdout.readline()
t1 = time.time()
print(f"TIME: {t1-t0:.1f}s")

resp = json.loads(line)
err = resp.get("error")
resp_text = resp.get("response", "")
print(f"ERROR: {err}")
print(f"RESP({len(resp_text)}chars): {resp_text[:200]}")
print(f"STDERR: {proc.stderr.read()[:500]}")

proc.terminate()
proc.wait()
