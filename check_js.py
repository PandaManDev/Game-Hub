import urllib.request

r = urllib.request.urlopen('http://127.0.0.1:47615/app.js')
js = r.read().decode('utf-8')

print('showXboxStartup in JS:', 'showXboxStartup' in js)
print()

# Find showXboxStartup
import re
match = re.search(r'function showXboxStartup\(\) \{.*?^\}', js, re.MULTILINE | re.DOTALL)
if match:
    print(match.group(0)[:2000])
else:
    print('No showXboxStartup function found')

print()
# Find init function
match = re.search(r'function init\(\) \{.*?^\}', js, re.MULTILINE | re.DOTALL)
if match:
    print(match.group(0)[:2000])
else:
    print('No init function found')