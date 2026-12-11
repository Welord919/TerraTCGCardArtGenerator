@echo off
setlocal
cd /d "%~dp0"

py -3 --version >nul 2>nul
if errorlevel 1 (
    echo Python 3 was not found. Install Python 3 from https://www.python.org/downloads/
    echo During installation, enable the option to add Python to PATH.
    pause
    exit /b 1
)

py -3 -c "from PIL import Image" >nul 2>nul
if errorlevel 1 (
    echo Installing Pillow image support...
    py -3 -m pip install --user -r requirements.txt
    if errorlevel 1 (
        echo Pillow installation failed.
        pause
        exit /b 1
    )
)

echo.
echo Generating card textures into the output_dir configured in config.json...
py -3 generate_cards.py --overwrite
set RESULT=%ERRORLEVEL%
echo.
if "%RESULT%"=="0" (
    echo Card generation completed successfully.
) else (
    echo Card generation reported errors. Review the messages above.
)
pause
exit /b %RESULT%
