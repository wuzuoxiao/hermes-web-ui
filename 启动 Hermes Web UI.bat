@echo off
title Hermes Agent Web UI (E 盘版)
cd /d "E:\hermes-web-ui"
echo 正在启动 Hermes Agent Web UI...
echo 浏览器将自动打开 http://localhost:9119
echo.
start "" "http://localhost:9119"
python server.py
pause
