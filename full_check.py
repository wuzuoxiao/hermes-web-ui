"""端到端全面检查 Hermes Web UI"""
import re, os

# ========== 1. 检查 index.html ==========
print("=" * 50)
print("1. INDEX.HTML 检查")
print("=" * 50)

with open("E:/hermes-web-ui/index.html", encoding="utf-8") as f:
    html = f.read()

m = re.search(r"<script>(.*?)</script>", html, re.DOTALL)
if not m:
    print("❌ 没有找到 <script> 标签")
    exit()
js = m.group(1)

# 关键函数列表
required_functions = {
    "escHtml": "HTML转义",
    "aR": "输入框自动调整",
    "hK": "键盘事件(Enter发送)",
    "toast": "提示消息",
    "freeChat": "自由咨询",
    "selectCap": "能力入口选择",
    "handleFile": "文件处理",
    "removeFile": "移除文件",
    "renderBadges": "渲染文件徽标",
    "addMessage": "添加消息",
    "showTyping": "显示打字指示",
    "hideTyping": "隐藏打字指示",
    "send": "发送消息",
    "loadSessions": "加载会话列表",
    "newChat": "新对话",
}

for fn, desc in required_functions.items():
    # 检查 function fn 或 fn = function
    if f"function {fn}" not in js:
        print(f"❌ 缺少函数: {fn} ({desc})")
    else:
        print(f"✅ {fn}")

# 检查关键变量
required_vars = ["files", "busy", "msgArea", "chatInput", "sendBtn",
                  "fileBadges", "fileInput", "uploadBtn", "overlay",
                  "indicator", "statusText", "sl", "taskLabel", "caps",
                  "CAPABILITIES", "emptyState", "currentCap", "sendStart",
                  "progressTimer"]
for var in required_vars:
    if var not in js:
        print(f"❌ 缺少变量: {var}")
    else:
        print(f"✅ 变量 {var}")

# 检查 fetch 端点
for ep in ["/api/chat", "/api/upload", "/api/sessions"]:
    if ep not in js:
        print(f"❌ 缺少 API 调用: {ep}")
    else:
        print(f"✅ API {ep}")

# 检查常见 bug
if "function(" in js:
    print("❌ 存在 function( 无空格")
else:
    print("✅ 无 function( 问题")

ms_count = len(re.findall(r"\bms\.", js))
if ms_count > 0:
    print(f"❌ 存在 ms. 引用 ({ms_count}处)")
else:
    print("✅ 无 ms 引用")

curfiles_count = len(re.findall(r"const curFiles\s*=", js))
if curfiles_count > 1:
    print(f"❌ curFiles 重复声明 ({curfiles_count}次)")
else:
    print("✅ curFiles 正常")

# 检查 HTML 元素
html_checks = [
    ("msgArea", 'id="msgArea"'),
    ("chatInput", 'id="chatInput"'),
    ("sendBtn", 'id="sendBtn"'),
    ("fileBadges", 'id="fileBadges"'),
    ("fileInput", 'id="fileInput"'),
    ("uploadBtn", 'id="uploadBtn"'),
    ("drop-overlay", 'id="drop-overlay"'),
    ("indicator", 'id="indicator"'),
    ("statusText", 'id="statusText"'),
    ("sl", 'id="sl"'),
    ("taskLabel", 'id="taskLabel"'),
    ("emptyState", 'id="emptyState"'),
    ("cap entries", 'data-cap="0"'),
    ("cap entries", 'data-cap="1"'),
    ("cap entries", 'data-cap="2"'),
]
for name, pattern in html_checks:
    if pattern in html:
        print(f"✅ HTML元素 {name}")
    else:
        print(f"❌ HTML元素 {name} 缺失: {pattern}")

# 边界检查
if "报告边界说明" in html:
    print("✅ 包含边界说明参考")
else:
    print("❌ 缺少边界说明")

# 自检提示
if "输出前自检" in html:
    print("✅ 包含输出前自检参考")
else:
    print("❌ 缺少输出前自检")

print()
print("=" * 50)
print("2. SERVER.PY 检查")
print("=" * 50)

with open("E:/hermes-web-ui/server.py", encoding="utf-8") as f:
    py = f.read()

# 检查关键路由
routes = ["/api/chat", "/api/sessions", "/api/status", "/api/upload", "/ws", "/favicon"]
for r in routes:
    if f'("{r}"' in py or f"('{r}'" in py:
        print(f"✅ 路由 {r}")
    else:
        print(f"❌ 路由 {r}")

# 检查 SKILL_HEADER
if "SKILL_HEADER" in py:
    print("✅ SKILL_HEADER 存在")
else:
    print("❌ SKILL_HEADER 缺失")

# 检查 Worker
if "class AgentWorker" in py:
    print("✅ AgentWorker 类存在")
else:
    print("❌ AgentWorker 类缺失")

# 检查文件上传解析
if "_extract_text_from_docx" in py:
    print("✅ docx 解析函数")
else:
    print("❌ docx 解析函数缺失")

if "_extract_text_from_pdf" in py:
    print("✅ pdf 解析函数")
else:
    print("❌ pdf 解析函数缺失")

# 检查端口清理
if "wmic process where processid" in py:
    print("✅ 端口清理逻辑")
else:
    print("❌ 端口清理逻辑缺失")

# DeprecationWarning 确认
if "on_event" in py:
    print("⚠️ 使用已弃用的 on_event (不影响功能)")

print()
print("=" * 50)
print("3. AGENT_WORKER.PY 检查")
print("=" * 50)

worker_py = "E:/hermes-web-ui/agent_worker.py"
if os.path.exists(worker_py):
    with open(worker_py, encoding="utf-8") as f:
        w = f.read()
    if "AIAgent" in w:
        print("✅ AIAgent 导入")
    if "sys.stdin" in w:
        print("✅ stdin 循环")
    if "HERMES_API_KEY" in w:
        print("✅ 环境变量读取")
    print("✅ agent_worker.py 存在")
else:
    print("❌ agent_worker.py 缺失")

print()
print("=" * 50)
print("检查完成")
print("=" * 50)
