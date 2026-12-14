Set-Location "$PSScriptRoot\backend"
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
