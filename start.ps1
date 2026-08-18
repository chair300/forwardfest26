# One-shot for Windows PowerShell. Needs Python 3.11+.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
pip install -q -e .
try { Invoke-RestMethod http://localhost:8000/health | Out-Null }
catch { Start-Process -WindowStyle Minimized hackathon-api; Start-Sleep 4 }
hackathon-smoke
Write-Host "`nOK. Next: copy examples\skeleton.py mine.py, fill in the TODOs, python mine.py, hackathon-inspect"
