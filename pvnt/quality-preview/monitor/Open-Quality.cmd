@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $url='http://127.0.0.1:32114/'; try { $test=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 2 } catch { Start-Process -FilePath 'python.exe' -WorkingDirectory (Get-Location).Path -ArgumentList '-B','monitor.py' -WindowStyle Hidden; Start-Sleep -Milliseconds 900; $test=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3 }; if($test.Content -notmatch 'PVNT'){throw 'Unexpected application on 32114'}; Start-Process $url"
if errorlevel 1 pause
