@echo off
title OxfordEnhancer Installer

echo ==========================================
echo Installing OxfordEnhancer Dependencies...
echo ==========================================

pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple --timeout 1000

echo.
echo Installation Completed!
pause