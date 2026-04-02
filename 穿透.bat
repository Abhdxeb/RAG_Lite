@echo off
chcp 65001
title Cloudflared内网穿透-映射8000端口
echo ============================
echo ✅ 正在启动内网穿透服务
echo ✅ 映射端口：127.0.0.1:8000
echo ✅ 地址会在下方显示，请勿关闭此窗口！
echo ============================
cloudflared.exe tunnel --url http://127.0.0.1:8000
pause