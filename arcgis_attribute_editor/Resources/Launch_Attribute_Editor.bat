@echo off
rem Launches the Attribute Editor with ArcGIS Pro's Python environment.
rem You can also drag a feature class path onto this file.
set "PROPY=%ProgramFiles%\ArcGIS\Pro\bin\Python\scripts\propy.bat"
if not exist "%PROPY%" (
    echo Could not find ArcGIS Pro's propy.bat at:
    echo   %PROPY%
    echo Edit this file and point PROPY to your ArcGIS Pro installation.
    pause
    exit /b 1
)
call "%PROPY%" "%~dp0attribute_editor.py" %*
if errorlevel 1 pause
