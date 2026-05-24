"""
Hermes Agent Web UI v2 — 高速版
===============================
使用持久 AIAgent Worker 进程替代每次冷启动 hermes chat -q。
第一次请求约 3-4 秒，之后约 1-2 秒。

用法:
  pip install fastapi uvicorn websockets
  python server.py
  打开 http://localhost:9119
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse

# ── 路径配置 ──────────────────────────────────────────────────────────
HERMES_HOME = Path.home() / ".hermes"
WEB_UI_DIR = Path("E:/hermes-web-ui")
ERROR_LOG = WEB_UI_DIR / "server_error.log"

HERMES_EXE = (
    Path.home() / "AppData" / "Local" / "hermes" / "hermes-agent" / ".venv" / "Scripts" / "hermes.exe"
)
if not HERMES_EXE.exists():
    HERMES_EXE = Path(shutil.which("hermes") or str(HERMES_EXE))

HERMES_VENV_PY = (
    Path.home() / "AppData" / "Local" / "hermes" / "hermes-agent" / ".venv" / "Scripts" / "python.exe"
)

app = FastAPI(title="Hermes Web UI")


@app.on_event("startup")
async def startup():
    """服务器启动时预加载 Worker 进程。"""
    try:
        await worker.start()
        print(f"  ✓ Worker 就绪 (PID {worker._proc.pid})")
    except Exception as e:
        print(f"  ⚠️ Worker 启动失败: {e}")
        import traceback
        traceback.print_exc()


@app.on_event("shutdown")
async def shutdown():
    worker.stop()


# ── Worker 进程管理 ───────────────────────────────────────────────────
class AgentWorker:
    """管理一个持久的 AIAgent 子进程。"""

    def __init__(self):
        self._proc: Optional[subprocess.Popen] = None
        self._lock = asyncio.Lock()
        self._next_id = 0
        self._startup_done = False

    async def start(self):
        """启动 worker 进程。"""
        if self._proc and self._proc.poll() is None:
            return  # 已经在运行

        worker_py = str(WEB_UI_DIR / "agent_worker.py")
        if not Path(worker_py).exists():
            raise RuntimeError("agent_worker.py not found")

        # 读 API key
        api_key = ""
        env_path = HERMES_HOME / ".env"
        if env_path.exists():
            with open(env_path, encoding="utf-8") as f:
                for line in f:
                    if line.startswith("DEEPSEEK_API_KEY="):
                        api_key = line.split("=", 1)[1].strip().strip('"').strip("'")

        # 读 config（不用 yaml，直接用正则）
        model = "deepseek-chat"
        provider = "deepseek"
        base_url = "https://api.deepseek.com/v1"
        config_path = HERMES_HOME / "config.yaml"
        if config_path.exists():
            import re as _re
            cfg_text = config_path.read_text(encoding="utf-8")
            m = _re.search(r'default:\s*(\S+)', cfg_text)
            if m: model = m.group(1)
            m = _re.search(r'provider:\s*(\S+)', cfg_text)
            if m: provider = m.group(1)
            m = _re.search(r'base_url:\s*(\S+)', cfg_text)
            if m: base_url = m.group(1)

        worker_env = os.environ.copy()
        worker_env["HERMES_API_KEY"] = api_key
        worker_env["HERMES_MODEL"] = model
        worker_env["HERMES_PROVIDER"] = provider
        worker_env["HERMES_BASE_URL"] = base_url

        self._proc = subprocess.Popen(
            [str(HERMES_VENV_PY), worker_py],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=worker_env,
            text=True,
            bufsize=1,
        )

        # 等待 ready 信号
        ready_line = self._proc.stdout.readline().strip()
        if "ready" not in ready_line:
            raise RuntimeError(f"Worker failed to start: {ready_line}")

        self._startup_done = True

    async def chat(self, message: str, capability: str = "") -> str:
        """异步方式调用 worker 通信。"""
        if not self._proc or self._proc.poll() is not None:
            await self.start()

        self._next_id += 1
        msg_id = str(self._next_id)
        req_data = {"id": msg_id, "message": message}
        if capability:
            req_data["capability"] = capability
        req = json.dumps(req_data)

        # 使用 run_in_executor + wait_for（修复asyncio.to_thread在Windows的问题）
        import functools
        func = functools.partial(self._do_communicate, req)

        try:
            resp_line = await asyncio.wait_for(
                asyncio.get_running_loop().run_in_executor(None, func),
                timeout=180
            )
        except asyncio.TimeoutError:
            return "(请求超时)"
        except Exception as e:
            return f"(通信错误: {e})"

        resp = json.loads(resp_line)
        if resp.get("error"):
            return f"(错误: {resp['error']})"
        return resp.get("response", "(无响应)")

    def _do_communicate(self, req: str) -> str:
        """在后台线程中执行 worker 通信。"""
        self._proc.stdin.write(req + "\n")
        self._proc.stdin.flush()
        resp_line = self._proc.stdout.readline()
        if not resp_line:
            raise ConnectionError("Worker process died")
        return resp_line

    def stop(self):
        if self._proc and self._proc.poll() is None:
            self._proc.stdin.close()
            self._proc.terminate()
            self._proc.wait(timeout=5)

    @property
    def is_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None


worker = AgentWorker()


# ── 异常处理 ──────────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    import traceback
    tb = traceback.format_exc()
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {request.method} {request.url}\n")
            f.write(f"  {type(exc).__name__}: {exc}\n")
            f.write(f"{tb}\n")
            f.write("-" * 60 + "\n")
    except Exception:
        pass
    return JSONResponse(status_code=502, content={"response": f"服务器错误: {type(exc).__name__}: {str(exc)}"})


from fastapi.exceptions import RequestValidationError  # noqa: E402


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    import traceback
    tb = traceback.format_exc()
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] VALIDATION ERROR: {request.method} {request.url}\n")
            f.write(f"  {exc}\n{tb}\n")
    except Exception:
        pass
    return JSONResponse(status_code=400, content={"response": f"请求格式错误: {str(exc)}"})


# ── Sessions ──────────────────────────────────────────────────────────
async def run_hermes_list_sessions() -> list[dict]:
    return await asyncio.to_thread(_list_sessions_sync)


def _list_sessions_sync() -> list[dict]:
    cmd = [str(HERMES_EXE), "sessions", "list", "--limit", "30"]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=15,
                              text=True, encoding="utf-8", errors="replace",
                              env={**os.environ, "PYTHONUNBUFFERED": "1"})
        sessions = []
        for line in proc.stdout.strip().split("\n"):
            line = line.strip()
            if not line or line.startswith("Title") or line.startswith("Preview") or line.startswith("─"):
                continue
            parts = line.rsplit(None, 1)
            if len(parts) == 2:
                sid = parts[1].strip()
                title = parts[0].strip()
                if title.startswith("—"):
                    title = title[1:].strip()
                title = re.sub(r'\s+(just now|\d+\s*(m|s|h|d)\s+ago)\s*$', '', title)
                if not title:
                    title = "(无标题)"
                sessions.append({"id": sid, "title": title, "preview": ""})
        return sessions[:30]
    except Exception:
        return []


# ── API / Chat ────────────────────────────────────────────────────────
# 技能指令前缀：在能力入口模式下告诉 Hermes 按技能规则执行
SKILL_HEADER = """[系统指令：请加载教学能力比赛诊断技能]
你正在以「教学能力比赛材料智能诊断助手（新疆/江苏备赛版）」身份运行。
请严格遵循以下约束执行任务：

