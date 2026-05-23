# LawnStrings Editor

Aplicacion de escritorio en Python para editar cadenas de texto de Lawn Strings con interfaz basada en CustomTkinter.

## Caracteristicas

- Apertura y edicion de archivos `.json` y `.txt`
- Soporte de distintos formatos de codificacion
- Copias de seguridad automaticas
- Opciones de interfaz y preferencias
- Empaquetado con PyInstaller

## Requisitos

- Python 3.10 o superior
- `customtkinter`
- `json5`
- `chardet`
- `pyinstaller` para crear el ejecutable

## Ejecucion local

```bash
pip install customtkinter json5 chardet
python main.py
```

## Generar ejecutable

En Windows puedes usar:

```bat
build_exe.bat
```

El ejecutable se genera en `dist/`.

## Estructura principal

- `main.py`: punto de entrada de la aplicacion
- `manager.py`: carga, analisis y guardado de archivos
- `tabs.py`: interfaz de pestañas del editor
- `settings.py`: ventana de preferencias
- `popups.py`: ventanas emergentes
- `utils.py`: funciones auxiliares
