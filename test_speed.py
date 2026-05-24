import urllib.request, json, time

t0 = time.time()
data = json.dumps({"message": "\u4f60\u597d\uff0c\u7528\u4e2d\u6587\u56de\u590d\u4e00\u53e5\u8bdd"}).encode("utf-8")
req = urllib.request.Request("http://127.0.0.1:9119/api/chat",
    data=data, headers={"Content-Type": "application/json"}, method="POST")
resp = urllib.request.urlopen(req, timeout=120)
t1 = time.time()
body = resp.read().decode("utf-8")
print("耗时: %.1f 秒" % (t1 - t0))
print("响应长度: %d 字符" % len(body))
print("前100字:", body[:100])
