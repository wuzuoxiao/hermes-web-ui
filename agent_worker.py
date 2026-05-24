"""Hermes Agent Worker — 持久 AIAgent 进程。
通过 stdin/stdout JSON Lines 通信。

协议:
  → {"id":"...","message":"..."}
  ← {"id":"...","response":"...","error":null,"elapsed":1.2}

由 server.py 自动启动。API key 通过环境变量 HERMES_API_KEY 传入。
"""
import json
import os
import sys
import time

HERMES_SRC = os.path.expandvars(r"%LOCALAPPDATA%\hermes\hermes-agent")
sys.path.insert(0, HERMES_SRC)

from run_agent import AIAgent

# 从环境变量读取配置（由 server.py 设置）
api_key = os.environ.get("HERMES_API_KEY", "")
model = os.environ.get("HERMES_MODEL", "deepseek-chat")
provider = os.environ.get("HERMES_PROVIDER", "deepseek")
base_url = os.environ.get("HERMES_BASE_URL", "https://api.deepseek.com/v1")

agent = AIAgent(
    model=model,
    provider=provider,
    base_url=base_url,
    api_key=api_key,
    quiet_mode=True,
    enabled_toolsets=[],
)

# 能力入口模式的提示（简短温和，不触发API安全策略）
SKILL_INSTRUCTION = "请以教学能力比赛材料诊断助手的身份分析以下材料，输出结构化诊断报告。\n\n"

print(json.dumps({"type": "ready", "pid": os.getpid()}), flush=True)

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        req = json.loads(line)
        msg_id = req.get("id", "")
        message = req.get("message", "")
        capability = req.get("capability", "")

        # 能力入口标记由前端在消息末尾控制，worker 不再额外注入
        # if capability:
        #     pass

        t0 = time.time()
        response = agent.chat(message)
        elapsed = time.time() - t0

        out = {
            "id": msg_id,
            "response": response,
            "error": None,
            "elapsed": round(elapsed, 2),
        }
    except Exception as e:
        out = {
            "id": req.get("id", ""),
            "response": "",
            "error": str(e),
            "elapsed": 0,
        }

    print(json.dumps(out, ensure_ascii=False), flush=True)
