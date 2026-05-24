"""直接测试 worker 进程能否处理大消息"""
import json, os, subprocess, time, re

env_path = os.path.expanduser("~/.hermes/.env")
with open(env_path) as f:
    content = f.read()
m = re.search(r'DEEPSEEK_API_KEY=[\"\']?([^\"\'\n]+)', content)
api_key = m.group(1) if m else ""

hermes_py = r"C:\Users\91010\AppData\Local\hermes\hermes-agent\.venv\Scripts\python.exe"
worker_py = os.path.expanduser(r"E:\hermes-web-ui\agent_worker.py")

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
ready = proc.stdout.readline().strip()
print("Worker ready:", ready[:50])

# 发送小消息测试
t0 = time.time()
proc.stdin.write(json.dumps({"id":"1", "message": "你好"}) + "\n")
proc.stdin.flush()
resp = json.loads(proc.stdout.readline())
t1 = time.time()
print(f"小消息: {t1-t0:.1f}s")

# 发送大消息测试
big_text = ("【课程标准】学生应掌握Python基本语法。" * 500)
big_msg = "请分析以下材料\n" + big_text
print(f"大消息长度: {len(big_msg)} 字符")

t2 = time.time()
proc.stdin.write(json.dumps({"id":"2", "message": big_msg}) + "\n")
proc.stdin.flush()
resp = json.loads(proc.stdout.readline())
t3 = time.time()
print(f"大消息: {t3-t2:.1f}s, 响应: {resp.get('response','')[:50] if resp.get('response') else '无响应'}")
if resp.get("error"):
    print(f"错误: {resp['error']}")

proc.stdin.close()
proc.wait()
