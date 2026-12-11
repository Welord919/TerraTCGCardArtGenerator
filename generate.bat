@echo off
setlocal
cd /d "%~dp0"
echo Using the output_dir configured in config.json...
py -3 generate_cards.py --overwrite
pause
