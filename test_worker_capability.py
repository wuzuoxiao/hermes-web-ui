"""测试 worker + capability 模式有无问题"""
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

print("1. 等待 READY")
ready = proc.stdout.readline()
print("   READY:", ready.strip()[:60])

print("\n2. 测试消息1: 无 capability")
proc.stdin.write(json.dumps({"id": "1", "message": "你好"}) + "\n")
proc.stdin.flush()
r1 = json.loads(proc.stdout.readline())
e1 = r1.get("elapsed")
print(f"   耗时: {e1}s, 错误: {r1.get('error')}, 响应: {r1.get('response','')[:60]}")

print("\n3. 测试消息2: 有 capability='0'")
proc.stdin.write(json.dumps({"id": "2", "message": "分析以下材料", "capability": "0"}) + "\n")
proc.stdin.flush()
r2 = json.loads(proc.stdout.readline())
e2 = r2.get("elapsed")
print(f"   耗时: {e2}s, 错误: {r2.get('error')}, 响应: {r2.get('response','')[:60]}")
if r2.get("error"):
    print(f"   错误详情: {r2['error']}")
    print(f"   STDERR: {proc.stderr.read()[:500]}")

print("\n4. 测试消息3: 长文档 + capability")
doc = "课程标准要求掌握Python" * 200
proc.stdin.write(json.dumps({"id": "3", "message": "请分析\n" + doc, "capability": "1"}) + "\n")
proc.stdin.flush()
r3 = json.loads(proc.stdout.readline())
e3 = r3.get("elapsed")
print(f"   耗时: {e3}s, 错误: {r3.get('error')}, 响应: {r3.get('response','')[:60]}")
if r3.get("error"):
    print(f"   错误详情: {r3['error']}")

proc.terminate()
proc.wait()
