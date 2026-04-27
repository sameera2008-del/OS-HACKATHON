# IPC Chat System - Runner Script
param(
    [string]$Method = "pipe"
)

$PythonPath = "C:\Users\Mahathi\AppData\Local\Programs\Python\Python312\python.exe"
$env:PYTHONPATH = $PSScriptRoot

if (Test-Path $PythonPath) {
    Write-Host "Starting IPC Chat System with method: $Method" -ForegroundColor Cyan
    & $PythonPath main.py $Method
} else {
    Write-Error "Python 3.12 not found at $PythonPath. Please verify your installation."
}
