import urllib.request
with urllib.request.urlopen('http://127.0.0.1:47615/') as response:
    text = response.read().decode('utf-8')

print('xbox-loading in response:', 'xbox-loading' in text)
print('xbox-signin in response:', 'xbox-signin' in text)
print('app in response:', 'id="app"' in text)
print()
import re
body = re.search(r'<body[^>]*>(.*?)</body>', text, re.DOTALL)
if body:
    print(body.group(1)[:3000])