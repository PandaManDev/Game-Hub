import subprocess
import time
import urllib.request

proc = subprocess.Popen(['GameHub.exe'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
time.sleep(5)
print('Process running, checking...')
try:
    response = urllib.request.urlopen('http://127.0.0.1:47615/', timeout=5)
    html = response.read().decode('utf-8')
    print('xbox-loading in response:', 'xbox-loading' in html)
    print('xbox-signin in response:', 'xbox-signin' in html)
    print('app in response:', 'id="app"' in html)
except Exception as e:
    print('Error:', e)
proc.terminate()