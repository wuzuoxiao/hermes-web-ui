"""测试 AIAgent 直接初始化"""
import json, os, re, subprocess, time, sys

HERMES_SRC = r"C:\Users\91010\AppData\Local\hermes\hermes-agent"
sys.path.insert(0, HERMES_SRC)

env_path = os.path.expanduser("~/.hermes/.env")
with open(env_path) as f:
    c = f.read()
m = re.search(r'DEEPSEEK_API_KEY=[\"\']?([^\"\'\n]+)', c)
api_key = m.group(1) if m else ""

from run_agent import AIAgent

t0 = time.time()
agent = AIAgent(
    model="deepseek-chat",
    provider="deepseek",
    base_url="https://api.deepseek.com/v1",
    api_key=api_key,
    quiet_mode=True,
    enabled_toolsets=[],
)
t1 = time.time()
print(f"Init: {t1-t0:.1f}s")

t2 = time.time()
resp = agent.chat("你好，回复一句话")
t3 = time.time()
print(f"Chat: {t3-t2:.1f}s")
print(f"Resp: {resp[:100]}")
