Set-Location "$PSScriptRoot"
.\.venv\Scripts\Activate.ps1
Set-Location mcp_server
python server.py
