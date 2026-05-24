"""直接测试 worker 内部 capability 处理"""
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
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    env={**os.environ, "HERMES_API_KEY": api_key, "HERMES_MODEL": "deepseek-chat",
         "HERMES_PROVIDER": "deepseek"},
    text=True, bufsize=1,
)

ready = proc.stdout.readline()
print("READY:", ready.strip()[:60])

# 消息1：简短消息带 capability
proc.stdin.write(json.dumps({"id": "1", "message": "请分析：课程标准说要掌握Python，教案第一课教变量", "capability": "0"}) + "\n")
proc.stdin.flush()
r1 = json.loads(proc.stdout.readline())
e1 = r1.get("elapsed")
err1 = r1.get("error")
resp1 = r1.get("response", "")
print(f"Msg1: elapsed={e1}s, error={err1}")
if err1:
    print(f"  ERROR: {err1[:200]}")
else:
    print(f"  OK({len(resp1)}chars): {resp1[:100]}")

# 消息2：长文档
doc = "课程标准要求学生掌握Python基本语法、变量类型和控制流程。" * 100
msg2 = "请执行课标-教案一致性分析\n" + doc
proc.stdin.write(json.dumps({"id": "2", "message": msg2, "capability": "0"}) + "\n")
proc.stdin.flush()
r2 = json.loads(proc.stdout.readline())
e2 = r2.get("elapsed")
err2 = r2.get("error")
resp2 = r2.get("response", "")
print(f"Msg2({len(msg2)}chars): elapsed={e2}s, error={err2}")
if err2:
    print(f"  ERROR: {err2[:200]}")
else:
    print(f"  OK({len(resp2)}chars): {resp2[:100]}")

proc.stdin.close()
proc.wait()
