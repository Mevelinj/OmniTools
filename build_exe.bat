@echo off
rem Jalankan di Windows (Python 3.10+). Hasil: dist\OmniTool.exe
pip install -r requirements.txt pyinstaller
pyinstaller --noconsole --onefile --name OmniTool --icon assets\icon.ico ^
  --add-data "assets;assets" --add-data "photos;photos" --collect-all customtkinter main.py
pause
