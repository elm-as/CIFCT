$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir
$PythonExe = "C:\Users\elmas\AppData\Local\Programs\Python\Python310\python.exe"
$env:LOKY_MAX_CPU_COUNT = "4"
& $PythonExe -u main.py @args