1. 【禁止事项】不输出合格/不合格、不承诺获奖/晋级/通过、不代写可提交的完整正文、
   不在未上传正式赛事文件时断言新疆或江苏具体赛规、不对教师个人做排名或负面评价。
2. 【推荐用语】使用专业克制的教学诊断式语言：
   "当前材料显示……"、"已见一定体现……"、"建议进一步明确……"、"仍需教师补充……"
3. 【边界声明】所有输出末尾必须包含报告边界说明。
4. 【输出前自检】检查是否有禁止事项内容，有则修改后再输出。
5. 【需人工确认】对视频机位、虚拟仿真等无法仅凭文本判断的事项标注"需人工确认"。

以下为用户输入的任务消息：
"""


@app.post("/api/chat")
async def api_chat(request: Request):
    try:
        body = await request.body()
        data = json.loads(body)
    except Exception:
        return JSONResponse({"response": "请求体不是有效的 JSON"})

    message = data.get("message", "").strip()
    if not message:
        return JSONResponse({"response": "消息不能为空"})

    # 确保 worker 已启动
    if not worker.is_alive:
        await worker.start()

    capability = data.get("capability", "")
    result = await worker.chat(message, capability)
    return JSONResponse({"response": result})


@app.get("/api/sessions")
async def api_sessions():
    items = await run_hermes_list_sessions()
    return {"sessions": items}


@app.get("/api/sessions/{session_id}")
async def api_get_session(session_id: str):
    """获取单个会话的对话内容。"""
    import json as _json
    import tempfile
    try:
        # export 到临时文件
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl", mode="w", encoding="utf-8")
        tmp_path = tmp.name
        tmp.close()

        cmd = [str(HERMES_EXE), "sessions", "export", tmp_path]
        proc = subprocess.run(
            cmd, capture_output=True, timeout=15,
            text=True, encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )

        # 从 JSONL 文件中找到指定 session 的行
        messages = []
        try:
            with open(tmp_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = _json.loads(line)
                        if record.get("id") == session_id:
                            # 找到会话，提取消息
                            raw = record.get("messages", [])
                            for msg in raw:
                                role = msg.get("role", "unknown")
                                content = msg.get("content", "")
                                if isinstance(content, list):
                                    # 多模态消息
                                    texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
                                    content = " ".join(texts)
                                if role in ("user", "assistant", "system") and content:
                                    messages.append({"role": role, "content": content})
                            break
                    except _json.JSONDecodeError:
                        continue
        finally:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

        if messages:
            return {"messages": messages}

        # 回退：直接用 export 输出
        output = proc.stdout.strip()
        if output and "Exported" not in output:
            return {"content": output}
        return {"content": "", "error": "无内容"}
    except Exception as e:
        return {"content": "", "error": str(e)}


@app.get("/api/status")
async def api_status():
    return {"status": "ok", "hermes": str(HERMES_EXE), "hermes_exists": HERMES_EXE.exists(), "worker_alive": worker.is_alive}


# ── 文件上传与解析 ─────────────────────────────────────────────────────
UPLOAD_DIR = WEB_UI_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


def _extract_text_from_docx(path: str) -> str:
    """提取 .docx 文本。"""
    try:
        from docx import Document
        doc = Document(path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # 也读表格
        tables = []
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    tables.append(" | ".join(cells))
        text = "\n".join(paragraphs)
        if tables:
            text += "\n\n【表格内容】\n" + "\n".join(tables)
        return text if text else "(文档为空)"
    except ImportError:
        return "(系统未安装 python-docx 库，无法解析 .docx 文件)"
    except Exception as e:
        return f"(解析 .docx 时出错: {e})"


def _extract_text_from_pdf(path: str) -> str:
    """提取 PDF 文本。"""
    try:
        # 优先用 pdftotext (更快)
        proc = subprocess.run(
            ["pdftotext", path, "-"],
            capture_output=True, text=True, timeout=30,
            encoding="utf-8", errors="replace",
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception:
        pass

    # 回退：尝试 pdfminer
    try:
        from pdfminer.high_level import extract_text
        text = extract_text(path)
        return text if text.strip() else "(PDF 无可提取文本)"
    except ImportError:
        return "(系统未安装 PDF 解析工具，无法解析 .pdf 文件)"
    except Exception as e:
        return f"(解析 PDF 时出错: {e})"


@app.post("/api/upload")
async def upload_file(request: Request):
    """接收文件上传，解析文本内容后返回。"""
    import tempfile

    content_type = request.headers.get("content-type", "")

    if "multipart/form-data" in content_type:
        # 表单上传
        form = await request.form()
        uploaded = form.get("file")
        if not uploaded:
            return JSONResponse({"error": "未找到文件"}, status_code=400)

        filename = uploaded.filename or "unknown"
        content = await uploaded.read()
    else:
        # 二进制直传
        body = await request.body()
        filename = request.headers.get("x-filename", "unknown")
        content = body

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    # 保存到临时文件
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix="." + ext)
    tmp.write(content)
    tmp_path = tmp.name
    tmp.close()

    try:
        if ext == "docx":
            text = _extract_text_from_docx(tmp_path)
        elif ext == "pdf":
            text = _extract_text_from_pdf(tmp_path)
        elif ext in ("txt", "md", "json", "csv", "xml", "yaml", "yml", "log",
                     "js", "py", "html", "css", "java", "cpp", "c", "ts", "sql", "sh"):
            text = content.decode("utf-8", errors="replace")
        else:
            text = f"(不支持的文件格式: .{ext})"

        # 限制返回大小
        if len(text) > 50000:
            text = text[:50000] + f"\n\n... [内容已截断，原长度 {len(text)} 字符]"

        return JSONResponse({
            "filename": filename,
            "text": text,
            "size": len(content),
        })
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ── WebSocket ─────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    conn_id = str(uuid.uuid4())[:8]
    try:
        while True:
            data = await ws.receive_text()
            msg = json.loads(data)
            action = msg.get("action", "")

            if action == "chat":
                message = msg.get("message", "").strip()
                if not message:
                    continue

                await ws.send_json({"type": "typing"})
                if not worker.is_alive:
                    await worker.start()
                response = await worker.chat(message)
                await ws.send_json({"type": "response", "content": response})

            elif action == "list_sessions":
                sessions = await run_hermes_list_sessions()
                await ws.send_json({"type": "sessions_list", "sessions": sessions})

            elif action == "new_session":
                await ws.send_json({"type": "session_created"})

            elif action == "ping":
                await ws.send_json({"type": "pong"})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "content": str(e)})
        except Exception:
            pass


# ── 前端 HTML ─────────────────────────────────────────────────────────
_INDEX_HTML_CACHE = None


@app.get("/", response_class=HTMLResponse)
async def index():
    content = (WEB_UI_DIR / "index.html").read_text(encoding="utf-8")
    # 加时间戳防止浏览器缓存
    ts = str(int(time.time()))
    content = content.replace("</head>", f'<meta name="x-ts" content="{ts}"></head>', 1)
    # 给静态资源链接加版本号防止缓存
    content = content.replace('href="favicon', 'href="favicon?v='+ts)
    content = content.replace('src="favicon', 'src="favicon?v='+ts)
    return HTMLResponse(content=content, headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0", "Vary": "*"})


@app.get("/favicon.svg", response_class=HTMLResponse)
async def favicon():
    return (WEB_UI_DIR / "favicon.svg").read_text(encoding="utf-8")


@app.get("/favicon.ico")
async def favicon_ico():
    return HTMLResponse(
        content=(WEB_UI_DIR / "favicon.svg").read_text(encoding="utf-8"),
        media_type="image/svg+xml",
    )


# ── Entry ─────────────────────────────────────────────────────────────
def main():
    port = 9119
    # 释放旧端口 — 找到 LISTENING 行中的 PID
    try:
        r = subprocess.run(["/c/Windows/System32/netstat.exe", "-ano"],
                           capture_output=True, text=True, timeout=5)
        for line in r.stdout.split("\n"):
            if f":{port}" in line and "LISTENING" in line:
                # 提取最后一个字段作为 PID
                parts = [p for p in line.strip().split() if p]
                if parts:
                    pid = parts[-1]
                    if pid.isdigit():
                        subprocess.run(["cmd.exe", "/c", f"wmic process where processid={pid} delete"],
                                       capture_output=True, timeout=5)
    except Exception:
        pass

    # 由 @app.on_event("startup") 负责启动 worker

    print("  ╔══════════════════════════════════════╗")
    print("  ║     ⚕️  Hermes Agent Web UI v2      ║")
    print("  ║     高速模式 (Worker 随服务启动)      ║")
    print("  ╠══════════════════════════════════════╣")
    print(f"  ║  Hermes: {HERMES_EXE.name}")
    print("  ║  http://localhost:19119               ║")
    print("  ║  Ctrl+C 退出                         ║")
    print("  ╚══════════════════════════════════════╝")
    uvicorn.run(app, host="127.0.0.1", port=19119, log_level="info")


if __name__ == "__main__":
    main()
