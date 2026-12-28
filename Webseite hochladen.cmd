@echo off
chcp 65001 >nul
cd /d "%~dp0"
(where py >nul 2>nul && py -3 "Quellcode\erstellen.py") || python "Quellcode\erstellen.py"
if errorlevel 1 goto fehler
git add -A
git diff --cached --quiet || git commit -m "Webseite aktualisiert"
git push
if errorlevel 1 goto fehler
echo.
echo Hochgeladen. In ein bis zwei Minuten ist die Änderung online.
pause
exit /b
:fehler
echo.
echo Nicht hochgeladen, siehe Meldung oben.
pause
