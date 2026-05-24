"""检查 index.html 中的 JS 常见错误"""
import re

with open("E:/hermes-web-ui/index.html", encoding="utf-8") as f:
    html = f.read()

m = re.search(r"<script>(.*?)</script>", html, re.DOTALL)
if not m:
    print("NO SCRIPT FOUND")
    exit()
js = m.group(1)

issues = []

# 检查重复 const 声明
const_curfiles = len(re.findall(r"const curFiles\s*=", js))
if const_curfiles > 1:
    issues.append(f"重复声明 curFiles ({const_curfiles}次)")

# 检查 ms 引用
ms_refs = len(re.findall(r"\bms\.", js))
if ms_refs > 0:
    issues.append(f"存在 ms 引用 ({ms_refs}处)")

# 检查 function( 无空格
if re.search(r"function\(", js):
    issues.append("存在 function( 无空格")

# 检查关键函数是否存在
for func in ["addMessage", "handleFile", "send", "showTyping", "hideTyping",
             "renderBadges", "loadSessions", "newChat", "freeChat", "selectCap",
             "escHtml", "toast", "aR", "hK"]:
    if func not in js:
        issues.append(f"缺少函数: {func}")

# 检查关键变量
for var in ["files", "busy", "msgArea", "chatInput", "sendBtn", "fileBadges",
            "fileInput", "uploadBtn", "overlay", "indicator", "statusText",
            "sl", "taskLabel", "caps", "CAPABILITIES", "emptyState"]:
    if var not in js:
        issues.append(f"缺少变量: {var}")

# 检查 fetch 调用
if "/api/chat" not in js:
    issues.append("缺少 /api/chat 请求")
if "/api/upload" not in js:
    issues.append("缺少 /api/upload 请求")
if "/api/sessions" not in js:
    issues.append("缺少 /api/sessions 请求")

if issues:
    print("ISSUES FOUND:")
    for i in issues:
        print(f"  - {i}")
else:
    print("ALL CHECKS PASSED")

print(f"\nScript total: {len(js)} chars")
print(f"addMessage lines: {js.count('function addMessage')}")
print(f"send lines: {js.count('async function send')}")
print(f"handleFile lines: {js.count('function handleFile')}")
