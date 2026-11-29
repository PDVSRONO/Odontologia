@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Instalando rdflib...
python -m pip install rdflib -q
cls
python python\prueba_rdflib.py > salida_prueba.txt 2>&1
type salida_prueba.txt
echo.
pause
