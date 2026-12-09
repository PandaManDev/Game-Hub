import sys
import os

# Set the MEIPASS manually to test
# The exe extracts to a temp folder - let's find it
import tempfile
import shutil

# Run the exe with PYINSTALLER_DEBUG to see what's happening
os.environ['PYINSTALLER_DEBUG'] = '1'
os.environ['PYINSTALLER_DEBUG_TEMP'] = tempfile.gettempdir()

import subprocess
result = subprocess.run([r'.\GameHub.exe'], capture_output=True, text=True, timeout=30)
print('STDOUT:')
print(result.stdout)
print('STDERR:')
print(result.stderr)
print('Return code:', result.returncode)