"""直接测试 worker 处理 SKILL_HEADER + 长文档"""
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

proc = subprocess.Popen(
    [hermes_py, worker_py],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    env=worker_env,
    text=True,
    bufsize=1,
)

# 等待 ready
ready = proc.stdout.readline().strip()
print("Worker ready")

# 消息1：正常消息
proc.stdin.write(json.dumps({"id":"1","message":"你好"}) + "\n")
proc.stdin.flush()
resp1 = json.loads(proc.stdout.readline())
print(f"正常消息: {resp1.get('elapsed')}s, 响应前50字={resp1['response'][:50]}")

# 消息2：SKILL_HEADER + 文档
header = """[系统指令：请加载教学能力比赛诊断技能]
你正在以「教学能力比赛材料智能诊断助手（新疆/江苏备赛版）」身份运行。
1. 不输出合格/不合格、不承诺获奖
2. 使用专业克制语言
"""
doc = "【课程标准】学生应掌握Python基本语法。" * 30
lesson = "【教案】第一课时：认识Python。" * 30
msg2 = header + "\n请分析\n" + doc + "\n" + lesson
print(f"\n消息2长度: {len(msg2)} 字符")

t0 = time.time()
proc.stdin.write(json.dumps({"id":"2","message": msg2}) + "\n")
proc.stdin.flush()
resp2 = json.loads(proc.stdout.readline())
t1 = time.time()
print(f"SKILL+文档: {t1-t0:.1f}s")
if resp2.get("error"):
    print(f"❌ 错误: {resp2['error']}")
else:
    print(f"✅ 响应前80字: {resp2['response'][:80]}")

proc.stdin.close()
proc.wait()
