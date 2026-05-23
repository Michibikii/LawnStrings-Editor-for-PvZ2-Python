@echo off
title Compilando LawnStrings Editor
color 0B

echo [+] Verificando PyInstaller...
pip show pyinstaller >nul 2>&1 || pip install pyinstaller

echo [+] Limpiando cache antigua...
rmdir /s /q build 2>nul
rmdir /s /q temp_build 2>nul
rmdir /s /q temp_dist 2>nul
del /q LawnStrings Editor.spec 2>nul

echo [+] Preparando carpeta dist...
if not exist dist mkdir dist
if exist dist\LawnStrings Editor.exe del /q dist\LawnStrings Editor.exe

echo [+] Compilando de forma aislada...
pyinstaller --onefile --windowed --name "LawnStrings Editor" --distpath "temp_dist" --workpath "temp_build" main.py

echo [+] Moviendo nuevo ejecutable a dist...
move /y temp_dist\LawnStrings Editor.exe dist\ >nul

echo [+] Limpiando archivos temporales...
rmdir /s /q temp_dist 2>nul
rmdir /s /q temp_build 2>nul
del /q LawnStrings Editor.spec 2>nul

echo [+] Exito! Tu LawnStrings Editor.exe está listo.
pause