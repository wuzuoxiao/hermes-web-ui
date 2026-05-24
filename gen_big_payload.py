import json

doc = "【课程标准】计算机基础课程。学生应掌握Python基本语法、变量类型、控制流程和函数定义等核心编程概念。" * 30
lesson = "【教案】第一课时：认识Python。教学目标：了解Python语言特点，掌握基本数据类型，能用print输出结果。" * 30
msg = "请执行课标—教案一致性分析\n" + doc + "\n" + lesson

with open("E:/hermes-web-ui/payload_big_cn.json", "w", encoding="utf-8") as f:
    json.dump({"message": msg, "capability": "0"}, f, ensure_ascii=False)
print(f"OK {len(msg)} chars")
