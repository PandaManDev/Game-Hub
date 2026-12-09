import subprocess
import sys

result = subprocess.run(['d:\\Downloads\\Game Hub\\dist\\GameHub.exe'], capture_output=True, text=True, timeout=10)
print("STDOUT:", result.stdout)
print("STDERR:", result.stderr)
print("Return code:", result.returncode)