# Build script for creating Windows executable

# Install PyInstaller if not already installed
uv pip install pyinstaller

# Build the executable
# This will create a 'dist/UIASelector' directory with the exe and all DLLs
pyinstaller uia-selector.spec --clean

# The output will be in: dist/UIASelector/
# - UIASelector.exe (main executable)
# - All required DLLs and dependencies
