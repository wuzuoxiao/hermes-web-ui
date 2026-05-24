"""模拟前端发送一份教案和课标到 /api/chat"""
import urllib.request, json, time, traceback

# 模拟长文档内容
doc_content = "【课程标准】学生应掌握Python基本语法，了解变量类型，能够编写简单程序。" * 100
lesson_content = "【教案】第一课时：认识Python。教学目标：学生能说出Python的三种基本数据类型。教学过程：讲解+演示+练习。" * 100

message = "请执行课标—教案一致性分析。\n" + doc_content + "\n" + lesson_content

data = json.dumps({"message": message, "capability": "0"}).encode("utf-8")
print(f"消息长度: {len(data)} 字节")
print(f"消息字符数: {len(message)}")

t0 = time.time()
req = urllib.request.Request("http://127.0.0.1:19119/api/chat",
    data=data, headers={"Content-Type": "application/json"}, method="POST")
try:
    resp = urllib.request.urlopen(req, timeout=180)
    body = resp.read().decode("utf-8")
    t1 = time.time()
    print(f"耗时: {t1-t0:.1f}秒")
    print(f"响应前200字: {body[:200]}")
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}: {e.read().decode('utf-8')[:300]}")
except Exception as e:
    traceback.print_exc()
