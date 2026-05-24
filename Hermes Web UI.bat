@echo off
title Hermes Agent Web UI (E 盘版)
cd /d "E:\hermes-web-ui"
echo 正在启动 Hermes Agent Web UI...
start "" "http://localhost:9119"
start /B /MIN python server.py
echo 服务已启动，浏览器已打开。
echo 关闭本窗口不影响服务运行。
timeout /t 3 >nul
