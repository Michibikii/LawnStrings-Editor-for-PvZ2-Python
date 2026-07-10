# LawnStrings Editor

LawnStrings Editor is a Python desktop app for editing Lawn Strings text assets with a CustomTkinter interface.

## Repository Description

This repository contains the source code for a lightweight editor focused on text-based string files used by PvZ2 projects. It supports loading, editing, saving, and backing up `.json` and `.txt` files, with configurable appearance and export options.

## Features

- Open and edit `.json` and `.txt` files
- Support for multiple encodings
- Automatic backups
- Interface and preference settings
- PyInstaller packaging support

## Requirements

- Python 3.10 or newer
- `customtkinter`
- `json5`
- `chardet`
- `pyinstaller` to build the executable

## Run Locally

```bash
pip install customtkinter json5 chardet
python main.py
```

## Build the Executable

On Windows, run:

```bat
build_exe.bat
```

The executable is generated in `dist/`.

## Main Structure

- `main.py`: application entry point
- `manager.py`: file loading, analysis, and saving
- `tabs.py`: editor tab interface
- `settings.py`: preferences window
- `popups.py`: popup dialogs
- `utils.py`: helper functions
