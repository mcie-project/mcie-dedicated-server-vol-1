@echo off
rem Publication des projets MCIE sur GitHub (compte mcie-project).
rem Double-cliquez : CHAQUE zip MCIE-...-depot-github-final.zip de ce dossier est publie dans SON depot.
chcp 65001 >nul
cd /d "%~dp0"
set "BASH="
if exist "%ProgramFiles%\Git\bin\bash.exe" set "BASH=%ProgramFiles%\Git\bin\bash.exe"
if not defined BASH if exist "%ProgramFiles(x86)%\Git\bin\bash.exe" set "BASH=%ProgramFiles(x86)%\Git\bin\bash.exe"
if not defined BASH if exist "%LocalAppData%\Programs\Git\bin\bash.exe" set "BASH=%LocalAppData%\Programs\Git\bin\bash.exe"
if not defined BASH for /f "delims=" %%G in ('where git 2^>nul') do if exist "%%~dpG..\bin\bash.exe" set "BASH=%%~dpG..\bin\bash.exe"
if not defined BASH (
  echo Git est introuvable. Installez Git pour Windows : https://git-scm.com/download/win
  pause
  exit /b 1
)
if "%~1"=="" ("%BASH%" "%~dp0publier-github.sh") else ("%BASH%" "%~dp0publier-github.sh" %*)
echo.
pause
