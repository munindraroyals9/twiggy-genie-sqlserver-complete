Set-Location "$PSScriptRoot"
if (!(Test-Path ".venv")) { py -3.13 -m venv .venv }
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Set-Location backend
python seed_data.py
uvicorn app.main:app --reload
