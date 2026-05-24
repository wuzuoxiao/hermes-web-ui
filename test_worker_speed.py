"""测试持久 worker 的连续调用性能。"""
import json, os, re, subprocess, time, sys

# 读 API key
env_path = os.path.expanduser("~/.hermes/.env")
with open(env_path) as f:
    content = f.read()
m = re.search(r'DEEPSEEK_API_KEY=[\"\']?([^\"\'\n]+)', content)
api_key = m.group(1) if m else ""

hermes_py = r"C:\Users\91010\AppData\Local\hermes\hermes-agent\.venv\Scripts\python.exe"
worker_py = os.path.expanduser(r"~\.hermes\web_ui\agent_worker.py")

worker_env = os.environ.copy()
worker_env["HERMES_API_KEY"] = api_key
worker_env["HERMES_MODEL"] = "deepseek-chat"
worker_env["HERMES_PROVIDER"] = "deepseek"
worker_env["HERMES_BASE_URL"] = "https://api.deepseek.com/v1"

proc = subprocess.Popen(
    [hermes_py, worker_py],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    env=worker_env,
    text=True,
    bufsize=1,
)

# 等待 ready
ready_line = proc.stdout.readline().strip()
print("READY:", ready_line)

# 第一次
t0 = time.time()
proc.stdin.write(json.dumps({"id": "1", "message": "你好"}) + "\n")
proc.stdin.flush()
resp1 = json.loads(proc.stdout.readline())
t1 = time.time()
print(f"Chat1: {t1-t0:.1f}s  Resp: {resp1['response'][:60]}")

# 第二次（复用 agent）
t2 = time.time()
proc.stdin.write(json.dumps({"id": "2", "message": "继续说点什么"}) + "\n")
proc.stdin.flush()
resp2 = json.loads(proc.stdout.readline())
t3 = time.time()
print(f"Chat2: {t3-t2:.1f}s  Resp: {resp2['response'][:60]}")

proc.stdin.close()
proc.wait()
