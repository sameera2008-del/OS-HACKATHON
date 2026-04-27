@echo off
set "PYTHON_PATH=C:\Users\Mahathi\AppData\Local\Programs\Python\Python312\python.exe"
set "PYTHONPATH=%~dp0"

echo Starting IPC Chat System with method: %1
"%PYTHON_PATH%" main.py %1
pause
