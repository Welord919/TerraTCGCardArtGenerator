@echo off
setlocal
cd /d "%~dp0"
py -3 generate_cards.py --overwrite --previews
pause
