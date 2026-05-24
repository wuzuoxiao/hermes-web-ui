import urllib.request, json

data = json.dumps({
    "message": "请执行任务一：课标\u2014教案一致性分析。\n【地区版本】新疆\n【课程名称】计算机基础\n【课程标准】学生应掌握Python基本语法。\n【教案材料】第一课时：认识Python。",
    "capability": "0"
}).encode("utf-8")

req = urllib.request.Request("http://127.0.0.1:9119/api/chat",
    data=data, headers={"Content-Type": "application/json"}, method="POST")
try:
    resp = urllib.request.urlopen(req, timeout=120)
    print("OK:", resp.read().decode("utf-8")[:500])
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode("utf-8")[:500])
