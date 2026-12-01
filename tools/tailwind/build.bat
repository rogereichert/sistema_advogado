@echo off
setlocal
cd /d "%~dp0..\.."
"tools\tailwind\tailwindcss.exe" -i "static\css\input.css" -o "static\css\app.css" --minify
exit /b %errorlevel%
