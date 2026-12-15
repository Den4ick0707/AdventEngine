@echo off
rem AdventEngine command-line tool - launcher for PowerShell and cmd on Windows.
rem The tool itself is written in Python: tools\advent\. Usage: .\advent --help
setlocal
set "ADVENT_MAIN=%~dp0tools\advent\__main__.py"

where py >nul 2>nul || goto try_python
py -3 "%ADVENT_MAIN%" %*
exit /b %ERRORLEVEL%

:try_python
where python >nul 2>nul || goto no_python
python "%ADVENT_MAIN%" %*
exit /b %ERRORLEVEL%

:no_python
echo advent: Python 3.9+ not found. Install it: winget install Python.Python.3.12 1>&2
exit /b 127
