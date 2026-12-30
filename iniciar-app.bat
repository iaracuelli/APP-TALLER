@echo off
cd /d "%~dp0"
call venv\Scripts\activate
python -m flask --app backend.app run --host 0.0.0.0