@echo off
setlocal
cd /d "%~dp0"
set "PY=C:\Users\Lucas\AppData\Local\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=py"
"%PY%" vila.py
