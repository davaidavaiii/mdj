@echo off
rem Double-clique sur ce fichier, ou fais glisser le dossier Defi365 dessus.
chcp 65001 >nul
title Montage Defi 365

where py >nul 2>nul
if errorlevel 1 goto sans_lanceur
py -3 "%~dp0montage.py" %*
goto fin

:sans_lanceur
python --version >nul 2>nul
if errorlevel 1 goto sans_python
python "%~dp0montage.py" %*
goto fin

:sans_python
echo Python n'est pas installe. Ouvre l'invite de commandes et tape :
echo     winget install Python.Python.3.13
echo puis ferme cette fenetre et recommence.

:fin
echo.
pause
