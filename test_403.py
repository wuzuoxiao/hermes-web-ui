import urllib.request, json, traceback

# 模拟能力入口 + 长文档
skill_header = """[系统指令：请加载教学能力比赛诊断技能]
你正在以「教学能力比赛材料智能诊断助手（新疆/江苏备赛版）」身份运行。
1. 不输出合格/不合格、不承诺获奖
2. 使用专业克制语言
3. 所有输出必须包含报告边界说明
"""

doc = "【课程标准】学生应掌握Python基本语法和变量类型。" * 50
lesson = "【教案】第一课时：认识Python。教学目标：掌握数据类型。" * 50

message = skill_header + "\n请执行课标—教案一致性分析\n" + doc + "\n" + lesson

data = json.dumps({"message": message, "capability": "0"}).encode("utf-8")
print(f"消息总长: {len(message)} 字符")

req = urllib.request.Request("http://127.0.0.1:19119/api/chat",
    data=data, headers={"Content-Type": "application/json"}, method="POST")

try:
    resp = urllib.request.urlopen(req, timeout=180)
    body = resp.read().decode("utf-8")
    print(f"响应成功, {len(body)} 字符")
    print("前200字:", body[:200])
    if "403" in body or "error" in body.lower():
        print("⚠️ 响应中可能包含错误!")
except urllib.error.HTTPError as e:
    print(f"HTTP错误 {e.code}: {e.read().decode('utf-8')[:300]}")
except Exception as e:
    traceback.print_exc()
