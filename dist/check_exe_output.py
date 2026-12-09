import subprocess
import time

# Start the exe
proc = subprocess.Popen(['GameHub.exe'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=r'd:\Downloads\Game Hub\dist')
time.sleep(3)

# Try to connect to the server
import urllib.request
try:
    response = urllib.request.urlopen('http://127.0.0.1:47615/', timeout=2)
    html = response.read().decode('utf-8')
    print('xbox-loading in response:', 'xbox-loading' in html)
    print('xbox-signin in response:', 'xbox-signin' in html)
    print('app in response:', 'id="app"' in html)
    print()
    import re
    body = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL)
    if body:
        print(body.group(1)[:3000])
except Exception as e:
    print('Error:', e)

proc.terminate()
stdout, stderr = proc.communicate(timeout=2)
print('STDOUT:', stdout.decode('utf-8', errors='replace'))
print('STDERR:', stderr.decode('utf-8', errors='replace'))