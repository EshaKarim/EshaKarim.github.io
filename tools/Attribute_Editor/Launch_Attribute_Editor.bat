@echo off
setlocal
rem Launches Attribute Editor using ArcGIS Pro's Python environment (propy.bat).
rem Tip: You can also drag and drop a feature class path onto this file.

set "PROPY=%ProgramFiles%\ArcGIS\Pro\bin\Python\scripts\propy.bat"
if not exist "%PROPY%" (
    set "PROPY=%LOCALAPPDATA%\Programs\ArcGIS\Pro\bin\Python\scripts\propy.bat"
)

if not exist "%PROPY%" (
    echo Could not locate ArcGIS Pro's propy.bat in standard install folders:
    echo   %ProgramFiles%\ArcGIS\Pro\bin\Python\scripts\propy.bat
    echo   %LOCALAPPDATA%\Programs\ArcGIS\Pro\bin\Python\scripts\propy.bat
    echo.
    echo Edit Launch_Attribute_Editor.bat and point PROPY to your ArcGIS Pro installation.
    pause
    exit /b 1
)

call "%PROPY%" "%~dp0attribute_editor.py" %*
if errorlevel 1 pause
endlocal
